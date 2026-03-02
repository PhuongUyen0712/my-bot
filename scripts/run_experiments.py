from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import sys

# Allow running as: python scripts\run_experiments.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from rag.config import load_settings
from rag.llm_gemini import GeminiClient
from rag.pipeline import RagPipeline
from rag.retrieval import HybridRetriever
from rag.rerank import CrossEncoderReranker
from rag.types import PipelineOptions


def read_gold(path: str):
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            items.append(json.loads(line))
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", required=True)
    ap.add_argument("--out", default="results/experiments.csv")
    ap.add_argument("--collection", default="classin_docs")
    ap.add_argument("--bm25_path", default=None)
    ap.add_argument("--variants", default="all", help="all|baseline|proposed")
    args = ap.parse_args()

    st = load_settings()

    bm25_path = args.bm25_path
    if bm25_path is None:
        bm25_path = str(Path(st.bm25_dir) / f"{args.collection}_bm25.pkl")

    gemini = GeminiClient(st.google_api_key, st.gemini_text_model, st.gemini_vision_model)

    retriever = HybridRetriever(
        chroma_dir=st.chroma_dir,
        collection_name=args.collection,
        bm25_path=bm25_path,
        embedding_model_name=st.embedding_model,
    )

    reranker = CrossEncoderReranker(st.reranker_model)
    pipe = RagPipeline(gemini=gemini, retriever=retriever, reranker=reranker)

    gold = read_gold(args.gold)

    # 5 experiments as options (you still need to build proper indexes for indexing ablation)
    variants = []
    if args.variants in ("all", "baseline"):
        variants.append(("dense_only_no_rerank_no_visual_direct", PipelineOptions(hybrid_alpha=1.0, use_rerank=False, use_visual_match=False, prompting="direct")))
    if args.variants in ("all", "proposed"):
        variants.append(("hybrid_rerank_visual_cot", PipelineOptions(hybrid_alpha=0.5, use_rerank=True, use_visual_match=True, prompting="cot")))

    rows = []
    for vname, opts in variants:
        for item in gold:
            qid = item.get("id")
            question = item.get("question")
            screenshot_path = item.get("screenshot_path")
            if not question or not screenshot_path:
                continue
            with open(screenshot_path, "rb") as f:
                img_bytes = f.read()

            out = pipe.run(question=question, screenshot_bytes=img_bytes, options=opts)
            rows.append(
                {
                    "variant": vname,
                    "id": qid,
                    "question": question,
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
                }
            )

    df = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False, encoding="utf-8-sig")
    print("Wrote", args.out)


if __name__ == "__main__":
    main()
