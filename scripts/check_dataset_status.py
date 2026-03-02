"""Quick check of current dataset status."""
import json
from collections import Counter
from pathlib import Path

jsonl_path = "gold_dataset_reviewed.jsonl"

items = []
for line in open(jsonl_path, 'r', encoding='utf-8'):
    if not line.strip():
        continue
    items.append(json.loads(line))

print(f"📊 HIỆN TRẠNG DATASET")
print(f"{'='*60}")
print(f"Tổng câu: {len(items)}")

qt = Counter([(i.get('meta',{}) or {}).get('question_type','unknown') for i in items])
qstyle = Counter([(i.get('meta',{}) or {}).get('question_style','unknown') for i in items])
diff = Counter([(i.get('meta',{}) or {}).get('difficulty','unknown') for i in items])

print(f"\n✓ Question Type:")
for k, v in sorted(qt.items()):
    pct = f"({v*100//len(items)}%)" if len(items) > 0 else ""
    print(f"    {k}: {v} {pct}")

print(f"\n✓ Question Style:")
for k, v in sorted(qstyle.items()):
    pct = f"({v*100//len(items)}%)" if len(items) > 0 else ""
    print(f"    {k}: {v} {pct}")

print(f"\n✓ Difficulty:")
for k, v in sorted(diff.items()):
    pct = f"({v*100//len(items)}%)" if len(items) > 0 else ""
    print(f"    {k}: {v} {pct}")

print(f"\n{'='*60}")
print(f"✓ Mục tiêu: 120 câu tổng cộng")
print(f"✓ Còn cần: {max(0, 120 - len(items))} câu")
