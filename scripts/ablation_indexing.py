from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import sys

# Allow running as: python scripts\ablation_indexing.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from rag.config import load_settings
from rag.index import build_index_from_pages
from rag.llm_gemini import GeminiClient
from rag.pdf_ingest import extract_pdf, save_pages_jsonl
from rag.pipeline import RagPipeline
from rag.retrieval import HybridRetriever
from rag.rerank import CrossEncoderReranker
from rag.types import PipelineOptions


def read_gold(path: str) -> List[Dict]:
    items: List[Dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            items.append(json.loads(line))
    return items


def _safe_read_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def _tesseract_available() -> bool:
    try:
        import pytesseract  # type: ignore

        _ = pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def try_ragas_eval(df: pd.DataFrame, out_path: str) -> Optional[pd.DataFrame]:
    """Optional: run RAGAS if user has an LLM backend configured.

    We intentionally keep this best-effort because RAGAS can require extra API keys.
    """
    try:
        from datasets import Dataset  # type: ignore
        from ragas import evaluate  # type: ignore
        from ragas.metrics import answer_relevancy, faithfulness, context_precision  # type: ignore
    except Exception:
        return None

    if "reference_answer" not in df.columns:
        return None

    # RAGAS expects contexts as list[str]
    rows = []
    for _, r in df.iterrows():
        ctx = r.get("contexts", "")
        contexts = [c for c in str(ctx).split("\n\n---\n\n") if c.strip()]
        rows.append(
            {
                "question": r.get("question", ""),
                "answer": r.get("answer", ""),
                "contexts": contexts,
                "ground_truth": r.get("reference_answer", ""),
                "variant": r.get("variant", ""),
                "id": r.get("id", ""),
            }
        )

    ds = Dataset.from_list(rows)
    # This will use whatever LLM/langchain backend user configured.
    # If not configured, it will throw; we catch and skip.
    try:
        result = evaluate(ds, metrics=[context_precision, faithfulness, answer_relevancy])
    except Exception:
        return None

    score_df = result.to_pandas()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    score_df.to_csv(out_path, index=False, encoding="utf-8-sig")
    return score_df


def main() -> None:
    ap = argparse.ArgumentParser(description="Ablation Exp#1: Indexing strategy (text vs ocr vs vlm)")
    ap.add_argument("--pdf_dir", default="documents")
    ap.add_argument("--gold", required=True, help="jsonl: {id, question, screenshot_path, reference_answer?}")
    ap.add_argument("--out", default="results/ablation_indexing.csv")
    ap.add_argument("--out_summary", default="results/ablation_indexing_summary.csv")
    ap.add_argument("--out_ragas", default="results/ablation_indexing_ragas.csv")
    ap.add_argument("--work_dir", default="results/ablation_indexing")
    ap.add_argument("--collection_base", default="classin_docs")
    ap.add_argument("--chunk_size", type=int, default=1200)
    ap.add_argument("--chunk_overlap", type=int, default=200)
    ap.add_argument("--alpha", type=float, default=0.5)
    ap.add_argument("--no_rerank", action="store_true")
    ap.add_argument("--no_visual", action="store_true")
    ap.add_argument("--prompting", default="cot", choices=["cot", "direct"])
    ap.add_argument("--ragas", action="store_true", help="Try to compute RAGAS metrics (best-effort)")
    args = ap.parse_args()

    st = load_settings()

    pdf_dir = Path(args.pdf_dir)
    pdfs = sorted([p for p in pdf_dir.iterdir() if p.suffix.lower() == ".pdf"])
    if not pdfs:
        raise SystemExit(f"No PDFs found in {pdf_dir}")

    work_dir = Path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    pages_jsonl = str(work_dir / "pages.jsonl")

    # Extract PDFs once
    all_pages = []
    for pdf in pdfs:
        pages = extract_pdf(str(pdf), out_dir=st.ingest_dir)
        all_pages.extend(pages)
    save_pages_jsonl(all_pages, pages_jsonl)

    if not _tesseract_available():
        print("[WARN] Tesseract not available; OCR strategy may produce empty OCR text.")

    gold = read_gold(args.gold)

    gemini = GeminiClient(st.google_api_key, st.gemini_text_model, st.gemini_vision_model)
    reranker = None if args.no_rerank else CrossEncoderReranker(st.reranker_model)

    variants = ["text", "ocr", "vlm"]
    rows: List[Dict] = []

    for strategy in variants:
        chroma_dir = str(work_dir / f"chroma_{strategy}")
        bm25_dir = str(work_dir / f"bm25_{strategy}")
        collection_name = f"{args.collection_base}_{strategy}"

        built = build_index_from_pages(
            pages_jsonl=pages_jsonl,
            chroma_dir=chroma_dir,
            bm25_dir=bm25_dir,
            collection_name=collection_name,
            embedding_model_name=st.embedding_model,
            indexing_strategy=strategy,
            gemini=gemini if strategy == "vlm" else None,
            chunk_size=args.chunk_size,
            chunk_overlap=args.chunk_overlap,
        )

        retriever = HybridRetriever(
            chroma_dir=built.chroma_dir,
            collection_name=built.collection_name,
            bm25_path=built.bm25_path,
            embedding_model_name=st.embedding_model,
        )

        pipe = RagPipeline(gemini=gemini, retriever=retriever, reranker=reranker)

        opts = PipelineOptions(
            hybrid_alpha=float(args.alpha),
            use_rerank=not args.no_rerank,
            use_visual_match=not args.no_visual,
            prompting=args.prompting,
        )

        for item in gold:
            qid = item.get("id")
            question = item.get("question")
            screenshot_path = item.get("screenshot_path")
            ref = item.get("reference_answer")
            if not question or not screenshot_path:
                continue

            img_bytes = _safe_read_bytes(screenshot_path)
            out = pipe.run(question=str(question), screenshot_bytes=img_bytes, options=opts)

            contexts = "\n\n---\n\n".join([c.text for c in out["chunks"]])
            rows.append(
                {
                    "variant": strategy,
                    "id": qid,
                    "question": question,
                    "reference_answer": ref,
                    "answer": out["answer"],
                    "augmented_query": out["augmented_query"],
                    "ui": json.dumps(asdict(out["ui_signal"]), ensure_ascii=False),
                    "top_chunks": json.dumps(
                        [
                            {
                                "chunk_id": c.chunk_id,
                                "score": c.score,
                                "source_pdf": c.metadata.get("source_pdf"),
                                "page": c.metadata.get("page"),
                            }
                            for c in out["chunks"]
                        ],
                        ensure_ascii=False,
                    ),
                    "contexts": contexts,
                }
            )

    df = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False, encoding="utf-8-sig")
    print("Wrote", args.out)

    # Basic summary table
    if not df.empty:
        df_summary = (
            df.assign(answer_len=df["answer"].astype(str).map(len))
            .groupby("variant")
            .agg(n=("id", "count"), avg_answer_len=("answer_len", "mean"))
            .reset_index()
        )
        Path(args.out_summary).parent.mkdir(parents=True, exist_ok=True)
        df_summary.to_csv(args.out_summary, index=False, encoding="utf-8-sig")
        print("Wrote", args.out_summary)

    if args.ragas:
        score_df = try_ragas_eval(df, args.out_ragas)
        if score_df is None:
            print("[WARN] RAGAS not computed (missing deps/config). You can still use the generated CSV for Human Eval.")
        else:
            print("Wrote", args.out_ragas)


if __name__ == "__main__":
    main()
