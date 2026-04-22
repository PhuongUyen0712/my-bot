"""Analyze hybrid_ui final 50 to understand coverage"""
import json
from collections import Counter

records = []
with open('dataset/gold_dataset_hybrid_ui_final_50.jsonl', encoding='utf-8') as f:
    for line in f:
        if not line.strip():
            continue
        records.append(json.loads(line))

print("HYBRID_UI FINAL 50 COVERAGE ANALYSIS")
print("=" * 80)

# Categories
categories = Counter(r['meta'].get('category', 'uncategorized') for r in records)
print("\nCategories covered:")
for cat, count in sorted(categories.items()):
    print(f"  {cat}: {count}")

# Student vs Teacher
roles = Counter(r['meta']['role'] for r in records)
print(f"\nRole distribution:")
for role, count in sorted(roles.items()):
    print(f"  {role}: {count}")

# Difficulty
difficulties = Counter(r['meta']['difficulty'] for r in records)
print(f"\nDifficulty distribution:")
for diff in ['easy', 'medium', 'hard']:
    print(f"  {diff}: {difficulties.get(diff, 0)}")

# Question types
qtypes = Counter(r['meta']['question_type'] for r in records)
print(f"\nQuestion types:")
for qtype, count in sorted(qtypes.items()):
    print(f"  {qtype}: {count}")

# Topics/Categories by role
print(f"\nTopics by role (student):")
stu = [r for r in records if r['meta']['role'] == 'student']
stu_cats = Counter(r['meta'].get('category') for r in stu)
for cat, count in sorted(stu_cats.items()):
    print(f"  {cat}: {count}")

print(f"\nTopics by role (teacher):")
tch = [r for r in records if r['meta']['role'] == 'teacher']
tch_cats = Counter(r['meta'].get('category') for r in tch)
for cat, count in sorted(tch_cats.items()):
    print(f"  {cat}: {count}")

# Source pages used
pages = []
for r in records:
    pages.extend(r['meta']['source_pages'])
page_counts = Counter(pages)
print(f"\nMost cited pages (top 10):")
for page, count in page_counts.most_common(10):
    print(f"  page {page}: {count} times")

# Least cited pages
print(f"\nLeast cited pages (bottom 10 that appear):")
for page, count in sorted(page_counts.items(), key=lambda x: x[1])[:10]:
    print(f"  page {page}: {count} times")
