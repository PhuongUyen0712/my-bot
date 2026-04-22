#!/usr/bin/env python3
"""
RAGAS Evaluation with 4 Required Metrics
- Answer Correctness
- Faithfulness  
- Answer Relevancy
- Context Precision

Uses GPT-3.5-turbo for cost optimization ($3-5 budget)
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
import logging
import asyncio
from typing import List, Dict

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def estimate_cost(num_samples: int) -> Dict[str, float]:
    """Estimate OpenAI API cost for RAGAS evaluation"""
    
    # GPT-3.5-turbo pricing (March 2026)
    gpt35_input_cost_per_1k = 0.0005  # $0.0005 per 1K input tokens
    gpt35_output_cost_per_1k = 0.0015  # $0.0015 per 1K output tokens
    
    # Estimate tokens per sample for 4 metrics
    # Each metric needs: question + contexts + answer + generation
    avg_input_tokens_per_sample = 600  # Conservative estimate
    avg_output_tokens_per_sample = 150  # Conservative estimate
    
    # 4 metrics × num_samples
    total_input = num_samples * avg_input_tokens_per_sample * 4
    total_output = num_samples * avg_output_tokens_per_sample * 4
    
    input_cost = (total_input / 1000) * gpt35_input_cost_per_1k
    output_cost = (total_output / 1000) * gpt35_output_cost_per_1k
    
    total = input_cost + output_cost
    buffer = total * 0.25  # 25% buffer
    
    return {
        'input_tokens': total_input,
        'output_tokens': total_output,
        'input_cost': input_cost,
        'output_cost': output_cost,
        'total_cost': total,
        'buffer': buffer,
        'total_with_buffer': total + buffer
    }

def run_ragas_evaluation():
    """Run RAGAS evaluation with 4 required metrics"""
    
    # Check API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        logger.error("❌ OPENAI_API_KEY not set!")
        logger.info("💡 Set it with: $env:OPENAI_API_KEY = 'your-key'")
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
    logger.info(f"Samples: {num_samples}")
    logger.info(f"Metrics: 4 (Answer Correctness, Faithfulness, Answer Relevancy, Context Precision)")
    logger.info(f"Model: GPT-3.5-turbo (cheapest)")
    logger.info(f"")
    logger.info(f"  • Estimated input tokens: {cost_est['input_tokens']:,}")
    logger.info(f"  • Estimated output tokens: {cost_est['output_tokens']:,}")
    logger.info(f"  • Input cost: ${cost_est['input_cost']:.4f}")
    logger.info(f"  • Output cost: ${cost_est['output_cost']:.4f}")
    logger.info(f"  • Subtotal: ${cost_est['total_cost']:.4f}")
    logger.info(f"  • Buffer (25%): ${cost_est['buffer']:.4f}")
    logger.info(f"  • TOTAL ESTIMATE: ${cost_est['total_with_buffer']:.2f}")
    logger.info("="*80 + "\n")
    
    if cost_est['total_with_buffer'] > 6.0:
        logger.warning(f"⚠️  Cost exceeds $6! Proceed anyway? (Ctrl+C to cancel)")
        import time
        time.sleep(3)
    
    # Import RAGAS
    logger.info("📦 Importing RAGAS components...")
    try:
        from ragas import evaluate
        from ragas.metrics import (
            answer_correctness,
            faithfulness,
            answer_relevancy,
            context_precision
        )
        from datasets import Dataset
        logger.info("✅ RAGAS imported successfully")
    except ImportError as e:
        logger.error(f"❌ RAGAS import failed: {e}")
        logger.info("💡 Try: pip install ragas datasets")
        return False
    
    # Prepare dataset
    logger.info("\n🔄 Preparing dataset for RAGAS...")
    
    def parse_contexts(ctx):
        """Parse contexts to list format"""
        if pd.isna(ctx) or ctx == '' or ctx == '[]':
            return []
        
        if isinstance(ctx, list):
            return [str(c) for c in ctx if c]
        
        if isinstance(ctx, str):
            try:
                if ctx.startswith('['):
                    import ast
                    parsed = ast.literal_eval(ctx)
                    return [str(c) for c in parsed if c]
            except:
                pass
            
            # Try splitting
            if '\n' in ctx:
                return [c.strip() for c in ctx.split('\n') if c.strip()]
        
        return [str(ctx)] if ctx else []
    
    # Build dataset
    eval_data = []
    for idx, row in df.iterrows():
        contexts = parse_contexts(row.get('retrieved_contexts', []))
        
        # RAGAS requires specific field names
        eval_data.append({
            'question': str(row.get('question', '')),
            'answer': str(row.get('generated_answer', '')),
            'contexts': contexts,
            'ground_truth': str(row.get('reference_answer', ''))
        })
    
    dataset = Dataset.from_list(eval_data)
    logger.info(f"✅ Dataset prepared: {len(dataset)} samples")
    
    # Configure LLM for RAGAS
    logger.info("\n⚙️  Configuring LLM (GPT-3.5-turbo)...")
    
    try:
        from langchain_openai import ChatOpenAI
        
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0,
            max_tokens=256,  # Keep small for cost
            api_key=api_key
        )
        
        logger.info("✅ LLM configured successfully")
        
        # Set LLM for metrics
        answer_correctness.llm = llm
        faithfulness.llm = llm
        answer_relevancy.llm = llm
        context_precision.llm = llm
        
    except Exception as e:
        logger.error(f"❌ LLM configuration failed: {e}")
        return False
    
    # Configure embeddings (use local for free)
    logger.info("⚙️  Configuring embeddings (local - FREE)...")
    try:
        from langchain_community.embeddings import HuggingFaceEmbeddings
        
        embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        
        # Set embeddings for metrics that need it
        answer_relevancy.embeddings = embeddings
        
        logger.info("✅ Embeddings configured (local)")
    except Exception as e:
        logger.warning(f"⚠️  Embeddings config warning: {e}")
    
    # Define metrics
    metrics = [
        answer_correctness,
        faithfulness,
        answer_relevancy,
        context_precision
    ]
    
    logger.info(f"\n📊 Running evaluation with 4 metrics:")
    for m in metrics:
        logger.info(f"  • {m.name}")
    
    logger.info(f"\n⏳ Starting evaluation...")
    logger.info(f"   Processing {num_samples} samples × 4 metrics = {num_samples * 4} total evaluations")
    logger.info(f"   Estimated time: 20-40 minutes")
    logger.info(f"   Estimated cost: ${cost_est['total_with_buffer']:.2f}")
    logger.info("")
    
    # Run evaluation
    try:
        result = evaluate(
            dataset=dataset,
            metrics=metrics,
            raise_exceptions=False  # Don't stop on errors
        )
        
        logger.info("✅ Evaluation complete!")
        
        # Convert to DataFrame
        results_df = result.to_pandas()
        
        # Add experiment info
        results_df.insert(0, 'experiment', df['experiment'].values)
        results_df.insert(1, 'id', df['id'].values)
        
        # Save detailed results
        detailed_csv = output_dir / "ragas_scores_detailed.csv"
        results_df.to_csv(detailed_csv, index=False)
        logger.info(f"💾 Saved detailed results: {detailed_csv}")
        
        # Generate summary by experiment
        logger.info("\n📊 Generating summary...")
        
        summary_rows = []
        for exp in df['experiment'].unique():
            mask = df['experiment'] == exp
            exp_results = results_df[mask]
            
            row = {
                'experiment': exp,
                'count': mask.sum()
            }
            
            # Calculate stats for each metric
            for metric in ['answer_correctness', 'faithfulness', 'answer_relevancy', 'context_precision']:
                if metric in exp_results.columns:
                    vals = pd.to_numeric(exp_results[metric], errors='coerce').dropna()
                    if len(vals) > 0:
                        row[f'{metric}_mean'] = vals.mean()
                        row[f'{metric}_std'] = vals.std()
                        row[f'{metric}_min'] = vals.min()
                        row[f'{metric}_max'] = vals.max()
            
            summary_rows.append(row)
        
        summary_df = pd.DataFrame(summary_rows)
        summary_csv = output_dir / "ragas_scores_summary.csv"
        summary_df.to_csv(summary_csv, index=False)
        logger.info(f"💾 Saved summary: {summary_csv}")
        
        # Print summary
        print("\n" + "="*80)
        print("📊 RAGAS EVALUATION SUMMARY (4 METRICS)")
        print("="*80)
        print(summary_df.to_string(index=False, float_format='%.4f'))
        print("="*80 + "\n")
        
        logger.info("✅ All results saved successfully!")
        logger.info(f"   Detailed: {detailed_csv}")
        logger.info(f"   Summary: {summary_csv}")
        
        return True
    
    except Exception as e:
        logger.error(f"❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    logger.info("🚀 Starting RAGAS Evaluation (4 Metrics)...")
    logger.info("="*80)
    
    success = run_ragas_evaluation()
    
    if success:
        logger.info("\n✅ RAGAS evaluation completed successfully!")
    else:
        logger.error("\n❌ RAGAS evaluation failed!")
    
    sys.exit(0 if success else 1)
