"""List all v5 records for manual audit"""
import json

records = []
with open('dataset/gold_dataset_hybrid_ui_draft_v5.jsonl', encoding='utf-8') as f:
    for line in f:
        if not line.strip():
            continue
        records.append(json.loads(line))

print(f"Total records: {len(records)}\n")

for r in records:
    print(f"{r['id']:16} page {str(r['meta']['source_pages']):12} {r['question'][:85]}")
