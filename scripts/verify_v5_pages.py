"""Verify page content matches for all v5 records"""
import json
from pathlib import Path

# Load pages.jsonl for reference
pages = {}
with open('results/ingest/pages.jsonl', encoding='utf-8') as f:
    for line in f:
        if not line.strip():
            continue
        page_data = json.loads(line)
        key = (Path(page_data['source_pdf']).name, page_data['page'])
        pages[key] = page_data['text']

# Load v5 records
v5_records = []
with open('dataset/gold_dataset_hybrid_ui_draft_v5.jsonl', encoding='utf-8') as f:
    for line in f:
        if not line.strip():
            continue
        v5_records.append(json.loads(line))

print(f"Total v5 records: {len(v5_records)}\n")
print("="*80)

# Check each record
mismatches = []
for record in v5_records:
    rec_id = record['id']
    question = record['question']
    answer = record['reference_answer']
    source_pdf = record['meta']['source_pdf']
    source_pages = record['meta']['source_pages']
    
    # Get page content
    page_texts = []
    for page_num in source_pages:
        key = (source_pdf, page_num)
        if key in pages:
            page_texts.append(pages[key])
    
    combined_text = ' '.join(page_texts).lower()
    
    # Extract key terms from Q/A
    qa_text = (question + ' ' + answer).lower()
    
    # Check for potential mismatches
    suspicious = False
    reasons = []
    
    # Check stu_hyb_005 specifically (known bad)
    if rec_id == 'stu_hyb_005':
        suspicious = True
        reasons.append("Page 61 is password reset, not Dynamic Island")
    
    # Check if Dynamic Island is claimed but page doesn't mention it
    if 'dynamic island' in qa_text and 'dynamic island' not in combined_text:
        suspicious = True
        reasons.append("Claims Dynamic Island but not in page text")
    
    # Check if password/login is in page but not in Q/A about other features
    if ('mật khẩu' in combined_text or 'đăng nhập' in combined_text or 'lấy lại' in combined_text):
        if not any(kw in qa_text for kw in ['mật khẩu', 'password', 'đăng nhập', 'login', 'lấy lại']):
            suspicious = True
            reasons.append("Page is about login/password but Q/A is not")
    
    if suspicious:
        mismatches.append({
            'id': rec_id,
            'question': question[:100],
            'source_pages': source_pages,
            'page_snippet': combined_text[:200],
            'reasons': reasons
        })
        print(f"\n❌ {rec_id}")
        print(f"   Pages: {source_pages}")
        print(f"   Q: {question[:80]}...")
        print(f"   Page text: {combined_text[:150]}...")
        print(f"   Issues: {'; '.join(reasons)}")

print("\n" + "="*80)
print(f"\nTotal suspicious records: {len(mismatches)}")

# Show all IDs
if mismatches:
    print("\nSuspicious IDs:")
    for m in mismatches:
        print(f"  - {m['id']}: {', '.join(m['reasons'])}")
