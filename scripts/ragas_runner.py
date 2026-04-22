#!/usr/bin/env python3
"""Simple wrapper to set API key and run RAGAS evaluation."""
import os
os.environ['OPENAI_API_KEY'] = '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'

print("🔑 API key configured")
print("💰 Using GPT-3.5-turbo (~$2-5 USD for 312 samples)")
print("⏳ Running RAGAS (this takes 5-10 minutes)...\n")

import subprocess
import sys

result = subprocess.run([
    sys.executable, '-m', 'ragas.cli',
    'evaluate',
    'results/experiments/all_experiments_results.csv',
    '--output', 'results/experiments/ragas_results.json',
    '--model', 'gpt-3.5-turbo'
], check=False)

if result.returncode == 0:
    print("\n✅ RAGAS evaluation completed!")
else:
    print("\n❌ RAGAS evaluation had issues, trying fallback method...")
    
# Fallback: run custom evaluation
print("\n🔄 Running custom RAGAS evaluation...")

try:
    from pathlib import Path
    import pandas as pd
    from ragas import evaluate
    from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall
    from datasets import Dataset
    
    # Load results
    df = pd.read_csv('results/experiments/all_experiments_results.csv')
    
    # Prepare dataset
    dataset = Dataset.from_dict({
        "question": df['question'].tolist(),
        "answer": df['generated_answer'].tolist(),
        "contexts": [[c] if c else [] for c in df['retrieved_contexts'].fillna('').tolist()],
        "ground_truth": df['reference_answer'].tolist(),
    })
    
    print(f"📊 Evaluating {len(dataset)} samples...")
    
    # Run evaluation (new RAGAS API doesn't need llm_client param)
    results = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
    )
    
    # Save results
    results_df = results.to_pandas()
    results_df.to_csv('results/experiments/ragas_scores_detailed.csv', index=False)
    
    # Aggregate by experiment
    results_df['experiment'] = df['experiment']
    summary = results_df.groupby('experiment')[[c for c in results_df.columns if c not in ['experiment', 'question', 'answer']]].agg(['mean', 'std'])
    summary.to_csv('results/experiments/ragas_scores_summary.csv')
    
    print("✅ RAGAS evaluation completed!")
    print(f"💾 Results saved to results/experiments/ragas_scores_*.csv")
    print("\n📈 Summary:")
    print(summary.round(4))
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
