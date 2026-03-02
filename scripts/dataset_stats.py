from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List


def read_jsonl(path: str) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            items.append(json.loads(line))
    return items


def main() -> None:
    ap = argparse.ArgumentParser(description="Dataset statistics for gold JSONL")
    ap.add_argument("--input", default="gold_dataset_reviewed.jsonl")
    ap.add_argument("--out", default="results/dataset_stats.txt")
    args = ap.parse_args()

    items = read_jsonl(args.input)

    question_types = Counter([(i.get("meta", {}) or {}).get("question_type", "unknown") for i in items])
    difficulties = Counter([(i.get("meta", {}) or {}).get("difficulty", "unknown") for i in items])
    styles = Counter([(i.get("meta", {}) or {}).get("question_style", "unknown") for i in items])

    multihop_items = [i for i in items if (i.get("meta", {}) or {}).get("question_style") == "multihop"]
    multihop_types = Counter([(i.get("meta", {}) or {}).get("question_type", "unknown") for i in multihop_items])

    lines: List[str] = []
    lines.append(f"input={args.input}")
    lines.append(f"records={len(items)}")
    lines.append("")

    lines.append("overall_question_type=")
    for k, v in sorted(question_types.items()):
        lines.append(f"  {k}: {v}")
    lines.append("")

    lines.append("overall_difficulty=")
    for k, v in sorted(difficulties.items()):
        lines.append(f"  {k}: {v}")
    lines.append("")

    lines.append("overall_question_style=")
    for k, v in sorted(styles.items()):
        lines.append(f"  {k}: {v}")
    lines.append("")

    lines.append(f"multihop_records={len(multihop_items)}")
    lines.append("multihop_question_type=")
    for k, v in sorted(multihop_types.items()):
        lines.append(f"  {k}: {v}")
    lines.append("")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")

    print(out_path.as_posix())


if __name__ == "__main__":
    main()
