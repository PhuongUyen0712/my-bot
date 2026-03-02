from __future__ import annotations

import argparse
import os
from pathlib import Path

import sys

# Allow running as: python scripts\build_index.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rag.config import load_settings
from rag.index import build_index_from_pages
from rag.llm_gemini import GeminiClient
from rag.pdf_ingest import extract_pdf, save_pages_jsonl


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf_dir", default="documents")
    ap.add_argument("--out_pages", default="results/ingest/pages.jsonl")
    ap.add_argument("--strategy", default="vlm", choices=["text", "ocr", "vlm"])
    ap.add_argument("--collection", default="classin_docs")
    ap.add_argument("--chunk_size", type=int, default=1200)
    ap.add_argument("--chunk_overlap", type=int, default=200)
    ap.add_argument("--max_pages", type=int, default=None, help="Limit pages per PDF (debug/speed)")
    ap.add_argument("--max_images_per_page", type=int, default=None, help="Limit extracted images per page (debug/speed)")
    args = ap.parse_args()

    st = load_settings()

    pdf_dir = Path(args.pdf_dir)
    pdfs = sorted([p for p in pdf_dir.iterdir() if p.suffix.lower() == ".pdf"] )
    if not pdfs:
        raise SystemExit(f"No PDFs found in {pdf_dir}")

    all_pages = []
    for pdf in pdfs:
        pages = extract_pdf(
            str(pdf),
            out_dir=st.ingest_dir,
            max_pages=args.max_pages,
            max_images_per_page=args.max_images_per_page,
        )
        all_pages.extend(pages)

    save_pages_jsonl(all_pages, args.out_pages)

    gemini = None
    if args.strategy == "vlm":
        gemini = GeminiClient(st.google_api_key, st.gemini_text_model, st.gemini_vision_model)

    built = build_index_from_pages(
        pages_jsonl=args.out_pages,
        chroma_dir=st.chroma_dir,
        bm25_dir=st.bm25_dir,
        collection_name=args.collection,
        embedding_model_name=st.embedding_model,
        indexing_strategy=args.strategy,
        gemini=gemini,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
    )

    print("OK")
    print("chroma_dir=", built.chroma_dir)
    print("collection=", built.collection_name)
    print("bm25_path=", built.bm25_path)


if __name__ == "__main__":
    main()
