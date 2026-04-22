#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Display sample records from the dataset."""

import json
import sys

with open("dataset/gold_dataset_hybrid_ui_draft.jsonl", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

print("=" * 80)
print("SAMPLE PREVIEW: HYBRID UI DATASET")
print("=" * 80)

# Show 3 diverse samples
sample_ids = ["stu_hyb_001", "tch_hyb_001", "tch_hyb_010"]

for sample_id in sample_ids:
    sample = next((r for r in records if r["id"] == sample_id), None)
    if not sample:
        continue
    
    print(f"\n{'='*80}")
    print(f"SAMPLE ID: {sample['id']}")
    print(f"{'='*80}")
    print(f"\nRole: {sample['meta']['role'].upper()}")
    print(f"Difficulty: {sample['meta']['difficulty']}")
    print(f"Type: {sample['meta']['question_type']}")
    print(f"Category: {sample['meta'].get('category', 'N/A')}")
    print(f"Source: {sample['meta']['source_pdf']} - Pages {sample['meta']['source_pages']}")
    
    print(f"\nQUESTION:")
    print(f"  {sample['question']}")
    
    print(f"\nREFERENCE ANSWER:")
    answer = sample['reference_answer']
    # Wrap text at 75 chars
    words = answer.split()
    line = "  "
    for word in words:
        if len(line) + len(word) + 1 > 75:
            print(line)
            line = "  "
        line += word + " "
    if line.strip():
        print(line)
    
    print(f"\nReasoning:")
    print(f"  {sample['meta'].get('reasoning', 'N/A')}")

print(f"\n{'='*80}")
print(f"Total samples in dataset: {len(records)}")
print(f"{'='*80}")
