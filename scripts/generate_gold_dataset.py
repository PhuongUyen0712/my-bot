from __future__ import annotations

import argparse
import json
import random
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Optional

import sys

# Allow running as: python scripts\generate_gold_dataset.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image

from rag.config import load_settings
from rag.llm_gemini import GeminiClient
from rag.pdf_ingest import extract_pdf, load_pages_jsonl, save_pages_jsonl


def _get_used_samples(output_path: str) -> set:
    """Extract (source_pdf, page) pairs from existing output file to skip them."""
    used = set()
    if not Path(output_path).exists():
        return used

    try:
        with open(output_path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    meta = record.get("meta", {})
                    src = meta.get("source_pdf")
                    page = meta.get("page")
                    if src and page is not None:
                        used.add((src, page))
                except Exception:
                    pass
    except Exception:
        pass

    return used


def _pick_samples(pages_jsonl: str, n: int, seed: int, skip_existing: set = None) -> List[Dict]:
    if skip_existing is None:
        skip_existing = set()

    pages = load_pages_jsonl(pages_jsonl)

    # Prefer pages having at least one image (to simulate user screenshot)
    # AND not already used
    candidates = [p for p in pages if p.images and (p.source_pdf, p.page) not in skip_existing]
    if not candidates:
        candidates = [p for p in pages if (p.source_pdf, p.page) not in skip_existing]

    rnd = random.Random(seed)
    rnd.shuffle(candidates)

    samples = []
    for p in candidates:
        if len(samples) >= n:
            break

        screenshot_path = None
        if p.images:
            # pick first image on the page
            screenshot_path = p.images[0].path
        else:
            # fallback: skip pages without images
            continue

        samples.append(
            {
                "source_pdf": p.source_pdf,
                "page": p.page,
                "page_text": (p.text or "").strip(),
                "screenshot_path": screenshot_path,
            }
        )

    return samples


def _make_prompt(question_style: str, page_text: str) -> str:
    if len(page_text) > 6000:
        page_text = page_text[:6000]

    return f"""
Bạn đang tạo bộ test cho hệ thống RAG hướng dẫn sử dụng phần mềm.
Hãy tạo 1 sample gồm question + reference_answer dựa CHỈ trên tài liệu bên dưới.

YÊU CẦU:
- Trả về JSON đúng format.
- Question phải gắn với thao tác UI (menu/nút/bước làm).
- Reference_answer: 5-10 bước, rõ ràng, không bịa thêm.
- Nếu tài liệu không đủ thông tin cụ thể, hãy tạo question đơn giản hơn.

JSON schema:
{{
  "question": "...",
  "reference_answer": "...",
  "difficulty": "easy|medium|hard",
  "tags": ["..."]
}}

Kiểu câu hỏi mong muốn: {question_style}

TÀI LIỆU (trích):
{page_text}
""".strip()


def main() -> None:
    ap = argparse.ArgumentParser(description="Auto-generate a draft gold dataset (needs Gemini API key)")
    ap.add_argument("--pdf_dir", default="documents")
    ap.add_argument("--out", default="gold_dataset_auto.jsonl")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--question_style", default="how-to", help="how-to|troubleshoot|compare")
    ap.add_argument("--work_dir", default="results/gold_gen")
    ap.add_argument("--max_pages", type=int, default=80, help="Limit pages extracted per PDF (speed)")
    ap.add_argument("--max_images_per_page", type=int, default=1, help="Limit images extracted per page (speed)")
    ap.add_argument("--append", action="store_true", help="Append to existing output file instead of overwriting")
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

    # Extract once (images + page text)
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

    # If append mode, skip already-used samples
    skip_existing = set()
    if args.append:
        skip_existing = _get_used_samples(args.out)
        print(f"Skipping {len(skip_existing)} already-used (pdf, page) pairs")

    candidates = _pick_samples(pages_jsonl, n=args.n, seed=args.seed, skip_existing=skip_existing)
    if not candidates:
        raise SystemExit("No candidates found (pages with images).")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Determine write mode: append or write
    write_mode = "a" if args.append else "w"

    with open(out_path, write_mode, encoding="utf-8") as f:
        # For append, find next ID number
        max_id_num = 0
        if args.append:
            try:
                with open(out_path, "r", encoding="utf-8") as reader:
                    for line in reader:
                        if not line.strip():
                            continue
                        record = json.loads(line)
                        record_id = record.get("id", "auto_000")
                        try:
                            num = int(record_id.split("_")[-1])
                            max_id_num = max(max_id_num, num)
                        except Exception:
                            pass
            except Exception:
                pass

        for i, c in enumerate(candidates, start=1):
            page_text = c.get("page_text", "")
            prompt = _make_prompt(args.question_style, page_text)

            # Generate Q/A from text
            raw = gemini.generate_text(prompt)
            data = gemini.extract_json(raw)

            question = (data.get("question") if isinstance(data, dict) else None) or ""
            reference_answer = (data.get("reference_answer") if isinstance(data, dict) else None) or ""
            difficulty = (data.get("difficulty") if isinstance(data, dict) else None) or "medium"
            tags = (data.get("tags") if isinstance(data, dict) else None) or []

            # Minimal sanity
            if not question.strip() or not reference_answer.strip():
                continue

            record = {
                "id": f"auto_{max_id_num + i:03d}",
                "question": question.strip(),
                "screenshot_path": c["screenshot_path"],
                "reference_answer": reference_answer.strip(),
                "meta": {
                    "source_pdf": c.get("source_pdf"),
                    "page": c.get("page"),
                    "difficulty": difficulty,
                    "tags": tags,
                    "question_style": args.question_style,
                    "note": "AUTO-GENERATED: please review before use",
                },
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Wrote/appended to {str(out_path)} ({len(candidates)} samples)")
    print(f"Mode: {'append' if args.append else 'overwrite'}")
    print(f"Question style: {args.question_style}")


if __name__ == "__main__":
    main()
