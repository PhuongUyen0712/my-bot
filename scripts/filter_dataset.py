"""
Auto-filter low-quality samples from gold dataset.
Detects vague/generic answers that don't reference specific UI elements.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import List, Dict


def _has_vague_phrases(text: str) -> bool:
    """Detect generic/vague phrases that don't provide specific instructions."""
    vague_patterns = [
        r"truy cập vào giao diện",
        r"truy cập vào mục",
        r"điều hướng đến",
        r"tìm và xác định",
        r"tìm kiếm và xác định",
        r"quan sát.*trên màn hình",
        r"thực hiện các bước sau",
        r"làm theo hướng dẫn",
        r"tham khảo.*tài liệu",
        r"không có bất kỳ.*chi tiết",
        r"không đủ thông tin",
        r"tài liệu.*không cung cấp",
        r"chỉ.*đề cập",
        r"chỉ cung cấp",
        r"bạn cần thêm thông tin",
    ]
    
    text_lower = text.lower()
    for pattern in vague_patterns:
        if re.search(pattern, text_lower):
            return True
    return False


def _has_specific_ui_elements(text: str) -> bool:
    """Check if answer mentions specific UI elements (buttons, menus, fields)."""
    ui_indicators = [
        r"nút ['\"].*['\"]",
        r"menu ['\"].*['\"]",
        r"chọn ['\"].*['\"]",
        r"nhấn.*['\"].*['\"]",
        r"click.*['\"].*['\"]",
        r"ô nhập.*['\"].*['\"]",
        r"tab ['\"].*['\"]",
        r"mục ['\"].*['\"]",
        r"biểu tượng.*['\"].*['\"]",
    ]
    
    text_lower = text.lower()
    for pattern in ui_indicators:
        if re.search(pattern, text_lower):
            return True
    return False


def _is_too_short(answer: str, threshold: int = 100) -> bool:
    """Answer too short likely means insufficient detail."""
    return len(answer.strip()) < threshold


def _is_just_a_number(text: str) -> bool:
    """Detect samples that only describe a number (useless metadata-only questions)."""
    return bool(re.match(r"^\d+$", text.strip()))


def _calculate_quality_score(sample: Dict) -> tuple[float, List[str]]:
    """
    Score sample quality from 0-100.
    Returns (score, list of issues).
    """
    question = sample.get("question", "")
    answer = sample.get("reference_answer", "")
    
    score = 100.0
    issues = []
    
    # Check for vague phrases (-40 points)
    if _has_vague_phrases(answer):
        score -= 40
        issues.append("Vague/generic phrases")
    
    # Check for specific UI elements (+20 if present, else -30)
    if _has_specific_ui_elements(answer):
        score += 0  # baseline expectation
    else:
        score -= 30
        issues.append("No specific UI elements")
    
    # Check answer length
    if _is_too_short(answer, threshold=100):
        score -= 20
        issues.append("Answer too short (<100 chars)")
    
    # Check if question is just about a number
    if _is_just_a_number(question) or "con số" in question.lower():
        score -= 50
        issues.append("Question about number/metadata only")
    
    # Check if answer admits missing info
    if any(phrase in answer.lower() for phrase in ["không đủ", "thiếu thông tin", "cần thêm"]):
        score -= 30
        issues.append("Answer admits insufficient info")
    
    return max(0.0, min(100.0, score)), issues


def filter_dataset(input_path: str, output_path: str, min_score: float = 50.0) -> None:
    """
    Filter dataset by quality score.
    
    Args:
        input_path: Input JSONL file
        output_path: Output JSONL file (filtered)
        min_score: Minimum quality score to keep (0-100)
    """
    samples = []
    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            samples.append(json.loads(line))
    
    print(f"📊 Total samples: {len(samples)}")
    
    kept = []
    rejected = []
    
    for sample in samples:
        score, issues = _calculate_quality_score(sample)
        
        sample_data = {
            "sample": sample,
            "score": score,
            "issues": issues,
        }
        
        if score >= min_score:
            kept.append(sample_data)
        else:
            rejected.append(sample_data)
    
    # Write kept samples
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for item in kept:
            f.write(json.dumps(item["sample"], ensure_ascii=False) + "\n")
    
    # Write rejection report
    report_path = str(Path(output_path).with_suffix(".rejected.jsonl"))
    with open(report_path, "w", encoding="utf-8") as f:
        for item in rejected:
            report = {
                "id": item["sample"].get("id"),
                "question": item["sample"].get("question")[:100] + "...",
                "score": item["score"],
                "issues": item["issues"],
            }
            f.write(json.dumps(report, ensure_ascii=False) + "\n")
    
    print(f"\n✅ Kept: {len(kept)} samples (score >= {min_score})")
    print(f"❌ Rejected: {len(rejected)} samples")
    print(f"\n📄 Output: {output_path}")
    print(f"📄 Rejection report: {report_path}")
    
    # Show score distribution
    print(f"\n📊 Score distribution:")
    ranges = [(0, 30), (30, 50), (50, 70), (70, 100)]
    for low, high in ranges:
        count = sum(1 for item in kept + rejected if low <= item["score"] < high)
        print(f"  {low}-{high}: {count} samples")


def main():
    ap = argparse.ArgumentParser(description="Filter low-quality samples from gold dataset")
    ap.add_argument("--input", default="gold_dataset_auto.jsonl")
    ap.add_argument("--output", default="gold_dataset_filtered.jsonl")
    ap.add_argument("--min_score", type=float, default=50.0, help="Minimum quality score (0-100)")
    args = ap.parse_args()
    
    filter_dataset(args.input, args.output, args.min_score)


if __name__ == "__main__":
    main()
