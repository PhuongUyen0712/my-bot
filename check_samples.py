import json
recs = []
with open("dataset/gold_dataset_hybrid_ui_draft.jsonl", encoding="utf-8") as f:
    for line in f:
        recs.append(json.loads(line))

print(f"Total samples: {len(recs)}")
print(f"Student samples: {sum(1 for r in recs if r['meta']['role'] == 'student')}")
print(f"Teacher samples: {sum(1 for r in recs if r['meta']['role'] == 'teacher')}")

# Find all IDs
ids = sorted([r['id'] for r in recs])
print(f"\nGenerated IDs: {ids[:10]}...")
