"""
Export final dataset to RAGAS-friendly schema.
Output fields:
- user_input
- reference
- reference_contexts
- metadata

Notes:
- `response` and `retrieved_contexts` are left empty placeholders for model outputs during evaluation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List


def load_jsonl(path: str) -> List[Dict]:
    rows: List[Dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="gold_dataset_final.jsonl")
    ap.add_argument("--output", default="results/ragas/gold_dataset_ragas.jsonl")
    args = ap.parse_args()

    samples = load_jsonl(args.input)
    converted: List[Dict] = []

    for s in samples:
        meta = s.get("meta", {}) or {}
        sources = meta.get("sources") or []

        reference_contexts: List[str] = []
        if isinstance(sources, list) and sources:
            for src in sources:
                if not isinstance(src, dict):
                    continue
                src_pdf = src.get("source_pdf", "unknown")
                page = src.get("page", "unknown")
                reference_contexts.append(f"{src_pdf} - page {page}")
        else:
            src_pdf = meta.get("source_pdf", "unknown")
            page = meta.get("page", "unknown")
            reference_contexts.append(f"{src_pdf} - page {page}")

        converted.append(
            {
                "id": s.get("id"),
                "user_input": s.get("question", ""),
                "reference": s.get("reference_answer", ""),
                "response": "",
                "retrieved_contexts": [],
                "reference_contexts": reference_contexts,
                "metadata": {
                    "difficulty": meta.get("difficulty", "unknown"),
                    "question_type": meta.get("question_type", "unknown"),
                    "question_style": meta.get("question_style", "unknown"),
                    "tags": meta.get("tags", []),
                    "screenshot_path": s.get("screenshot_path", ""),
                },
            }
        )

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for row in converted:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print("✅ Exported RAGAS format")
    print(f"Input: {args.input}")
    print(f"Output: {args.output}")
    print(f"Rows: {len(converted)}")


if __name__ == "__main__":
    main()
