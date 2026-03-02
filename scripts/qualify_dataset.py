"""
Auto-qualify multi-hop samples. 
Rule-based checker: 2 sources, specific UI mentions, word count, etc.
"""
import json
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple


def _count_steps(answer: str) -> int:
    """Count structured steps (Bước N, numbered, bullets)."""
    # Pattern: "Bước N", "1.", "2.", etc., bullet points
    patterns = [
        r'Bước\s*\d+',
        r'^\d+\.',
        r'^[-•*]\s',
    ]
    
    lines = answer.split('\n')
    steps = 0
    for line in lines:
        for pattern in patterns:
            if re.search(pattern, line):
                steps += 1
                break
    return steps


def _has_specific_ui_terms(answer: str) -> bool:
    """Check for specific UI mentions (button names, menu names, etc)."""
    ui_terms = [
        r'nút\s+["\'][\w\s]+["\']',  # button "name"
        r'menu\s+["\'][\w\s]+["\']',  # menu "name"
        r'chọn\s+["\'][\w\s]+["\']',  # select "name"
        r'nhấn\s+["\'][\w\s]+["\']',  # press "name"
        r'click\s+["\'][\w\s]+["\']',  # click "name"
        r'tab\s+["\'][\w\s]+["\']',   # tab "name"
        r'ô\s+["\'][\w\s]+["\']',     # field "name"
    ]
    
    for pattern in ui_terms:
        if re.search(pattern, answer, re.IGNORECASE):
            return True
    return False


def _is_too_vague(answer: str) -> bool:
    """Detect overly vague/generic answers."""
    vague_patterns = [
        r'truy cập vào giao diện',
        r'truy cập vào mục',
        r'tìm và xác định',
        r'không đủ thông tin',
        r'không cung cấp',
        r'cần thêm thông tin',
    ]
    
    answer_lower = answer.lower()
    for pattern in vague_patterns:
        if re.search(pattern, answer_lower):
            return True
    return False


def _has_multiple_sources(meta: Dict) -> bool:
    """Check if has 2+ sources."""
    sources = meta.get('sources', [])
    if isinstance(sources, list) and len(sources) >= 2:
        return True
    return False


def qualify_sample(sample: Dict) -> Tuple[bool, List[str]]:
    """
    Qualify a sample. Returns (qualified: bool, issues: List[str]).
    
    Rules:
    - Multi-hop: must have 2+ sources, min 5 steps, must mention specific UI, not vague
    - Single-hop: can be more lenient
    """
    question = sample.get('question', '')
    answer = sample.get('reference_answer', '')
    meta = sample.get('meta', {}) or {}
    
    qtype = meta.get('question_type', 'unknown')
    
    issues = []
    
    # Generic checks
    if len(answer) < 50:
        issues.append("Answer too short (<50 chars)")
    
    if _is_too_vague(answer):
        issues.append("Vague/generic phrases")
    
    # Multi-hop specific checks
    if qtype.startswith('multi-hop'):
        if not _has_multiple_sources(meta):
            issues.append("Missing 2+ sources")
        
        steps = _count_steps(answer)
        if steps < 3:  # Multi-hop should have multiple steps
            issues.append(f"Too few steps ({steps}, min 3)")
        
        if not _has_specific_ui_terms(answer):
            issues.append("No specific UI mentions")
    
    qualified = len(issues) == 0
    return qualified, issues


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="gold_dataset_reviewed.jsonl")
    ap.add_argument("--output", default="gold_dataset_qualified.jsonl")
    ap.add_argument("--rejected", default="gold_dataset_rejected.jsonl")
    ap.add_argument("--report", default="results/qualify_report.txt")
    args = ap.parse_args()
    
    # Load input
    samples = []
    with open(args.input, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            samples.append(json.loads(line))
    
    # Qualify
    qualified_list = []
    rejected_list = []
    
    for sample in samples:
        qualified, issues = qualify_sample(sample)
        
        if qualified:
            qualified_list.append(sample)
        else:
            rejected_list.append({
                'sample': sample,
                'issues': issues,
            })
    
    # Write qualified
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, 'w', encoding='utf-8') as f:
        for s in qualified_list:
            f.write(json.dumps(s, ensure_ascii=False) + '\n')
    
    # Write rejected with report
    with open(args.rejected, 'w', encoding='utf-8') as f:
        for item in rejected_list:
            f.write(json.dumps(item['sample'], ensure_ascii=False) + '\n')
    
    # Write report
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    with open(args.report, 'w', encoding='utf-8') as f:
        f.write("📋 QUALIFY REPORT\n")
        f.write(f"{'='*70}\n\n")
        f.write(f"Input:     {len(samples)} samples\n")
        f.write(f"Qualified: {len(qualified_list)} ({len(qualified_list)*100//len(samples)}%)\n")
        f.write(f"Rejected:  {len(rejected_list)} ({len(rejected_list)*100//len(samples)}%)\n\n")
        
        # Breakdown by reject reason
        reason_counts = Counter()
        for item in rejected_list:
            for issue in item['issues']:
                reason_counts[issue] += 1
        
        f.write("Top reject reasons:\n")
        for reason, count in reason_counts.most_common(10):
            f.write(f"  • {reason}: {count} ({count*100//len(rejected_list)}%)\n")
        
        f.write(f"\n\nRejected samples (top 20):\n")
        f.write(f"{'-'*70}\n")
        for i, item in enumerate(rejected_list[:20], 1):
            s = item['sample']
            f.write(f"\n{i}. ID: {s.get('id')}\n")
            f.write(f"   Type: {(s.get('meta',{}) or {}).get('question_type', 'unknown')}\n")
            f.write(f"   Q: {s.get('question', '')[:80]}...\n")
            f.write(f"   Issues: {', '.join(item['issues'])}\n")
    
    print(f"✅ Qualified: {len(qualified_list)}")
    print(f"❌ Rejected:  {len(rejected_list)}")
    print(f"\n📄 Output: {args.output}")
    print(f"📄 Rejected: {args.rejected}")
    print(f"📄 Report: {args.report}")


if __name__ == "__main__":
    main()
