from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple


VAGUE_PHRASES = [
    "truy cập vào giao diện",
    "điều hướng đến",
    "tìm và xác định",
    "tìm kiếm và xác định",
    "tham khảo",
    "không đủ thông tin",
    "tài liệu hiện tại",
    "cần thêm thông tin",
    "mục cho phép",
]

UI_KEYWORDS = [
    "nút",
    "menu",
    "tab",
    "ô nhập",
    "ô ",
    "checkbox",
    "dropdown",
    "cài đặt",
    "thiết lập",
    "chọn",
    "nhấn",
    "bấm",
    "click",
]


def read_jsonl(path: str) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            items.append(json.loads(line))
    return items


def write_jsonl(path: str, items: List[Dict[str, Any]]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")


def _count_steps(answer: str) -> int:
    # Count lines like:
    # - "1." / "1)"
    # - "Bước 1:" / "Bước 1."
    # - bullets "- ..." / "• ..."
    n = 0
    for line in (answer or "").splitlines():
        if re.match(r"^\s*(?:bước\s*)?\d+\s*[:\.|\)]\s+", line, flags=re.IGNORECASE):
            n += 1
            continue
        if re.match(r"^\s*[-•]\s+", line):
            n += 1
    return n


def _specificity_score(answer: str) -> int:
    a = (answer or "").lower()
    score = 0

    for k in UI_KEYWORDS:
        score += a.count(k)

    # quoted UI labels ("..." or '...' or “...”)
    if re.search(r"[\"'“”][^\n]{2,40}[\"'“”]", answer or ""):
        score += 3

    # menu path hints like A > B > C
    if ">" in (answer or ""):
        score += 2

    return score


def _has_sources(meta: Dict[str, Any]) -> bool:
    sources = meta.get("sources")
    if not isinstance(sources, list) or len(sources) < 2:
        return False
    ok = 0
    for s in sources:
        if not isinstance(s, dict):
            continue
        src = s.get("source_pdf")
        page = s.get("page")
        if isinstance(src, str) and src.strip() and isinstance(page, int):
            ok += 1
    return ok >= 2


def qualify_item(item: Dict[str, Any]) -> Tuple[bool, List[str]]:
    meta = item.get("meta", {}) or {}
    qtype = (meta.get("question_type") or meta.get("questionType") or "").strip()

    question = str(item.get("question") or "").strip()
    answer = str(item.get("reference_answer") or "").strip()

    issues: List[str] = []

    if qtype not in {"multi-hop-abstract", "multi-hop-specific"}:
        issues.append("Not multihop type")
        return False, issues

    if not question or len(question) < 20:
        issues.append("Question too short")

    if not answer:
        issues.append("Empty answer")
    else:
        min_len = 300 if qtype == "multi-hop-abstract" else 350
        if len(answer) < min_len:
            issues.append(f"Answer too short (<{min_len} chars)")

    if not _has_sources(meta):
        issues.append("Missing 2+ sources in meta")

    a_low = answer.lower()
    if any(p in a_low for p in VAGUE_PHRASES):
        issues.append("Contains vague phrases")

    steps = _count_steps(answer)
    min_steps = 5 if qtype == "multi-hop-abstract" else 8
    if steps < min_steps:
        issues.append(f"Too few steps ({steps})")

    spec = _specificity_score(answer)
    min_spec = 5 if qtype == "multi-hop-abstract" else 6
    if spec < min_spec:
        issues.append(f"Low UI specificity (score={spec})")

    ok = len(issues) == 0
    return ok, issues


def ascii_bar(count: int, total: int, width: int = 30) -> str:
    if total <= 0:
        return ""
    filled = int(round(width * (count / total)))
    return "█" * filled + "░" * (width - filled)


def main() -> None:
    ap = argparse.ArgumentParser(description="Qualify multihop samples in a gold dataset JSONL")
    ap.add_argument("--input", default="gold_dataset_reviewed.jsonl")
    ap.add_argument("--out_dir", default="results/qualify")
    args = ap.parse_args()

    items = read_jsonl(args.input)

    multihop = [i for i in items if ((i.get("meta", {}) or {}).get("question_type") in {"multi-hop-abstract", "multi-hop-specific"})]

    qualified: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []

    for it in multihop:
        ok, issues = qualify_item(it)
        meta = it.get("meta", {}) or {}
        meta = dict(meta)
        meta["qualify_ok"] = ok
        meta["qualify_issues"] = issues
        it2 = dict(it)
        it2["meta"] = meta

        if ok:
            qualified.append(it2)
        else:
            rejected.append(it2)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    qualified_path = str(out_dir / "multihop_qualified.jsonl")
    rejected_path = str(out_dir / "multihop_rejected.jsonl")
    write_jsonl(qualified_path, qualified)
    write_jsonl(rejected_path, rejected)

    # Summary
    qtypes = Counter([((i.get("meta", {}) or {}).get("question_type", "unknown")) for i in multihop])
    q_ok = Counter([((i.get("meta", {}) or {}).get("question_type", "unknown")) for i in qualified])

    lines: List[str] = []
    lines.append(f"input={args.input}")
    lines.append(f"total_records={len(items)}")
    lines.append(f"multihop_records={len(multihop)}")
    lines.append(f"qualified={len(qualified)}")
    lines.append(f"rejected={len(rejected)}")
    lines.append("")

    lines.append("multihop_by_type=")
    for k, v in sorted(qtypes.items()):
        lines.append(f"  {k}: {v}  {ascii_bar(v, len(multihop))}  {v*100//max(1,len(multihop))}%")
    lines.append("")

    lines.append("qualified_by_type=")
    for k, v in sorted(q_ok.items()):
        lines.append(f"  {k}: {v}  {ascii_bar(v, max(1,len(qualified)))}  {v*100//max(1,len(qualified))}%")
    lines.append("")

    issue_counter = Counter()
    for it in rejected:
        for iss in ((it.get("meta", {}) or {}).get("qualify_issues") or []):
            issue_counter[iss] += 1

    lines.append("top_rejection_reasons=")
    for k, v in issue_counter.most_common(20):
        lines.append(f"  {k}: {v}")

    summary_path = str(out_dir / "summary.txt")
    Path(summary_path).write_text("\n".join(lines), encoding="utf-8")

    print(qualified_path)
    print(rejected_path)
    print(summary_path)


if __name__ == "__main__":
    main()
