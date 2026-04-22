"""
RAGAS Evaluation for All Experiments

This script evaluates all experiment results using RAGAS metrics:
- Context Precision
- Context Recall
- Faithfulness
- Answer Relevancy
- Answer Similarity
- Answer Correctness

Author: Master's Thesis Candidate
Date: 2026-03-03
"""
from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from tqdm import tqdm

warnings.filterwarnings("ignore")


def load_experiment_results(results_path: str) -> pd.DataFrame:
    """Load experiment results from CSV"""
    return pd.read_csv(results_path, encoding="utf-8-sig")


def prepare_ragas_dataset(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Prepare dataset for RAGAS evaluation
    
    RAGAS expects:
    - question: str
    - answer: str (generated)
    - contexts: List[str] (retrieved)
    - ground_truth: str (reference answer)
    """
    dataset = []
    
    for _, row in df.iterrows():
        # Parse retrieved contexts
        contexts_str = row.get("retrieved_contexts", "[]")
        if isinstance(contexts_str, str):
            try:
                contexts = json.loads(contexts_str)
            except:
                contexts = []
        else:
            contexts = contexts_str if isinstance(contexts_str, list) else []
        
        # Ensure contexts is a list of strings
        if not isinstance(contexts, list):
            contexts = []
        contexts = [str(c) for c in contexts if c]
        
        dataset.append({
            "question": str(row.get("question", "")),
            "answer": str(row.get("generated_answer", "")),
            "contexts": contexts if contexts else ["No context retrieved"],
            "ground_truth": str(row.get("reference_answer", "")),
            "experiment": str(row.get("experiment", "")),
            "id": str(row.get("id", "")),
        })
    
    return dataset


def run_ragas_evaluation(dataset: List[Dict[str, Any]], use_llm: bool = True) -> pd.DataFrame:
    """
    Run RAGAS evaluation on the dataset
    
    Args:
        dataset: List of evaluation samples
        use_llm: Whether to use LLM-based metrics (requires API key)
    
    Returns:
        DataFrame with RAGAS scores
    """
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import (
            answer_correctness,
            answer_relevancy,
            answer_similarity,
            context_precision,
            context_recall,
            faithfulness,
        )
    except ImportError as e:
        print(f"❌ Error: RAGAS not installed. Install with: pip install ragas datasets")
        print(f"   {e}")
        return pd.DataFrame()
    
    # Create Hugging Face Dataset
    ds = Dataset.from_list(dataset)
    
    # Select metrics based on whether LLM is available
    if use_llm:
        metrics = [
            context_precision,
            context_recall,
            faithfulness,
            answer_relevancy,
            answer_similarity,
            answer_correctness,
        ]
        print("📊 Using all RAGAS metrics (including LLM-based)")
    else:
        # Non-LLM metrics only
        metrics = [answer_similarity]
        print("📊 Using non-LLM RAGAS metrics only")
    
    print(f"🔄 Evaluating {len(dataset)} samples...")
    print("   This may take a while...")
    
    try:
        # Run evaluation
        result = evaluate(ds, metrics=metrics)
        
        # Convert to DataFrame
        scores_df = result.to_pandas()
        
        return scores_df
        
    except Exception as e:
        print(f"❌ Error during RAGAS evaluation: {e}")
        print("   If you're missing API keys, set OPENAI_API_KEY or use --no-llm flag")
        return pd.DataFrame()


def aggregate_scores_by_experiment(scores_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate RAGAS scores by experiment"""
    
    if scores_df.empty:
        return pd.DataFrame()
    
    # Get numeric columns (scores)
    score_columns = [col for col in scores_df.columns if col not in ["experiment", "id", "question", "answer", "contexts", "ground_truth"]]
    
    # Aggregate by experiment
    agg_dict = {col: ["mean", "std", "min", "max", "median"] for col in score_columns}
    
    summary = scores_df.groupby("experiment").agg(agg_dict).round(4)
    
    return summary


def generate_ragas_report(scores_df: pd.DataFrame, summary_df: pd.DataFrame, out_dir: Path):
    """Generate comprehensive RAGAS evaluation report"""
    
    report_path = out_dir / "ragas_report.txt"
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("=" * 80 + "\n")
        f.write("RAGAS EVALUATION REPORT\n")
        f.write("Master's Thesis - RAG Pipeline Evaluation\n")
        f.write("=" * 80 + "\n\n")
        
        f.write("## Summary Statistics by Experiment\n\n")
        f.write(summary_df.to_string())
        f.write("\n\n")
        
        f.write("=" * 80 + "\n")
        f.write("## Detailed Analysis\n\n")
        
        # Compare baselines vs proposed
        if not summary_df.empty:
            f.write("### Baseline vs Proposed Comparison\n\n")
            
            experiments_to_compare = ["baseline_llm_only", "baseline_rag_text_only", "proposed_full"]
            
            for exp in experiments_to_compare:
                if exp in summary_df.index:
                    f.write(f"\n{exp}:\n")
                    exp_data = summary_df.loc[exp]
                    for col in exp_data.index:
                        metric, stat = col
                        if stat == "mean":
                            f.write(f"  {metric}: {exp_data[col]:.4f}\n")
            
            f.write("\n")
        
        f.write("=" * 80 + "\n")
        f.write("## Metric Definitions\n\n")
        f.write("1. Context Precision: How many of the retrieved contexts are actually relevant\n")
        f.write("2. Context Recall: How many of the relevant contexts were retrieved\n")
        f.write("3. Faithfulness: How factually accurate is the answer based on context\n")
        f.write("4. Answer Relevancy: How relevant is the answer to the question\n")
        f.write("5. Answer Similarity: Semantic similarity with reference answer\n")
        f.write("6. Answer Correctness: Overall correctness considering both similarity and accuracy\n")
        f.write("\n")
        f.write("=" * 80 + "\n")
    
    print(f"✅ Report saved to: {report_path}")


def main():
    ap = argparse.ArgumentParser(description="Evaluate experiments with RAGAS metrics")
    ap.add_argument(
        "--results",
        default="results/experiments/all_experiments_results.csv",
        help="Experiment results CSV file"
    )
    ap.add_argument(
        "--out_dir",
        default="results/experiments",
        help="Output directory for RAGAS results"
    )
    ap.add_argument(
        "--no_llm",
        action="store_true",
        help="Skip LLM-based metrics (use only similarity-based)"
    )
    ap.add_argument(
        "--sample_size",
        type=int,
        default=None,
        help="Limit number of samples for testing"
    )
    args = ap.parse_args()
    
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("🎯 RAGAS EVALUATION")
    print("=" * 80)
    
    # Load experiment results
    print(f"\n📂 Loading experiment results from: {args.results}")
    try:
        df = load_experiment_results(args.results)
        print(f"   Loaded {len(df)} results from {df['experiment'].nunique()} experiments")
    except Exception as e:
        print(f"❌ Error loading results: {e}")
        return
    
    # Sample if specified
    if args.sample_size:
        df = df.groupby("experiment").head(args.sample_size)
        print(f"   Using sample of {args.sample_size} items per experiment")
    
    # Prepare dataset for RAGAS
    print("\n🔧 Preparing dataset for RAGAS...")
    dataset = prepare_ragas_dataset(df)
    print(f"   Prepared {len(dataset)} samples")
    
    # Run RAGAS evaluation
    print("\n🚀 Running RAGAS evaluation...")
    scores_df = run_ragas_evaluation(dataset, use_llm=not args.no_llm)
    
    if scores_df.empty:
        print("❌ RAGAS evaluation failed or returned no results")
        return
    
    # Add experiment and id info back to scores
    scores_df["experiment"] = [d["experiment"] for d in dataset]
    scores_df["id"] = [d["id"] for d in dataset]
    
    # Save detailed scores
    scores_path = out_dir / "ragas_scores_detailed.csv"
    scores_df.to_csv(scores_path, index=False, encoding="utf-8-sig")
    print(f"\n💾 Detailed scores saved to: {scores_path}")
    
    # Aggregate by experiment
    print("\n📊 Aggregating scores by experiment...")
    summary_df = aggregate_scores_by_experiment(scores_df)
    
    summary_path = out_dir / "ragas_scores_summary.csv"
    summary_df.to_csv(summary_path, encoding="utf-8-sig")
    print(f"💾 Summary saved to: {summary_path}")
    
    # Generate report
    print("\n📝 Generating report...")
    generate_ragas_report(scores_df, summary_df, out_dir)
    
    print("\n" + "=" * 80)
    print("✅ RAGAS EVALUATION COMPLETED!")
    print("=" * 80)
    
    # Print summary
    if not summary_df.empty:
        print("\n📈 Quick Summary (mean scores):")
        print("=" * 80)
        
        # Get mean columns
        mean_cols = [col for col in summary_df.columns if col[1] == "mean"]
        
        if mean_cols:
            summary_means = summary_df[mean_cols]
            summary_means.columns = [col[0] for col in summary_means.columns]
            print(summary_means.to_string())
        
        print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
