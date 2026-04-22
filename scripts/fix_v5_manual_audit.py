"""Fix stu_hyb_005 with correct page reference for Dynamic Island on mobile"""
import json
import csv
from pathlib import Path

# Load v5
v5_records = []
with open('dataset/gold_dataset_hybrid_ui_draft_v5.jsonl', encoding='utf-8') as f:
    for line in f:
        if not line.strip():
            continue
        v5_records.append(json.loads(line))

print(f"Loaded {len(v5_records)} records from v5")

# Index by ID
v5_by_id = {r['id']: r for r in v5_records}

# Manual fix for stu_hyb_005
FIX = {
    'stu_hyb_005': {
        'issue': 'Page 61 is password reset, not Dynamic Island',
        'fix_type': 'replace_page_and_answer',
        'old_source_pages': [61],
        'new_source_pages': [66],
        'old_screenshot_path': 'results/ingest/images/ClassIn-Student-Handbook/page_0061_img_00.png',
        'new_screenshot_path': 'results/ingest/images/ClassIn-Student-Handbook/page_0066_img_00.png',
        'old_question': 'Trên giao diện mobile có thanh Dynamic Island, muốn vào lớp ngay thì bạn bấm entry point nào?',
        'new_question': 'Trên giao diện mobile có thanh Dynamic Island hiển thị lớp đang diễn ra, muốn vào lớp ngay thì bạn bấm entry point nào?',
        'old_reference_answer': 'Nhấn trực tiếp vào Dynamic Island rồi chọn \'Vào lớp\'. Đây là lối vào nhanh nhất khi lớp đang hiển thị trên thanh động.',
        'new_reference_answer': 'Nhấn trực tiếp vào thanh Dynamic Island. Khi có lớp đang diễn ra, lớp học sẽ hiển thị ở thanh này và học viên có thể vào lớp trực tiếp từ đó.',
    }
}

# Apply fix
change_log = []
v5_fixed = []

for record in v5_records:
    rec_id = record['id']
    
    if rec_id in FIX:
        fix_spec = FIX[rec_id]
        old_record = record.copy()
        
        # Apply fix
        record['question'] = fix_spec['new_question']
        record['reference_answer'] = fix_spec['new_reference_answer']
        record['screenshot_path'] = fix_spec['new_screenshot_path']
        record['meta']['source_pages'] = fix_spec['new_source_pages']
        
        # Verify screenshot exists
        screenshot_path = Path(fix_spec['new_screenshot_path'])
        if not screenshot_path.exists():
            print(f"⚠️  WARNING: Screenshot not found: {fix_spec['new_screenshot_path']}")
        else:
            print(f"✓ Screenshot verified: {fix_spec['new_screenshot_path']}")
        
        # Change log entry
        change_log.append({
            'id': rec_id,
            'action': 'fixed',
            'issue': fix_spec['issue'],
            'fix_type': fix_spec['fix_type'],
            'old_source_pages': str(fix_spec['old_source_pages']),
            'new_source_pages': str(fix_spec['new_source_pages']),
            'old_question': fix_spec['old_question'],
            'new_question': fix_spec['new_question'],
            'old_reference_answer': fix_spec['old_reference_answer'][:100],
            'new_reference_answer': fix_spec['new_reference_answer'][:100],
            'notes': f"Replaced page 61 (password reset) with page 66 (Dynamic Island mobile entry)",
        })
        
        print(f"\n✓ Fixed {rec_id}")
        print(f"  Issue: {fix_spec['issue']}")
        print(f"  Old pages: {fix_spec['old_source_pages']} → New pages: {fix_spec['new_source_pages']}")
        print(f"  Old Q: {fix_spec['old_question'][:80]}...")
        print(f"  New Q: {fix_spec['new_question'][:80]}...")
    else:
        # No changes
        change_log.append({
            'id': rec_id,
            'action': 'unchanged',
            'issue': 'N/A',
            'fix_type': 'N/A',
            'old_source_pages': str(record['meta']['source_pages']),
            'new_source_pages': str(record['meta']['source_pages']),
            'old_question': record['question'],
            'new_question': record['question'],
            'old_reference_answer': record['reference_answer'][:100],
            'new_reference_answer': record['reference_answer'][:100],
            'notes': 'Passed audit, no changes needed',
        })
    
    v5_fixed.append(record)

# Write v5_fixed JSONL
output_jsonl = 'dataset/gold_dataset_hybrid_ui_draft_v5_fixed.jsonl'
with open(output_jsonl, 'w', encoding='utf-8') as f:
    for record in v5_fixed:
        f.write(json.dumps(record, ensure_ascii=False) + '\n')

print(f"\n✓ Written {len(v5_fixed)} records to {output_jsonl}")

# Write change log CSV
output_csv = 'dataset/hybrid_ui_v5_fixed_change_log.csv'
with open(output_csv, 'w', newline='', encoding='utf-8') as f:
    fieldnames = ['id', 'action', 'issue', 'fix_type', 'old_source_pages', 'new_source_pages', 
                  'old_question', 'new_question', 'old_reference_answer', 'new_reference_answer', 'notes']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(change_log)

print(f"✓ Written change log to {output_csv}")

# Final validation
print("\n" + "="*80)
print("VALIDATION")
print("="*80)

# Check counts
print(f"Total records: {len(v5_fixed)}")
role_counts = {}
for r in v5_fixed:
    role = r['meta']['role']
    role_counts[role] = role_counts.get(role, 0) + 1
print(f"Role distribution: {role_counts}")

# Check all hybrid_ui
all_hybrid_ui = all(r['meta'].get('context_type') == 'hybrid_ui' for r in v5_fixed)
print(f"All context_type=hybrid_ui: {all_hybrid_ui}")

# Check all requires_ui
all_requires_ui = all(bool(r['meta'].get('requires_ui')) for r in v5_fixed)
print(f"All requires_ui=true: {all_requires_ui}")

# Check duplicates
questions = [r['question'] for r in v5_fixed]
answers = [r['reference_answer'] for r in v5_fixed]
dup_q = len(questions) - len(set(questions))
dup_a = len(answers) - len(set(answers))
print(f"Duplicate questions: {dup_q}")
print(f"Duplicate answers: {dup_a}")

# Check screenshot paths exist
missing_screenshots = []
for r in v5_fixed:
    path = Path(r['screenshot_path'])
    if not path.exists():
        missing_screenshots.append(r['id'])

if missing_screenshots:
    print(f"⚠️  Missing screenshots for: {missing_screenshots}")
else:
    print(f"✓ All screenshot paths exist")

# Check actions
actions = {}
for entry in change_log:
    action = entry['action']
    actions[action] = actions.get(action, 0) + 1
print(f"\nActions: {actions}")

print("\n" + "="*80)
print("DONE")
print("="*80)
