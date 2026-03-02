"""
Detailed visualization/report for final dataset quality and distribution.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple


def load_jsonl(path: str) -> List[Dict]:
    rows: List[Dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def pct(n: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round(100.0 * n / total, 2)


def bar(p: float, width: int = 20) -> str:
    full = int(round((p / 100.0) * width))
    full = min(max(full, 0), width)
    return "█" * full + "░" * (width - full)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="gold_dataset_final.jsonl")
    ap.add_argument("--dedup_report", default="results/dedup_report.json")
    ap.add_argument("--output", default="results/dataset_visualize_detailed.txt")
    args = ap.parse_args()

    items = load_jsonl(args.input)
    total = len(items)

    qtype = Counter()
    qstyle = Counter()
    diff = Counter()
    tags = Counter()
    source_pdf = Counter()
    source_count = Counter()

    for it in items:
        meta = it.get("meta", {}) or {}
        qtype[meta.get("question_type", "unknown")] += 1
        qstyle[meta.get("question_style", "unknown")] += 1
        diff[meta.get("difficulty", "unknown")] += 1

        for t in (meta.get("tags") or []):
            tags[str(t)] += 1

        sources = meta.get("sources") or []
        if isinstance(sources, list) and sources:
            source_count[len(sources)] += 1
            for s in sources:
                if isinstance(s, dict):
                    source_pdf[s.get("source_pdf", "unknown")] += 1
        else:
            source_count[1] += 1
            source_pdf[meta.get("source_pdf", "unknown")] += 1

    # Dedup report
    dedup = {}
    dedup_path = Path(args.dedup_report)
    if dedup_path.exists():
        with open(dedup_path, "r", encoding="utf-8") as f:
            dedup = json.load(f)

    lines: List[str] = []
    lines.append("══════════════════════════════════════════════════════════════════════")
    lines.append("📊 DETAILED FINAL DATASET REPORT")
    lines.append("══════════════════════════════════════════════════════════════════════")
    lines.append("")
    lines.append(f"Total samples: {total}")

    if dedup:
        before = int(dedup.get("before", total))
        removed = int(dedup.get("removed", 0))
        threshold = dedup.get("threshold", "N/A")
        lines.append(f"Dedup threshold (cosine): {threshold}")
        lines.append(f"Before dedup: {before}")
        lines.append(f"Removed as near-duplicate: {removed} ({pct(removed, before)}%)")
        lines.append(f"After dedup: {total} ({pct(total, before)}%)")

    lines.append("")
    lines.append("1) Question Type Distribution")
    for k, v in sorted(qtype.items(), key=lambda x: (-x[1], x[0])):
        p = pct(v, total)
        lines.append(f"- {k:24s} {v:3d} ({p:6.2f}%) {bar(p)}")

    lines.append("")
    lines.append("2) Difficulty Distribution")
    for k, v in sorted(diff.items(), key=lambda x: (-x[1], x[0])):
        p = pct(v, total)
        lines.append(f"- {k:24s} {v:3d} ({p:6.2f}%) {bar(p)}")

    lines.append("")
    lines.append("3) Question Style Distribution")
    for k, v in sorted(qstyle.items(), key=lambda x: (-x[1], x[0])):
        p = pct(v, total)
        lines.append(f"- {k:24s} {v:3d} ({p:6.2f}%) {bar(p)}")

    lines.append("")
    lines.append("4) Multi-source Structure")
    for k, v in sorted(source_count.items(), key=lambda x: x[0]):
        p = pct(v, total)
        lines.append(f"- Samples with {k} source(s): {v} ({p:6.2f}%)")

    lines.append("")
    lines.append("5) Source PDF Coverage (counting source occurrences)")
    src_total = sum(source_pdf.values())
    for k, v in sorted(source_pdf.items(), key=lambda x: (-x[1], x[0])):
        p = pct(v, src_total)
        lines.append(f"- {k:45s} {v:3d} ({p:6.2f}%)")

    lines.append("")
    lines.append("6) Top Tags")
    for k, v in tags.most_common(15):
        p = pct(v, total)
        lines.append(f"- {k:24s} {v:3d} ({p:6.2f}%)")

    lines.append("")
    lines.append("7) Balance Indicators")
    multihop = sum(v for k, v in qtype.items() if "multi-hop" in str(k))
    singlehop = total - multihop
    lines.append(f"- Single-hop ratio: {singlehop}/{total} ({pct(singlehop, total):.2f}%)")
    lines.append(f"- Multi-hop ratio: {multihop}/{total} ({pct(multihop, total):.2f}%)")

    hard = diff.get("hard", 0)
    medium = diff.get("medium", 0)
    easy = diff.get("easy", 0)
    lines.append(f"- Difficulty mix (easy/medium/hard): {easy}/{medium}/{hard}")

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)

    print(text)


if __name__ == "__main__":
    main()
