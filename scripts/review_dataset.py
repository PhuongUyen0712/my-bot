"""
Interactive review tool for manually reviewing gold dataset samples.
Shows each sample with quality score and lets user decide: keep/skip/edit.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

# Import filter logic
sys.path.insert(0, str(Path(__file__).parent))
from filter_dataset import _calculate_quality_score


def _clear_screen():
    """Clear terminal screen."""
    import os
    os.system('cls' if os.name == 'nt' else 'clear')


def _display_sample(sample: Dict, index: int, total: int, score: float, issues: List[str]) -> None:
    """Display sample with formatting."""
    print("=" * 80)
    print(f"📝 Sample {index + 1}/{total} | ID: {sample.get('id', 'N/A')}")
    print(f"Quality Score: {score:.1f}/100")
    if issues:
        print(f"⚠️  Issues: {', '.join(issues)}")
    print("=" * 80)
    
    print(f"\n❓ QUESTION:")
    print(f"   {sample.get('question', 'N/A')}")
    
    print(f"\n💬 REFERENCE ANSWER:")
    answer = sample.get('reference_answer', 'N/A')
    # Wrap long answers
    for line in answer.split('\n'):
        if line.strip():
            print(f"   {line}")
    
    meta = sample.get('meta', {})
    print(f"\n📎 META:")
    print(f"   PDF: {meta.get('source_pdf', 'N/A')}")
    print(f"   Page: {meta.get('page', 'N/A')}")
    print(f"   Difficulty: {meta.get('difficulty', 'N/A')}")
    if meta.get('question_type') is not None:
        print(f"   Question type: {meta.get('question_type')}")
    if meta.get('qualify_ok') is not None:
        print(f"   Qualify OK: {meta.get('qualify_ok')}")
    if meta.get('qualify_issues'):
        try:
            qi = meta.get('qualify_issues')
            if isinstance(qi, list) and qi:
                print(f"   Qualify issues: {', '.join(str(x) for x in qi)}")
        except Exception:
            pass
    print(f"   Screenshot: {sample.get('screenshot_path', 'N/A')}")
    
    print("\n" + "-" * 80)


def review_dataset_interactive(input_path: str, output_path: str) -> None:
    """
    Interactive review tool.
    
    Commands:
        k = keep
        s = skip
        q = quit (save progress)
        b = back (review previous)
    """
    samples = []
    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            samples.append(json.loads(line))
    
    print(f"🔍 Starting interactive review of {len(samples)} samples")
    print("Commands: [k]eep | [s]kip | [b]ack | [q]uit & save\n")
    input("Press Enter to start...")
    
    kept = []
    current = 0
    
    while current < len(samples):
        sample = samples[current]
        score, issues = _calculate_quality_score(sample)
        
        _clear_screen()
        _display_sample(sample, current, len(samples), score, issues)
        
        # Get user decision
        while True:
            choice = input("\n👉 Decision [k/s/b/q]: ").strip().lower()
            
            if choice == 'k':
                kept.append(sample)
                print("✅ Kept")
                current += 1
                break
            elif choice == 's':
                print("❌ Skipped")
                current += 1
                break
            elif choice == 'b':
                if current > 0:
                    current -= 1
                    if kept and kept[-1].get('id') == samples[current].get('id'):
                        kept.pop()
                    print("⬅️ Going back...")
                else:
                    print("⚠️ Already at first sample")
                break
            elif choice == 'q':
                save_and_exit(kept, output_path, current, len(samples))
                return
            else:
                print("Invalid choice. Use k/s/b/q")
    
    # Finished reviewing all
    save_and_exit(kept, output_path, len(samples), len(samples))


def save_and_exit(kept: List[Dict], output_path: str, reviewed: int, total: int) -> None:
    """Save kept samples and show summary."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        for sample in kept:
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")
    
    print(f"\n{'='*80}")
    print(f"✅ REVIEW COMPLETE")
    print(f"{'='*80}")
    print(f"Reviewed: {reviewed}/{total} samples")
    print(f"Kept: {len(kept)} samples")
    print(f"Rejected: {reviewed - len(kept)} samples")
    print(f"\n📄 Saved to: {output_path}")


def main():
    ap = argparse.ArgumentParser(description="Interactive review tool for gold dataset")
    ap.add_argument("--input", default="gold_dataset_auto.jsonl")
    ap.add_argument("--output", default="gold_dataset_reviewed.jsonl")
    args = ap.parse_args()
    
    review_dataset_interactive(args.input, args.output)


if __name__ == "__main__":
    main()
