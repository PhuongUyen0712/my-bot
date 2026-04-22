#!/usr/bin/env python3
"""
RAGAS Evaluation with cost optimization (use GPT-3.5-turbo or gpt-4o-mini).
Usage: python scripts/run_ragas_evaluation_cost_optimized.py --results <csv> --out_dir <dir> [--model gpt-3.5-turbo]
"""

import argparse
import csv
import json
import os
from pathlib import Path

import pandas as pd
from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
    answer_similarity,
)
from datasets import Dataset

# Cost-optimized model configuration
COST_OPTIMIZED_MODELS = {
    "gpt-3.5-turbo": {"name": "gpt-3.5-turbo", "cost_per_1k": 0.0005},  # Input tokens
    "gpt-4o-mini": {"name": "gpt-4o-mini", "cost_per_1k": 0.00015},     # Cheapest OpenAI option
}


def prepare_ragas_dataset(results_csv):
    """Prepare dataset for RAGAS evaluation from results CSV."""
    print(f"📂 Loading experiment results from: {results_csv}")
    
    df = pd.read_csv(results_csv)
    print(f"   Loaded {len(df)} results from {df['experiment'].nunique()} experiments")
    
    # Prepare RAGAS dataset
    ragas_samples = []
    for idx, row in df.iterrows():
        # Parse retrieved_contexts (may be list or JSON string)
        contexts = []
        if pd.notna(row['retrieved_contexts']) and str(row['retrieved_contexts']).strip():
            try:
                if isinstance(row['retrieved_contexts'], str):
                    contexts = json.loads(row['retrieved_contexts']) if row['retrieved_contexts'].startswith('[') else [row['retrieved_contexts']]
                else:
                    contexts = list(row['retrieved_contexts']) if hasattr(row['retrieved_contexts'], '__iter__') else [str(row['retrieved_contexts'])]
            except:
                contexts = []
        
        ragas_samples.append({
            "question": row['question'],
            "answer": row['generated_answer'],
            "contexts": contexts,
            "ground_truth": row['reference_answer'],
        })
    
    print(f"🔧 Preparing dataset for RAGAS...")
    print(f"   Prepared {len(ragas_samples)} samples")
    return Dataset.from_dict({
        "question": [s["question"] for s in ragas_samples],
        "answer": [s["answer"] for s in ragas_samples],
        "contexts": [s["contexts"] for s in ragas_samples],
        "ground_truth": [s["ground_truth"] for s in ragas_samples],
    })


def run_ragas_evaluation(dataset, model_name="gpt-3.5-turbo"):
    """Run RAGAS evaluation with cost-optimized model."""
    print(f"\n🚀 Running RAGAS evaluation with model: {model_name}")
    print(f"   This may take a while (~2-5 min for 312 samples)...")
    
    # Set LLM configuration for cost optimization
    os.environ["OPENAI_MODEL_NAME"] = model_name
    
    try:
        # Use cost-optimized metrics (focus on key ones)
        metrics = [
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
            answer_similarity,
        ]
        
        # Run evaluation
        results = evaluate(
            dataset,
            metrics=metrics,
            llm_client=None,  # Use env vars (OPENAI_API_KEY, OPENAI_MODEL_NAME)
        )
        
        # Convert to DataFrame for easier analysis
        results_df = results.to_pandas()
        return results_df
    
    except Exception as e:
        print(f"❌ Error during RAGAS evaluation: {e}")
        raise


def aggregate_scores(results_df, original_csv):
    """Aggregate RAGAS scores by experiment."""
    print("\n📊 Aggregating scores by experiment...")
    
    # Load original results to get experiment info
    original_df = pd.read_csv(original_csv)
    results_df['experiment'] = original_df['experiment']
    results_df['experiment_description'] = original_df['experiment_description']
    
    # Group by experiment
    agg_results = results_df.groupby('experiment')[
        ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall', 'answer_similarity']
    ].agg(['mean', 'std', 'min', 'max'])
    
    return results_df, agg_results


def estimate_cost(num_samples, model_name):
    """Estimate cost of evaluation."""
    model_info = COST_OPTIMIZED_MODELS.get(model_name, {})
    cost_per_1k = model_info.get("cost_per_1k", 0.0005)
    
    # Rough estimate: ~500 input tokens per sample × 5 metrics
    est_tokens = num_samples * 500 * 5
    est_cost = (est_tokens / 1000) * cost_per_1k
    
    return est_cost, est_tokens


def main():
    parser = argparse.ArgumentParser(description="RAGAS evaluation with cost optimization")
    parser.add_argument("--results", required=True, help="Path to results CSV")
    parser.add_argument("--out_dir", default="results/experiments", help="Output directory")
    parser.add_argument("--model", default="gpt-3.5-turbo", choices=list(COST_OPTIMIZED_MODELS.keys()), help="LLM model to use")
    
    args = parser.parse_args()
    
    # Verify API key
    if not os.environ.get("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY not set. Please set it before running.")
        return
    
    # Check results file
    if not Path(args.results).exists():
        print(f"❌ Results file not found: {args.results}")
        return
    
    # Create output dir
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    
    # Estimate cost
    num_samples = sum(1 for _ in open(args.results)) - 1  # Exclude header
    est_cost, est_tokens = estimate_cost(num_samples, args.model)
    print(f"💰 Estimated cost: ${est_cost:.2f} USD ({est_tokens:,} tokens @ {args.model})")
    print(f"   (Rough estimate; actual may vary)")
    
    # Prepare dataset
    try:
        dataset = prepare_ragas_dataset(args.results)
    except Exception as e:
        print(f"❌ Error preparing dataset: {e}")
        return
    
    # Run evaluation
    try:
        results_df = run_ragas_evaluation(dataset, model_name=args.model)
    except Exception as e:
        print(f"❌ Error running RAGAS: {e}")
        return
    
    # Aggregate and save
    try:
        results_df, agg_results = aggregate_scores(results_df, args.results)
        
        # Save detailed results
        detailed_path = Path(args.out_dir) / "ragas_scores_detailed.csv"
        results_df.to_csv(detailed_path, index=False)
        print(f"✅ Detailed results saved: {detailed_path}")
        
        # Save aggregated results
        agg_path = Path(args.out_dir) / "ragas_scores_summary.csv"
        agg_results.to_csv(agg_path)
        print(f"✅ Summary results saved: {agg_path}")
        
        # Print summary
        print("\n📈 Summary by Experiment:")
        print("=" * 80)
        for exp_name, scores in agg_results.iterrows():
            print(f"\n{exp_name}:")
            for metric in ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall', 'answer_similarity']:
                if (metric, 'mean') in scores.index:
                    mean_val = scores[(metric, 'mean')]
                    std_val = scores[(metric, 'std')]
                    print(f"  {metric:.<25} {mean_val:.4f} ± {std_val:.4f}")
        
        print("\n✅ RAGAS evaluation completed successfully!")
        print(f"💰 Actual cost: Check OpenAI billing dashboard (estimated ~${est_cost:.2f})")
        
    except Exception as e:
        print(f"❌ Error saving results: {e}")
        return


if __name__ == "__main__":
    main()
