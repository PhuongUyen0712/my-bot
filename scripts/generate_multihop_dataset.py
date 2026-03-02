from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Allow running as: python scripts\generate_multihop_dataset.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image

from rag.config import load_settings
from rag.llm_gemini import GeminiClient
from rag.pdf_ingest import extract_pdf, load_pages_jsonl, save_pages_jsonl


def _read_jsonl(path: str) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    if not Path(path).exists():
        return items
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except Exception:
                continue
    return items


def _max_auto_id(existing: List[Dict[str, Any]]) -> int:
    max_id = 0
    for r in existing:
        rid = str(r.get("id", ""))
        m = re.search(r"_(\d+)$", rid)
        if m:
            try:
                max_id = max(max_id, int(m.group(1)))
            except Exception:
                pass
    return max_id


def _used_pages(existing: List[Dict[str, Any]]) -> set[Tuple[str, int]]:
    used: set[Tuple[str, int]] = set()
    for r in existing:
        meta = r.get("meta", {}) or {}
        # old format: single source
        src = meta.get("source_pdf")
        page = meta.get("page")
        if isinstance(src, str) and isinstance(page, int):
            used.add((src, page))
        # new format: multi sources
        sources = meta.get("sources")
        if isinstance(sources, list):
            for s in sources:
                if not isinstance(s, dict):
                    continue
                s_src = s.get("source_pdf")
                s_page = s.get("page")
                if isinstance(s_src, str) and isinstance(s_page, int):
                    used.add((s_src, s_page))
    return used


def _used_questions(existing: List[Dict[str, Any]]) -> List[str]:
    qs = []
    for r in existing:
        q = r.get("question")
        if isinstance(q, str) and q.strip():
            qs.append(q.strip())
    return qs


def _similar_question(q: str, existing_questions: List[str], threshold: int = 92) -> bool:
    try:
        from rapidfuzz import fuzz

        qn = q.strip().lower()
        for ex in existing_questions:
            sc = fuzz.token_set_ratio(qn, ex.lower())
            if sc >= threshold:
                return True
        return False
    except Exception:
        # fallback exact
        return q.strip().lower() in {x.strip().lower() for x in existing_questions}


def _truncate(text: str, max_chars: int) -> str:
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + "..."


def _get_page_window(pages: List[Dict[str, Any]], idx: int, window: int = 1, max_chars: int = 5500) -> str:
    start = max(0, idx - window)
    end = min(len(pages), idx + window + 1)
    parts = []
    for j in range(start, end):
        p = pages[j]
        page_no = p.get("page")
        txt = _truncate(p.get("text", ""), max_chars=max_chars // (end - start))
        parts.append(f"[page {page_no}]\n{txt}")
    joined = "\n\n".join(parts)
    return _truncate(joined, max_chars=max_chars)


_UI_DESC_PROMPT = (
    "Bạn là hệ thống đọc ảnh UI. Hãy mô tả chính xác các phần nhìn thấy trong ảnh giao diện. "
    "Ưu tiên liệt kê: tiêu đề màn hình, menu, nút bấm, tab, ô nhập, checkbox, dropdown, nhãn văn bản. "
    "Trả lời gọn (6-12 gạch đầu dòng). Nếu không rõ thì ghi 'không rõ'."
)


def _describe_ui_image(gemini: GeminiClient, image_path: str) -> str:
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception:
        return ""
    try:
        desc = gemini.describe_image(img, _UI_DESC_PROMPT)
        return (desc or "").strip()
    except Exception:
        return ""


def _describe_ui_image_retry(
    gemini: GeminiClient,
    image_path: str,
    *,
    retries: int = 2,
    backoff_s: float = 1.5,
    cache: Optional[Dict[str, str]] = None,
) -> str:
    """Best-effort UI description with in-memory cache + retry.

    Notes:
    - We intentionally treat most failures as non-fatal and return empty string,
      so the caller can skip this candidate.
    - KeyboardInterrupt should end the run; we re-raise it.
    """
    if cache is not None and image_path in cache:
        return cache[image_path]

    last_err: Optional[BaseException] = None
    for attempt in range(retries + 1):
        try:
            desc = _describe_ui_image(gemini, image_path)
            if cache is not None:
                cache[image_path] = desc
            return desc
        except KeyboardInterrupt:
            raise
        except BaseException as e:
            last_err = e
            if attempt < retries:
                time.sleep(backoff_s * (attempt + 1))
                continue

    if cache is not None:
        cache[image_path] = ""
    _ = last_err
    return ""


def _make_multihop_prompt(qtype: str, a: Dict[str, Any], b: Dict[str, Any]) -> str:
    """qtype: multi-hop-abstract | multi-hop-specific"""

    style_instructions = ""
    if qtype == "multi-hop-abstract":
        style_instructions = (
            "- Câu hỏi mang tính phân tích tổng quan, yêu cầu tổng hợp từ cả SOURCE A và SOURCE B.\n"
            "- Câu trả lời gồm: (1) Tổng quan (2) So sánh/khác biệt (3) Khuyến nghị thao tác/thiết lập (4) Trích nguồn.\n"
            "- Vẫn phải có các bước thao tác UI cụ thể, nhưng có thêm phần phân tích.\n"
        )
    else:
        style_instructions = (
            "- Câu hỏi yêu cầu nhiều bước suy luận, nối thông tin từ cả SOURCE A và SOURCE B để xử lý một tình huống cụ thể.\n"
            "- Câu trả lời là quy trình 8-14 bước, cực kỳ cụ thể, có điều kiện/nhánh nếu cần.\n"
        )

    return f"""
Bạn đang tạo bộ test chất lượng cao cho chatbot hướng dẫn sử dụng ClassIn.
Hãy tạo 1 sample (question + reference_answer) dựa CHỈ trên hai nguồn dưới đây.

BẮT BUỘC:
- Sample phải dùng thông tin từ CẢ SOURCE A và SOURCE B (ít nhất 2 trích dẫn nguồn).
- Reference_answer KHÔNG được chung chung kiểu: 'truy cập vào giao diện', 'điều hướng đến mục', 'tìm và xác định'.
- Reference_answer PHẢI nhắc cụ thể tên menu/nút/tab/ô nhập... dựa theo mô tả UI.
- Nếu không đủ dữ liệu để viết câu trả lời cụ thể, trả về JSON: {{"skip": true, "reason": "..."}}.

LOẠI CÂU HỎI:
- {qtype}
{style_instructions}

SOURCE A:
- pdf: {a['source_pdf']}
- page: {a['page']}
- ui_description:\n{a['ui_desc']}
- document_excerpt:\n{a['text_excerpt']}

SOURCE B:
- pdf: {b['source_pdf']}
- page: {b['page']}
- ui_description:\n{b['ui_desc']}
- document_excerpt:\n{b['text_excerpt']}

ĐẦU RA (JSON, không thêm text ngoài JSON):
{{
  "question_type": "single-hop-specific|multi-hop-abstract|multi-hop-specific",
  "question": "...",
  "reference_answer": "...",
  "difficulty": "medium|hard",
  "tags": ["..."],
  "sources": [
    {{"source_pdf": "...", "page": 0}},
    {{"source_pdf": "...", "page": 0}}
  ]
}}
""".strip()


def _choose_page_candidates(
    pages: List[Dict[str, Any]],
    used: set[Tuple[str, int]],
    *,
    skip_used: bool = True,
) -> List[Dict[str, Any]]:
    candidates = []
    for p in pages:
        src = p.get("source_pdf")
        page = p.get("page")
        images = p.get("images")
        if not isinstance(src, str) or not isinstance(page, int):
            continue
        if skip_used and (src, page) in used:
            continue
        if not isinstance(images, list) or not images:
            continue
        candidates.append(p)
    return candidates


def _pick_two_distinct(rnd: random.Random, items: List[Dict[str, Any]]) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
    if len(items) < 2:
        return None
    a = rnd.choice(items)
    b = rnd.choice(items)
    tries = 0
    while (a.get("source_pdf"), a.get("page")) == (b.get("source_pdf"), b.get("page")) and tries < 10:
        b = rnd.choice(items)
        tries += 1
    if (a.get("source_pdf"), a.get("page")) == (b.get("source_pdf"), b.get("page")):
        return None
    return a, b


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate multi-hop gold samples using two sources + UI VLM")
    ap.add_argument("--pdf_dir", default="documents")
    ap.add_argument("--work_dir", default="results/gold_gen")
    ap.add_argument("--out", default="gold_dataset_reviewed.jsonl")
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=46)
    ap.add_argument("--window", type=int, default=1, help="Text window pages: include N-1..N..N+1")
    ap.add_argument("--ratio_abstract", type=float, default=0.5, help="Fraction of multi-hop-abstract among new samples")
    ap.add_argument("--max_attempts", type=int, default=400)
    ap.add_argument("--reuse_pages_jsonl", action="store_true", help="Reuse existing pages.jsonl if exists")
    ap.add_argument("--max_pages", type=int, default=80)
    ap.add_argument("--max_images_per_page", type=int, default=1)
    args = ap.parse_args()

    st = load_settings()
    gemini = GeminiClient(st.google_api_key, st.gemini_text_model, st.gemini_vision_model)

    pdf_dir = Path(args.pdf_dir)
    pdfs = sorted([p for p in pdf_dir.iterdir() if p.suffix.lower() == ".pdf"])
    if not pdfs:
        raise SystemExit(f"No PDFs found in {pdf_dir}")

    work_dir = Path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    pages_jsonl = str(work_dir / "pages.jsonl")

    if not (args.reuse_pages_jsonl and Path(pages_jsonl).exists()):
        all_pages = []
        for pdf in pdfs:
            all_pages.extend(
                extract_pdf(
                    str(pdf),
                    out_dir=st.ingest_dir,
                    max_pages=args.max_pages,
                    max_images_per_page=args.max_images_per_page,
                )
            )
        save_pages_jsonl(all_pages, pages_jsonl)

    pages = load_pages_jsonl(pages_jsonl)
    # Convert dataclass-like objects to dicts (load_pages_jsonl returns PageRecord objects)
    pages_dicts: List[Dict[str, Any]] = []
    for p in pages:
        pages_dicts.append(
            {
                "source_pdf": getattr(p, "source_pdf"),
                "page": getattr(p, "page"),
                "text": getattr(p, "text"),
                "images": [getattr(img, "__dict__") for img in getattr(p, "images")],
            }
        )

    existing = _read_jsonl(args.out) if args.append else []
    used = _used_pages(existing)
    existing_questions = _used_questions(existing)

    rnd = random.Random(args.seed)

    # NOTE: In practice, the number of pages-with-images can be limited.
    # If we strictly skip pages already used by single-hop samples, we may not
    # have enough candidates to create many new multi-hop samples (each uses 2 pages).
    candidates = _choose_page_candidates(pages_dicts, used=used, skip_used=True)
    if len(candidates) < max(2, 2 * args.n):
        # Fallback: allow reusing pages (we still dedupe by question similarity and by source-pair uniqueness)
        candidates = _choose_page_candidates(pages_dicts, used=used, skip_used=False)
    if len(candidates) < 2:
        raise SystemExit("Not enough new candidates with images to create multi-hop samples.")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if args.append else "w"

    start_id = _max_auto_id(existing)
    written = 0
    attempts = 0

    ui_desc_cache: Dict[str, str] = {}
    used_pairs: set[Tuple[Tuple[str, int], Tuple[str, int]]] = set()

    target_abstract = int(round(args.n * max(0.0, min(1.0, args.ratio_abstract))))
    target_specific = args.n - target_abstract
    need_abstract = target_abstract
    need_specific = target_specific

    def pick_qtype() -> str:
        nonlocal need_abstract, need_specific
        if need_abstract <= 0:
            need_specific -= 1
            return "multi-hop-specific"
        if need_specific <= 0:
            need_abstract -= 1
            return "multi-hop-abstract"
        # probabilistic
        if rnd.random() < (need_abstract / max(1, need_abstract + need_specific)):
            need_abstract -= 1
            return "multi-hop-abstract"
        need_specific -= 1
        return "multi-hop-specific"

    try:
        with open(out_path, mode, encoding="utf-8") as f:
            while written < args.n and attempts < args.max_attempts:
                attempts += 1

                pair = _pick_two_distinct(rnd, candidates)
                if pair is None:
                    continue
                pa, pb = pair

                a_src, a_page = str(pa["source_pdf"]), int(pa["page"])
                b_src, b_page = str(pb["source_pdf"]), int(pb["page"])

                # Avoid repeating the exact same (source_pdf,page) pair across generated samples
                left = (a_src, a_page)
                right = (b_src, b_page)
                pair_key = (left, right) if left <= right else (right, left)
                if pair_key in used_pairs:
                    continue

                # Describe screenshot images (first image per page)
                a_img_path = pa["images"][0].get("path") if pa.get("images") else None
                b_img_path = pb["images"][0].get("path") if pb.get("images") else None
                if not isinstance(a_img_path, str) or not isinstance(b_img_path, str):
                    continue

                # Find indices for window extraction
                # pages_dicts preserves order from jsonl; find matching indices
                try:
                    a_idx = next(i for i, x in enumerate(pages_dicts) if x.get("source_pdf") == a_src and x.get("page") == a_page)
                    b_idx = next(i for i, x in enumerate(pages_dicts) if x.get("source_pdf") == b_src and x.get("page") == b_page)
                except StopIteration:
                    continue

                qtype = pick_qtype()

                a_text = _get_page_window(pages_dicts, a_idx, window=args.window)
                b_text = _get_page_window(pages_dicts, b_idx, window=args.window)

                a_ui = _describe_ui_image_retry(gemini, a_img_path, cache=ui_desc_cache)
                b_ui = _describe_ui_image_retry(gemini, b_img_path, cache=ui_desc_cache)

                # If UI descriptions are empty, skip (won't be specific)
                if len(a_ui) < 30 or len(b_ui) < 30:
                    continue

                prompt = _make_multihop_prompt(
                    qtype,
                    {
                        "source_pdf": a_src,
                        "page": a_page,
                        "ui_desc": a_ui,
                        "text_excerpt": a_text,
                    },
                    {
                        "source_pdf": b_src,
                        "page": b_page,
                        "ui_desc": b_ui,
                        "text_excerpt": b_text,
                    },
                )

                raw = gemini.generate_text(prompt)
                data = gemini.extract_json(raw)
                if not isinstance(data, dict):
                    continue
                if data.get("skip") is True:
                    continue

                question = str(data.get("question") or "").strip()
                answer = str(data.get("reference_answer") or "").strip()
                out_qtype = str(data.get("question_type") or "").strip()
                difficulty = str(data.get("difficulty") or "medium").strip()
                tags = data.get("tags") or []
                sources = data.get("sources") or []

                if out_qtype not in {"multi-hop-abstract", "multi-hop-specific"}:
                    continue
                if not question or not answer:
                    continue
                if _similar_question(question, existing_questions):
                    continue

                # Enforce multi-source citations
                if not isinstance(sources, list) or len(sources) < 2:
                    continue

                # Basic anti-generic guard
                bad_phrases = ["truy cập vào giao diện", "điều hướng đến", "tìm và xác định", "tham khảo", "không đủ thông tin"]
                if any(p in answer.lower() for p in bad_phrases):
                    continue

                # Write record
                rid = f"auto_{start_id + written + 1:03d}"
                record = {
                    "id": rid,
                    "question": question,
                    # keep compatibility: choose SOURCE A image as the screenshot to test multimodal RAG
                    "screenshot_path": a_img_path,
                    "reference_answer": answer,
                    "meta": {
                        "difficulty": "hard" if difficulty not in {"medium", "hard"} else difficulty,
                        "tags": tags if isinstance(tags, list) else [],
                        "question_type": out_qtype,
                        "question_style": "multihop",
                        "sources": [
                            {"source_pdf": a_src, "page": a_page, "screenshot_path": a_img_path},
                            {"source_pdf": b_src, "page": b_page, "screenshot_path": b_img_path},
                        ],
                        "note": "AUTO-GENERATED MULTIHOP: please review before use",
                    },
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                f.flush()

                existing_questions.append(question)
                used_pairs.add(pair_key)
                written += 1

    except KeyboardInterrupt:
        # Graceful stop: keep what was written so far.
        print("\nInterrupted by user. Keeping written samples.")

    print("OK")
    print("out=", str(out_path))
    print("appended=", bool(args.append))
    print("written=", written)
    print("attempts=", attempts)
    print("target_abstract=", target_abstract)
    print("target_specific=", target_specific)


if __name__ == "__main__":
    main()
