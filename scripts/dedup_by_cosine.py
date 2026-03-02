"""
Deduplicate dataset by cosine similarity using sentence-transformer embeddings.
Rule: remove later sample if cosine(sim) > threshold with any earlier kept sample.
Text used for embedding: question + reference_answer.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from sentence_transformers import SentenceTransformer


def load_jsonl(path: str) -> List[Dict]:
    items: List[Dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                items.append(json.loads(line))
    return items


def write_jsonl(path: str, items: List[Dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")


def sid(sample: Dict) -> str:
    return str(sample.get("id", "")).strip()


def combine_text(sample: Dict) -> str:
    q = (sample.get("question") or "").strip()
    a = (sample.get("reference_answer") or "").strip()
    return f"Question: {q}\nAnswer: {a}"


def cosine_matrix_unit(x: np.ndarray) -> np.ndarray:
    return np.matmul(x, x.T)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="gold_dataset_final_merged.jsonl")
    ap.add_argument("--output", default="gold_dataset_final.jsonl")
    ap.add_argument("--report", default="results/dedup_report.json")
    ap.add_argument("--threshold", type=float, default=0.9)
    ap.add_argument("--model", default="sentence-transformers/all-MiniLM-L6-v2")
    args = ap.parse_args()

    samples = load_jsonl(args.input)
    texts = [combine_text(s) for s in samples]

    model = SentenceTransformer(args.model)
    emb = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    emb = np.asarray(emb, dtype=np.float32)

    sim = cosine_matrix_unit(emb)

    keep_mask = np.ones(len(samples), dtype=bool)
    removed_pairs: List[Tuple[int, int, float]] = []

    for i in range(len(samples)):
        if not keep_mask[i]:
            continue
        for j in range(i + 1, len(samples)):
            if not keep_mask[j]:
                continue
            s = float(sim[i, j])
            if s > args.threshold:
                keep_mask[j] = False
                removed_pairs.append((i, j, s))

    kept = [samples[i] for i in range(len(samples)) if keep_mask[i]]
    removed = [samples[i] for i in range(len(samples)) if not keep_mask[i]]

    write_jsonl(args.output, kept)

    report = {
        "input": args.input,
        "output": args.output,
        "threshold": args.threshold,
        "model": args.model,
        "before": len(samples),
        "after": len(kept),
        "removed": len(removed),
        "removed_pairs": [
            {
                "keep_index": i,
                "remove_index": j,
                "keep_id": sid(samples[i]),
                "remove_id": sid(samples[j]),
                "cosine": round(s, 6),
            }
            for i, j, s in removed_pairs
        ],
    }

    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("✅ Dedup complete")
    print(f"Before: {len(samples)}")
    print(f"After: {len(kept)}")
    print(f"Removed: {len(removed)}")
    print(f"Threshold: {args.threshold}")
    print(f"Report: {args.report}")


if __name__ == "__main__":
    main()
