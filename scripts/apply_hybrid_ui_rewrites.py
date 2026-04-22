"""
Apply semantic quality rewrites to hybrid UI dataset v3 → v4.
Guided by hybrid_ui_rewrite_plan_v1.csv
"""
import json
import csv
from pathlib import Path
from collections import Counter

WORKSPACE = Path("e:/o g/Cao học/Master/Tốt nghiệp/my-bot")
V3_PATH = WORKSPACE / "dataset" / "gold_dataset_hybrid_ui_draft_v3.jsonl"
PLAN_PATH = WORKSPACE / "dataset" / "hybrid_ui_rewrite_plan_v1.csv"
V4_PATH = WORKSPACE / "dataset" / "gold_dataset_hybrid_ui_draft_v4.jsonl"
V4_REPORT_PATH = WORKSPACE / "dataset" / "hybrid_ui_v4_quality_report.csv"


def load_v3():
    """Load v3 dataset."""
    records = []
    with open(V3_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    print(f"Loaded {len(records)} records from v3")
    return records


def load_rewrite_plan():
    """Load rewrite plan."""
    plan = {}
    with open(PLAN_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            record_id = row["id"]
            plan[record_id] = row
    print(f"Loaded rewrite plan for {len(plan)} records")
    return plan


def apply_rewrites(v3_records, plan):
    """Apply rewrites according to plan."""
    v4_records = []
    rewrite_count = 0
    keep_count = 0
    
    for rec in v3_records:
        rec_id = rec["id"]
        if rec_id not in plan:
            print(f"WARNING: {rec_id} not in plan, keeping as-is")
            v4_records.append(rec)
            keep_count += 1
            continue
        
        action = plan[rec_id]["action_type"]
        
        if action == "keep":
            # Keep original
            v4_records.append(rec)
            keep_count += 1
        elif action == "rewrite":
            # Apply rewrite
            revised_q = plan[rec_id]["revised_question"].strip()
            revised_a = plan[rec_id]["revised_reference_answer"].strip()
            
            if not revised_q or not revised_a:
                print(f"WARNING: {rec_id} has empty revised Q/A, keeping original")
                v4_records.append(rec)
                keep_count += 1
            else:
                # Create rewritten record
                new_rec = rec.copy()
                new_rec["question"] = revised_q
                new_rec["reference_answer"] = revised_a
                v4_records.append(new_rec)
                rewrite_count += 1
        else:
            print(f"WARNING: {rec_id} unknown action {action}, keeping original")
            v4_records.append(rec)
            keep_count += 1
    
    print(f"Applied rewrites: {rewrite_count} rewritten, {keep_count} kept")
    return v4_records


def validate_v4(records):
    """Validate v4 quality."""
    issues = []
    
    # Count checks
    total = len(records)
    expected_total = 50
    if total != expected_total:
        issues.append(f"Total count {total} != expected {expected_total}")
    
    role_counts = Counter(r["meta"]["role"] for r in records)
    if role_counts["student"] != 20:
        issues.append(f"Student count {role_counts['student']} != 20")
    if role_counts["teacher"] != 30:
        issues.append(f"Teacher count {role_counts['teacher']} != 30")
    
    # Screenshot path checks
    non_empty_screenshot = sum(1 for r in records if r.get("screenshot_path", "").strip())
    if non_empty_screenshot != total:
        issues.append(f"Non-empty screenshot_path {non_empty_screenshot} != {total}")
    
    existing_screenshots = 0
    for r in records:
        sp = r.get("screenshot_path", "").strip()
        if sp:
            full_path = WORKSPACE / sp
            if full_path.exists():
                existing_screenshots += 1
            else:
                issues.append(f"{r['id']}: screenshot not found {sp}")
    
    # Duplicate checks
    questions = [r["question"] for r in records]
    answers = [r["reference_answer"] for r in records]
    
    q_counts = Counter(questions)
    dup_q = [(q, c) for q, c in q_counts.items() if c > 1]
    if dup_q:
        for q, c in dup_q:
            issues.append(f"Duplicate question ({c}x): {q[:60]}...")
    
    a_counts = Counter(answers)
    dup_a = [(a, c) for a, c in a_counts.items() if c > 1]
    if dup_a:
        for a, c in dup_a:
            issues.append(f"Duplicate answer ({c}x): {a[:60]}...")
    
    # Placeholder checks
    placeholder_patterns = [
        "mở đúng khu vực",
        "chọn mục phù hợp",
        "đi theo nhánh phù hợp",
        "xác nhận thông tin",
        "kiểm tra trạng thái hiện tại",
        "các trường bắt buộc",
        "mục tương ứng",
        "khu vực tương ứng"
    ]
    
    for rec in records:
        q = rec["question"]
        a = rec["reference_answer"]
        for pattern in placeholder_patterns:
            if pattern in q or pattern in a:
                issues.append(f"{rec['id']}: potential placeholder '{pattern}'")
                break
    
    # Answer length checks (essay detection)
    for rec in records:
        a = rec["reference_answer"]
        sentence_count = a.count(". ") + a.count("。")
        word_count = len(a)
        if sentence_count > 4 or word_count > 300:
            issues.append(f"{rec['id']}: answer too long ({sentence_count} sentences, {word_count} chars)")
    
    # Summary
    summary = {
        "total_rows": total,
        "student_count": role_counts.get("student", 0),
        "teacher_count": role_counts.get("teacher", 0),
        "non_empty_screenshot": non_empty_screenshot,
        "existing_screenshot_files": existing_screenshots,
        "duplicate_question_count": len(dup_q),
        "duplicate_answer_count": len(dup_a),
        "total_issues": len(issues)
    }
    
    return summary, issues


def write_v4(records):
    """Write v4 JSONL."""
    with open(V4_PATH, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Wrote {len(records)} records to {V4_PATH}")


def write_report(summary, issues):
    """Write quality report."""
    with open(V4_REPORT_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        for k, v in summary.items():
            writer.writerow([k, v])
        
        writer.writerow([])
        writer.writerow(["issue_detail"])
        for issue in issues:
            writer.writerow([issue])
    
    print(f"Wrote quality report to {V4_REPORT_PATH}")


def main():
    print("=== LOADING V3 ===")
    v3_records = load_v3()
    
    print("\n=== LOADING REWRITE PLAN ===")
    plan = load_rewrite_plan()
    
    print("\n=== APPLYING REWRITES ===")
    v4_records = apply_rewrites(v3_records, plan)
    
    print("\n=== VALIDATING V4 ===")
    summary, issues = validate_v4(v4_records)
    
    print("\n=== V4 SUMMARY ===")
    for k, v in summary.items():
        print(f"{k}: {v}")
    
    if issues:
        print(f"\n=== ISSUES ({len(issues)}) ===")
        for issue in issues[:20]:  # Show first 20
            print(f"  - {issue}")
        if len(issues) > 20:
            print(f"  ... and {len(issues) - 20} more")
    else:
        print("\n=== NO ISSUES - READY FOR REVIEW ===")
    
    print("\n=== WRITING V4 ===")
    write_v4(v4_records)
    write_report(summary, issues)
    
    print("\n=== OUTPUT PATHS ===")
    print(V4_PATH)
    print(V4_REPORT_PATH)
    
    # Self-check questions
    print("\n=== SELF-CHECK ===")
    print(f"1. Clear visible_ui_anchor for each rewritten item? Check plan CSV")
    print(f"2. Question answerable in broad intent from text, sharper with UI? Manual review needed")
    print(f"3. Answer names exact visible control/path/state? Check revised_reference_answer column")
    print(f"4. Text-only baseline likely more generic than UI-aware here? Domain logic check")
    print(f"5. Answer concise non-essay-like? See long answer issues above")
    print(f"6. Quota and counts valid? See summary above")


if __name__ == "__main__":
    main()
