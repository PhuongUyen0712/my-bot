"""
Merge final dataset with policy:
- Keep old reviewed samples as-is.
- Keep multi-hop samples already kept by interactive review.
- Auto-accept all remaining multi-hop samples not present in reviewed-kept file.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Set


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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", default="gold_dataset_old_to_keep.jsonl")
    ap.add_argument("--multihop_all", default="gold_dataset_multihop_to_review.jsonl")
    ap.add_argument("--multihop_reviewed_keep", default="gold_dataset_multihop_reviewed.jsonl")
    ap.add_argument("--output", default="gold_dataset_final_merged.jsonl")
    args = ap.parse_args()

    old_items = load_jsonl(args.old)
    mh_all = load_jsonl(args.multihop_all)
    mh_kept = load_jsonl(args.multihop_reviewed_keep)

    mh_kept_ids: Set[str] = {sid(x) for x in mh_kept if sid(x)}

    # Remaining = all multi-hop not already in kept file
    mh_remaining = [x for x in mh_all if sid(x) not in mh_kept_ids]

    # Final multi-hop = reviewed kept + remaining auto accepted
    final_mh = mh_kept + mh_remaining

    # Merge with old set; avoid duplicates by ID (first occurrence wins)
    merged: List[Dict] = []
    seen: Set[str] = set()
    for group in (old_items, final_mh):
        for item in group:
            item_id = sid(item)
            if item_id and item_id in seen:
                continue
            if item_id:
                seen.add(item_id)
            merged.append(item)

    write_jsonl(args.output, merged)

    print("✅ Merge complete")
    print(f"Old kept: {len(old_items)}")
    print(f"Multi-hop reviewed keep: {len(mh_kept)}")
    print(f"Multi-hop remaining auto-accepted: {len(mh_remaining)}")
    print(f"Final merged total: {len(merged)}")
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
