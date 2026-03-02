from __future__ import annotations

import json
import statistics as st
from collections import Counter


def main() -> None:
    items = [
        json.loads(line)
        for line in open("gold_dataset_final.jsonl", "r", encoding="utf-8")
        if line.strip()
    ]

    q_words = [len((i.get("question") or "").split()) for i in items]
    a_words = [len((i.get("reference_answer") or "").split()) for i in items]

    tags = Counter()
    src_counts = []
    for item in items:
        meta = item.get("meta", {}) or {}
        tags.update(meta.get("tags") or [])
        sources = meta.get("sources") or []
        src_counts.append(len(sources) if sources else 1)

    q_sorted = sorted(q_words)
    a_sorted = sorted(a_words)
    q_p90 = q_sorted[int(0.9 * (len(q_sorted) - 1))] if q_sorted else 0
    a_p90 = a_sorted[int(0.9 * (len(a_sorted) - 1))] if a_sorted else 0

    multisource_ratio = (
        (sum(1 for c in src_counts if c >= 2) / len(src_counts) * 100.0) if src_counts else 0.0
    )

    print(f"TOTAL {len(items)}")
    print(
        f"Q_WORDS_AVG {st.mean(q_words):.2f} MEDIAN {st.median(q_words)} P90 {q_p90}"
        if q_words
        else "Q_WORDS_AVG 0 MEDIAN 0 P90 0"
    )
    print(
        f"A_WORDS_AVG {st.mean(a_words):.2f} MEDIAN {st.median(a_words)} P90 {a_p90}"
        if a_words
        else "A_WORDS_AVG 0 MEDIAN 0 P90 0"
    )
    print(f"UNIQUE_TAGS {len(tags)}")
    print(f"TOP10_TAGS {tags.most_common(10)}")
    print(f"MULTISOURCE_RATIO {multisource_ratio:.2f}")


if __name__ == "__main__":
    main()
