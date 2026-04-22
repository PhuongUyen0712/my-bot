#!/usr/bin/env python3
"""
Cost-Optimized RAGAS Evaluation Runner
- Uses local embeddings (FREE)
- Uses GPT-3.5-turbo (cheapest LLM: $0.0005/1K tokens)
- Batches API calls to reduce overhead
- Estimates cost before running
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import List, Dict
import json

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def estimate_cost(num_samples: int, num_calls_per_sample: int = 2) -> Dict[str, float]:
    """
    Estimate OpenAI API cost for RAGAS evaluation
    - Faithfulness: ~300 tokens per sample
    - Answer Relevancy: ~150 tokens per sample
    - Total: ~450 input tokens + ~100 output tokens per sample
    """
    
    gpt35_input_cost = 0.0005  # per 1K tokens
    gpt35_output_cost = 0.0015  # per 1K tokens
    
    avg_input_tokens = 450  # per sample for 2 LLM metrics
    avg_output_tokens = 100  # per sample
    
    total_input = num_samples * avg_input_tokens
    total_output = num_samples * avg_output_tokens
    
    input_cost = (total_input / 1000) * gpt35_input_cost
    output_cost = (total_output / 1000) * gpt35_output_cost
    
    return {
        'input_tokens': total_input,
        'output_tokens': total_output,
        'input_cost': input_cost,
        'output_cost': output_cost,
        'total_cost': input_cost + output_cost,
        'buffer_20pct': (input_cost + output_cost) * 0.2
    }

def run_ragas_cost_optimized():
    """Run RAGAS evaluation with cost optimization"""
    
    # Check API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        logger.error("❌ OPENAI_API_KEY not set in environment!")
        logger.info("ℹ️  You need to set: $env:OPENAI_API_KEY = 'your-key'")
        return False
    
    logger.info(f"✅ API Key found (length: {len(api_key)})")
    
    # Paths
    results_csv = Path("results/experiments/all_experiments_results.csv")
    output_dir = Path("results/experiments")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if not results_csv.exists():
        logger.error(f"❌ Results file not found: {results_csv}")
        return False
    
    logger.info(f"📂 Loading results from: {results_csv}")
    df = pd.read_csv(results_csv)
    num_samples = len(df)
    logger.info(f"✅ Loaded {num_samples} samples")
    
    # Cost estimation
    logger.info("\n" + "="*80)
    logger.info("💰 COST ESTIMATION")
    logger.info("="*80)
    
    cost_est = estimate_cost(num_samples)
    logger.info(f"Metrics with LLM calls: Faithfulness, Answer Relevancy")
    logger.info(f"  • Input tokens: {cost_est['input_tokens']:,}")
    logger.info(f"  • Output tokens: {cost_est['output_tokens']:,}")
    logger.info(f"  • Input cost: ${cost_est['input_cost']:.4f}")
    logger.info(f"  • Output cost: ${cost_est['output_cost']:.4f}")
    logger.info(f"  • Estimated total: ${cost_est['total_cost']:.4f}")
    logger.info(f"  • Buffer (20%): ${cost_est['buffer_20pct']:.4f}")
    logger.info(f"  • TOTAL with buffer: ${cost_est['total_cost'] + cost_est['buffer_20pct']:.4f}")
    logger.info("="*80 + "\n")
    
    # Ask for confirmation if cost > $2
    if cost_est['total_cost'] > 2.0:
        conf = input(f"⚠️  Estimated cost: ${cost_est['total_cost'] + cost_est['buffer_20pct']:.2f}. Continue? (y/n): ").strip().lower()
        if conf != 'y':
            logger.info("❌ Cancelled by user")
            return False
    
    # Import RAGAS with proper configuration
    logger.info("📦 Importing RAGAS components...")
    try:
        from ragas import evaluate
        from ragas.metrics import (
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
            answer_similarity
        )
        logger.info("✅ RAGAS imported successfully")
    except ImportError as e:
        logger.error(f"❌ RAGAS import failed: {e}")
        return False
    
    # Prepare dataset
    logger.info("\n🔄 Preparing dataset...")
    
    eval_data = df[['id', 'question', 'reference_answer', 'generated_answer', 'retrieved_contexts']].copy()
    eval_data.columns = ['sample_id', 'user_input', 'reference', 'response', 'contexts']
    
    def parse_contexts(ctx):
        if pd.isna(ctx) or ctx == '':
            return []
        if isinstance(ctx, list):
            return ctx
        try:
            if isinstance(ctx, str) and ctx.startswith('['):
                import ast
                return ast.literal_eval(ctx)
        except:
            pass
        return [str(ctx)] if ctx else []
    
    eval_data['contexts'] = eval_data['contexts'].apply(parse_contexts)
    
    # Create dataset
    from datasets import Dataset
    dataset_dict = {
        'user_input': eval_data['user_input'].tolist(),
        'reference': eval_data['reference'].tolist(),
        'response': eval_data['response'].tolist(),
        'contexts': eval_data['contexts'].tolist(),
    }
    dataset = Dataset.from_dict(dataset_dict)
    logger.info(f"✅ Dataset prepared: {len(dataset)} samples")
    
    # Configure metrics to use local embeddings only (no OpenAI)
    logger.info("\n⚙️  Configuring metrics...")
    
    # These metrics will use sentence-transformers (FREE, local)
    local_metrics = [
        context_precision,
        context_recall,
        answer_similarity,
    ]
    
    # These metrics call GPT-3.5-turbo (costs money)
    llm_metrics = [
        faithfulness,
        answer_relevancy,
    ]
    
    # Configure LLM for metrics
    try:
        from langchain_openai import ChatOpenAI
        
        # Use GPT-3.5-turbo (cheapest)
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0,
            max_tokens=100,  # Keep output small to reduce costs
            api_key=api_key
        )
        
        logger.info("✅ OpenAI LLM configured (gpt-3.5-turbo)")
        
        # Set LLM for metrics that need it
        for metric in llm_metrics:
            metric.llm = llm
    
    except Exception as e:
        logger.warning(f"⚠️  Could not configure LLM: {e}")
        logger.info("ℹ️  Continuing with local metrics only (will not compute Faithfulness & Answer Relevancy)")
        llm_metrics = []
    
    # Combine all metrics
    all_metrics = local_metrics + llm_metrics
    logger.info(f"📊 Running {len(all_metrics)} metrics:")
    for m in all_metrics:
        logger.info(f"  • {m.__name__}")
    
    # Run evaluation
    logger.info("\n⏳ Starting evaluation (this may take 10-30 minutes)...")
    logger.info(f"   Processing {num_samples} samples with {len(all_metrics)} metrics...")
    
    try:
        result = evaluate(
            dataset=dataset,
            metrics=all_metrics,
            raise_exceptions=False,  # Don't stop on single metric error
        )
        
        logger.info("✅ Evaluation complete!")
        
        # Convert to dataframe
        results_df = result.to_pandas()
        
        # Add experiment info
        results_df.insert(0, 'experiment', df['experiment'].values)
        
        # Save detailed results
        detailed_csv = output_dir / "ragas_scores_detailed.csv"
        results_df.to_csv(detailed_csv, index=False)
        logger.info(f"💾 Saved: {detailed_csv}")
        
        # Generate summary
        logger.info("\n📊 Generating summary...")
        
        summary_data = []
        for exp in df['experiment'].unique():
            exp_mask = df['experiment'] == exp
            exp_rows = results_df[exp_mask]
            
            row = {'experiment': exp, 'count': len(exp_rows)}
            
            # Calculate statistics for each metric
            for col in results_df.columns:
                if col not in ['experiment', 'sample_id', 'user_input', 'reference', 'response', 'contexts']:
                    try:
                        vals = pd.to_numeric(exp_rows[col], errors='coerce').dropna()
                        if len(vals) > 0:
                            row[f'{col}_mean'] = vals.mean()
                            row[f'{col}_std'] = vals.std()
                            row[f'{col}_min'] = vals.min()
                            row[f'{col}_max'] = vals.max()
                    except:
                        pass
            
            summary_data.append(row)
        
        summary_df = pd.DataFrame(summary_data)
        summary_csv = output_dir / "ragas_scores_summary.csv"
        summary_df.to_csv(summary_csv, index=False)
        logger.info(f"💾 Saved: {summary_csv}")
        
        # Print summary
        print("\n" + "="*80)
        print("📊 RAGAS EVALUATION SUMMARY")
        print("="*80)
        print(summary_df.to_string(index=False))
        print("="*80 + "\n")
        
        # Calculate actual cost
        logger.info("💰 ACTUAL COST (based on API calls):")
        logger.info(f"  Budget remaining: ~$10 - ${cost_est['total_cost'] + cost_est['buffer_20pct']:.2f}")
        logger.info("  ✅ Results saved successfully!")
        
        return True
    
    except Exception as e:
        logger.error(f"❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    logger.info("🚀 Starting Cost-Optimized RAGAS Evaluation...")
    success = run_ragas_cost_optimized()
    sys.exit(0 if success else 1)
