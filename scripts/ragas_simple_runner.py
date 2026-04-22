#!/usr/bin/env python3
"""
Simple RAGAS Evaluation Runner - No async issues, straightforward execution
"""

import os
import sys
import pandas as pd
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_ragas_evaluation():
    """Run RAGAS evaluation on experiment results"""
    
    # Check API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        logger.error("❌ OPENAI_API_KEY not set in environment!")
        return False
    
    logger.info(f"✅ API Key found (length: {len(api_key)})")
    
    # Paths
    results_csv = "results/experiments/all_experiments_results.csv"
    output_dir = Path("results/experiments")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Check results exist
    if not Path(results_csv).exists():
        logger.error(f"❌ Results file not found: {results_csv}")
        return False
    
    logger.info(f"📂 Loading results from: {results_csv}")
    
    try:
        # Load results
        df = pd.read_csv(results_csv)
        logger.info(f"✅ Loaded {len(df)} samples")
        
        # Import RAGAS components
        logger.info("📦 Importing RAGAS components...")
        try:
            # Try new import path (RAGAS 1.0+)
            from ragas import evaluate
            from ragas.metrics import (
                faithfulness,
                answer_relevancy,
                context_precision,
                context_recall,
                answer_similarity
            )
        except ImportError:
            # Fallback for older versions
            from ragas.metrics import (
                faithfulness,
                answer_relevancy,
                context_precision,
                context_recall,
                answer_similarity
            )
            from ragas import evaluate
        
        logger.info("✅ RAGAS components imported successfully")
        
        # Prepare dataset for RAGAS
        logger.info("🔄 Preparing dataset for RAGAS evaluation...")
        
        # Select relevant columns and rename for RAGAS
        eval_data = df[['id', 'question', 'reference_answer', 'generated_answer', 'retrieved_contexts']].copy()
        eval_data.columns = ['sample_id', 'user_input', 'reference', 'response', 'contexts']
        
        # Handle contexts - ensure it's list format
        def parse_contexts(ctx):
            if pd.isna(ctx) or ctx == '':
                return []
            if isinstance(ctx, list):
                return ctx
            # Try to parse as list-like string
            try:
                # Handle string representation of list
                if isinstance(ctx, str) and ctx.startswith('['):
                    import ast
                    return ast.literal_eval(ctx)
            except:
                pass
            return [str(ctx)] if ctx else []
        
        eval_data['contexts'] = eval_data['contexts'].apply(parse_contexts)
        
        # Create simple dataset dict format for RAGAS
        dataset_dict = {
            'user_input': eval_data['user_input'].tolist(),
            'reference': eval_data['reference'].tolist(),
            'response': eval_data['response'].tolist(),
            'contexts': eval_data['contexts'].tolist(),
        }
        
        logger.info(f"📊 Dataset prepared: {len(dataset_dict['user_input'])} samples")
        
        # Define metrics
        metrics = [
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
            answer_similarity,
        ]
        
        logger.info(f"🎯 Running evaluation with {len(metrics)} metrics...")
        logger.info("⏳ This may take a few minutes ($3-5 USD for 312 samples)...")
        
        # Run evaluation
        try:
            from datasets import Dataset
            dataset = Dataset.from_dict(dataset_dict)
            result = evaluate(dataset, metrics=metrics)
            
            # Convert results to dataframe
            results_df = result.to_pandas()
            
            logger.info(f"✅ Evaluation complete! Got {len(results_df)} results")
            
            # Add sample IDs and experiment info to results
            results_df.insert(0, 'sample_id', eval_data['sample_id'].values)
            results_df.insert(0, 'experiment', df['experiment'].values)
            
            # Save detailed results
            detailed_csv = output_dir / "ragas_scores_detailed.csv"
            results_df.to_csv(detailed_csv, index=False)
            logger.info(f"💾 Detailed results saved: {detailed_csv}")
            
            # Generate summary by experiment
            summary = results_df.groupby('experiment')[
                ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall', 'answer_similarity']
            ].agg(['mean', 'std', 'min', 'max']).round(4)
            
            summary_csv = output_dir / "ragas_scores_summary.csv"
            summary.to_csv(summary_csv)
            logger.info(f"📈 Summary results saved: {summary_csv}")
            
            # Print summary
            print("\n" + "="*80)
            print("📊 RAGAS EVALUATION SUMMARY")
            print("="*80)
            print(summary)
            print("="*80 + "\n")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ RAGAS evaluation failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    except Exception as e:
        logger.error(f"❌ Error during evaluation: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    logger.info("🚀 Starting RAGAS Evaluation Runner...")
    success = run_ragas_evaluation()
    sys.exit(0 if success else 1)
