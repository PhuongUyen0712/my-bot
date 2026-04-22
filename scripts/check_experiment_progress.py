#!/usr/bin/env python3
"""
Quick progress checker for running experiments.
Usage: python scripts/check_experiment_progress.py
"""

import csv
import os
from collections import Counter
from datetime import datetime

RESULTS_FILE = "results/experiments/all_experiments_results.csv"
TOTAL_SAMPLES = 104
NUM_EXPERIMENTS = 3
EXPECTED_TOTAL = TOTAL_SAMPLES * NUM_EXPERIMENTS  # 312


def check_progress():
    """Check current experiment progress."""
    
    if not os.path.exists(RESULTS_FILE):
        print(f"❌ Results file not found: {RESULTS_FILE}")
        return
    
    # Count lines
    with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    total_lines = len(lines)
    completed = total_lines - 1  # Exclude header
    
    if total_lines <= 1:
        print("⏳ No results yet. Experiments just started...")
        return
    
    # Parse and count by experiment (normalize values)
    with open(RESULTS_FILE, 'r', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        rows = []
        experiment_counts = Counter()
        for row in reader:
            exp_raw = row.get('experiment')
            if not exp_raw:
                continue
            exp = exp_raw.strip()
            if not exp:
                continue
            rows.append(row)
            experiment_counts[exp] += 1

    # Calculate progress (use parsed rows to avoid header/blank-line mismatches)
    completed = sum(experiment_counts.values())
    progress_pct = (completed / EXPECTED_TOTAL) * 100 if EXPECTED_TOTAL else 0
    remaining = EXPECTED_TOTAL - completed
    
    print("=" * 70)
    print(f"🔬 EXPERIMENT PROGRESS REPORT")
    print("=" * 70)
    print(f"\n📊 Overall Progress: {completed}/{EXPECTED_TOTAL} ({progress_pct:.1f}%)")
    print(f"   Remaining: {remaining} inferences")
    
    if completed > 0:
        # Estimate time
        # Assume ~15-20s per inference on average
        avg_time_per_inference = 18  # seconds
        estimated_remaining_time = remaining * avg_time_per_inference / 60
        print(f"   Estimated time remaining: ~{estimated_remaining_time:.0f} minutes\n")
    
    # Breakdown by experiment
    print("📋 Breakdown by Experiment:")
    print("-" * 70)
    
    experiments = [
        "baseline_llm_only",
        "baseline_rag_text_only", 
        "proposed_full"
    ]
    
    for exp in experiments:
        count = experiment_counts.get(exp, 0)
        exp_progress = (count / TOTAL_SAMPLES) * 100 if count > 0 else 0
        status = "✅ DONE" if count == TOTAL_SAMPLES else "⏳ Running" if count > 0 else "⏸️ Pending"
        
        print(f"   {exp:25s} : {count:3d}/{TOTAL_SAMPLES} ({exp_progress:5.1f}%)  {status}")
    
    print("=" * 70)
    
    # Show recent samples
    if len(rows) > 0:
        print(f"\n📝 Last 3 completed samples:")
        for row in rows[-3:]:
            qid = row.get('id', 'N/A')
            exp = row.get('experiment', 'N/A')[:20]
            answer_preview = row.get('generated_answer', '')[:60].replace('\n', ' ') + "..."
            print(f"   • [{qid}] {exp}: {answer_preview}")
    
    print()
    
    if completed >= EXPECTED_TOTAL:
        print("🎉 ALL EXPERIMENTS COMPLETE!")
        print("   Next step: Run RAGAS evaluation")
        print("   Command: python scripts/run_ragas_evaluation.py --results results/experiments/all_experiments_results.csv --out_dir results/experiments")
    else:
        print("⏳ Experiments in progress...")
        print("   Check again in a few minutes: python scripts/check_experiment_progress.py")


if __name__ == "__main__":
    try:
        check_progress()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
