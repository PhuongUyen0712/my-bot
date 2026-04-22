"""
RAGAS Evaluation Script for Master's Thesis
==============================================

Three-method comparison with method-specific metrics:
- LEVEL A: Answer quality (all 3 methods)
  * answer_correctness
  * answer_relevancy  
  * answer_similarity
  
- LEVEL B: Retrieval grounding (baseline_rag_text_only & proposed_full only)
  * faithfulness
  * context_precision
  * context_recall
  * (baseline_llm_only: NaN for retrieval metrics - NOT fabricated)

Features:
- Incremental evaluation and saving
- Automatic resume from existing output
- Method-specific metric rules
- Error resilience
- One retry on failure, then skip
- Never overwrites valid existing scores
"""

import os
import sys
import json
import argparse
import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict
import logging

# RAGAS imports
from ragas import evaluate
from ragas.metrics import (
    answer_correctness,
    answer_relevancy,
    answer_similarity,
    faithfulness,
    context_precision,
    context_recall,
)
from datasets import Dataset
from langchain_openai import ChatOpenAI

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('openai').setLevel(logging.WARNING)

# Configuration
INPUT_CSV = 'results/experiments/all_experiments_results.csv'
OUTPUT_CSV = 'results/experiments/ragas_scores_detailed.csv'
TEMP_CSV = 'results/experiments/ragas_scores_detailed.tmp.csv'

# RAGAS Configuration - Cost-optimized
LLM_MODEL = "gpt-4o-mini"  # Fast and cheap
TIMEOUT = 60  # seconds per evaluation


class RAGASEvaluator:
    """Manages RAGAS evaluation with incremental saving and resume capability."""
    
    def __init__(self):
        """Initialize evaluator and load existing output if present."""
        self.llm = ChatOpenAI(
            model=LLM_MODEL,
            temperature=0,
            model_kwargs={"response_format": {"type": "json_object"}},
        )
        self._init_metrics()
        self.metric_map = {
            'answer_correctness': answer_correctness,
            'answer_relevancy': answer_relevancy,
            'answer_similarity': answer_similarity,
            'faithfulness': faithfulness,
            'context_precision': context_precision,
            'context_recall': context_recall,
        }
        self.output_df = self._load_or_create_output()
        
    def _init_metrics(self):
        """Initialize RAGAS metrics with LLM."""
        self.level_a_metrics = [
            answer_correctness,
            answer_relevancy,
            answer_similarity,
        ]
        self.level_b_metrics = [
            faithfulness,
            context_precision,
            context_recall,
        ]
        # Configure metrics with LLM
        for metric in self.level_a_metrics + self.level_b_metrics:
            metric.llm = self.llm
    
    def _load_or_create_output(self) -> pd.DataFrame:
        """Load existing output or create new template keyed by (experiment, id)."""
        input_df = pd.read_csv(INPUT_CSV, dtype={'id': str})

        base_cols = [
            'experiment',
            'experiment_description',
            'id',
            'question',
            'reference_answer',
            'generated_answer',
            'num_chunks_retrieved',
            'elapsed_time',
            'retrieved_contexts',
            'ui_signal',
        ]
        ragas_cols = [
            'answer_correctness',
            'answer_relevancy',
            'answer_similarity',
            'faithfulness',
            'context_precision',
            'context_recall',
        ]

        template_df = input_df[base_cols].copy()
        for col in ragas_cols:
            template_df[col] = np.nan
        template_df['eval_status'] = 'pending'
        template_df['error_message'] = ''
        template_df['processed_at'] = ''

        if not os.path.exists(OUTPUT_CSV):
            logger.info(f"Creating new output template")
            return template_df

        logger.info(f"Loading existing output from {OUTPUT_CSV}")
        existing_df = pd.read_csv(OUTPUT_CSV, dtype={'id': str})

        # Ensure expected columns exist.
        for col in template_df.columns:
            if col not in existing_df.columns:
                existing_df[col] = template_df[col] if col in template_df else np.nan

        merged = template_df.merge(
            existing_df,
            on=['experiment', 'id'],
            how='left',
            suffixes=('', '_old'),
        )

        # For data columns, prefer fresh input snapshot; for score/status, keep existing values.
        for col in ['answer_correctness', 'answer_relevancy', 'answer_similarity', 'faithfulness', 'context_precision', 'context_recall', 'eval_status', 'error_message', 'processed_at']:
            old_col = f"{col}_old"
            if old_col in merged.columns:
                merged[col] = merged[old_col].where(~merged[old_col].isna(), merged[col])

        # Cleanup helper columns.
        merged = merged[[c for c in merged.columns if not c.endswith('_old')]]

        # Retrieval-grounded metrics are not applicable for baseline_llm_only.
        llm_mask = merged['experiment'] == 'baseline_llm_only'
        merged.loc[llm_mask, ['faithfulness', 'context_precision', 'context_recall']] = np.nan

        return merged
    
    def _get_method_metrics(self, experiment: str) -> List[str]:
        """Determine which metrics to compute for this experiment.
        
        Args:
            experiment: experiment name
            
        Returns:
            List of metric column names to compute
        """
        # LEVEL A: All experiments get answer quality metrics
        metrics = [
            'answer_correctness',
            'answer_relevancy',
            'answer_similarity',
        ]
        
        # LEVEL B: Only RAG-based methods get retrieval metrics
        if experiment in ['baseline_rag_text_only', 'proposed_full']:
            metrics.extend([
                'faithfulness',
                'context_precision',
                'context_recall',
            ])
        
        return metrics
    
    def _missing_required_metrics(self, row: pd.Series) -> List[str]:
        """Return required metric columns that are still missing for a row."""
        required = self._get_method_metrics(row['experiment'])
        missing = [m for m in required if pd.isna(row.get(m, np.nan))]
        return missing

    def _is_row_complete(self, row_idx: int) -> bool:
        """A row is complete if all required metric cells are already filled."""
        row = self.output_df.iloc[row_idx]
        return len(self._missing_required_metrics(row)) == 0
    
    def _parse_retrieved_contexts(self, contexts_str: str) -> str:
        """Parse retrieved_contexts JSON safely.
        
        Args:
            contexts_str: JSON string of contexts
            
        Returns:
            Plain text of contexts or empty string
        """
        if pd.isna(contexts_str) or contexts_str == '[]' or not contexts_str:
            return ''
        
        try:
            # Try to parse as JSON
            if isinstance(contexts_str, str):
                contexts_data = json.loads(contexts_str)
                # If it's a list, join strings
                if isinstance(contexts_data, list):
                    return '\n'.join(str(c) for c in contexts_data)
                else:
                    return str(contexts_data)
            return str(contexts_str)
        except (json.JSONDecodeError, TypeError):
            # If JSON parsing fails, return as-is
            return str(contexts_str)
    
    def _evaluate_row(self, row_idx: int, retry: bool = False) -> bool:
        """Evaluate a single row.
        
        Args:
            row_idx: row index to evaluate
            retry: whether this is a retry
            
        Returns:
            True if successful, False otherwise
        """
        row = self.output_df.iloc[row_idx]
        experiment = row['experiment']
        sample_id = row['id']

        # Never recompute rows with all required metric cells already present.
        if self._is_row_complete(row_idx):
            self.output_df.at[row_idx, 'eval_status'] = 'success'
            return True
        
        try:
            # Compute only missing required metric cells.
            metrics_to_compute = self._missing_required_metrics(row)

            # For baseline_llm_only retrieval metrics are explicitly N/A.
            if experiment == 'baseline_llm_only':
                for metric in ['faithfulness', 'context_precision', 'context_recall']:
                    self.output_df.at[row_idx, metric] = np.nan

            # If nothing left to compute, mark success and return.
            if len(metrics_to_compute) == 0:
                self.output_df.at[row_idx, 'eval_status'] = 'success'
                self.output_df.at[row_idx, 'error_message'] = ''
                if not self.output_df.at[row_idx, 'processed_at']:
                    self.output_df.at[row_idx, 'processed_at'] = datetime.now().isoformat()
                return True
            
            # Parse contexts
            contexts_str = self._parse_retrieved_contexts(row['retrieved_contexts'])
            
            # Prepare evaluation data
            eval_data = {
                'question': [row['question']],
                'reference': [row['reference_answer']],
                'answer': [row['generated_answer']],
                'contexts': [[contexts_str] if contexts_str else []],
            }
            
            # Create dataset
            dataset = Dataset.from_dict(eval_data)

            metrics = [self.metric_map[m] for m in metrics_to_compute]
            
            # Run evaluation
            logger.info(f"Evaluating {experiment} | {sample_id} | missing_metrics={len(metrics)}")
            
            results = evaluate(
                dataset=dataset,
                metrics=metrics,
                llm=self.llm,
            )

            score_row = results.to_pandas().iloc[0].to_dict()
            
            # Fill only missing metric cells; never overwrite existing valid scores.
            for metric in metrics_to_compute:
                if pd.isna(self.output_df.at[row_idx, metric]):
                    self.output_df.at[row_idx, metric] = score_row.get(metric, np.nan)

            # Baseline retrieval metrics must always remain N/A.
            if experiment == 'baseline_llm_only':
                for metric in ['faithfulness', 'context_precision', 'context_recall']:
                    self.output_df.at[row_idx, metric] = np.nan

            # Require all method-required metric cells before success.
            remaining_missing = self._missing_required_metrics(self.output_df.iloc[row_idx])
            if remaining_missing:
                raise RuntimeError(f"Missing required metrics after evaluate: {remaining_missing}")
            
            # Update status
            self.output_df.at[row_idx, 'eval_status'] = 'success'
            self.output_df.at[row_idx, 'processed_at'] = datetime.now().isoformat()
            self.output_df.at[row_idx, 'error_message'] = ''
            
            logger.info(f"✓ Success: {experiment} | {sample_id}")
            return True
            
        except Exception as e:
            error_msg = str(e)[:100]
            logger.warning(f"✗ Error: {experiment} | {sample_id} | {error_msg}")
            
            if not retry:
                # Attempt one retry
                logger.info(f"  Retrying...")
                return self._evaluate_row(row_idx, retry=True)
            else:
                # Failed after retry - mark and continue
                self.output_df.at[row_idx, 'eval_status'] = 'failed'
                self.output_df.at[row_idx, 'error_message'] = error_msg
                logger.warning(f"  Skipped after retry")
                return False
    
    def _save_checkpoint(self):
        """Durably save both temp and primary output files."""
        self.output_df.to_csv(TEMP_CSV, index=False)
        self.output_df.to_csv(OUTPUT_CSV, index=False)
        logger.info("Checkpoint saved -> %s", OUTPUT_CSV)

    def validate_small_batch(self, max_rows: int = 3):
        """Run validation on a few unfinished rows to catch configuration issues."""
        logger.info("\n" + "="*60)
        logger.info(f"VALIDATION PHASE: Testing up to {max_rows} unfinished samples")
        logger.info("="*60)

        # Prioritize one unfinished row per experiment, then fill remaining slots.
        chosen_indices = []
        for exp in ['baseline_llm_only', 'baseline_rag_text_only', 'proposed_full']:
            subset = self.output_df[self.output_df['experiment'] == exp]
            for idx in subset.index:
                if not self._is_row_complete(int(idx)):
                    chosen_indices.append(int(idx))
                    break

        if len(chosen_indices) < max_rows:
            for idx in self.output_df.index:
                idx_i = int(idx)
                if idx_i in chosen_indices:
                    continue
                if not self._is_row_complete(idx_i):
                    chosen_indices.append(idx_i)
                if len(chosen_indices) >= max_rows:
                    break
        
        pending_indices = chosen_indices[:max_rows]

        if len(pending_indices) == 0:
            logger.info("No pending rows - all samples already evaluated!")
            return True
        
        success_count = 0
        for idx in pending_indices:
            if self._evaluate_row(int(idx)):
                success_count += 1
            # Save immediately after each processed row.
            self._save_checkpoint()
        
        logger.info(f"\nValidation Result: {success_count}/{len(pending_indices)} successful")
        
        # Test save/resume capability
        logger.info("\nTesting incremental save and resume...")
        self._save_checkpoint()
        reloaded = pd.read_csv(OUTPUT_CSV, dtype={'id': str})
        logger.info(f"✓ Save and reload successful ({len(reloaded)} rows)")
        
        if success_count == 0:
            logger.error("Validation FAILED - no samples could be evaluated")
            return False
        
        logger.info("\n" + "="*60)
        logger.info("VALIDATION PASSED - Ready for full run")
        logger.info("="*60 + "\n")
        return True
    
    def run_full_evaluation(self):
        """Run full evaluation on all pending rows."""
        logger.info("\n" + "="*60)
        logger.info("FULL EVALUATION PHASE")
        logger.info("="*60)
        
        pending_count = sum(not self._is_row_complete(int(i)) for i in self.output_df.index)
        logger.info(f"\nRows to evaluate: {pending_count}/{len(self.output_df)}")
        logger.info(f"Already completed: {(self.output_df['eval_status'] == 'success').sum()}")
        logger.info(f"Previously failed: {(self.output_df['eval_status'] == 'failed').sum()}\n")
        
        if pending_count == 0:
            logger.info("All samples already evaluated!")
            return
        
        # Process rows that still have missing required metric cells.
        pending_indices = [int(i) for i in self.output_df.index if not self._is_row_complete(int(i))]
        
        for i, idx in enumerate(pending_indices):
            row_num = i + 1
            logger.info(f"[{row_num}/{pending_count}]")
            
            self._evaluate_row(int(idx))
            
            # Save after each row
            self._save_checkpoint()
        
        # Final save
        self._save_checkpoint()
        
        # Summary
        logger.info("\n" + "="*60)
        logger.info("EVALUATION COMPLETE")
        logger.info("="*60)
        final_success = (self.output_df['eval_status'] == 'success').sum()
        final_failed = (self.output_df['eval_status'] == 'failed').sum()
        logger.info(f"Successfully evaluated: {final_success}")
        logger.info(f"Failed (skipped): {final_failed}")
        logger.info(f"Output written to: {OUTPUT_CSV}")


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description='RAGAS evaluation with resumable checkpoints.')
    parser.add_argument('--validation-only', action='store_true', help='Run tiny validation only; do not start full evaluation.')
    parser.add_argument('--max-rows', type=int, default=3, help='Rows to process during validation-only mode (3-5 recommended).')
    parser.add_argument('--yes', action='store_true', help='Skip interactive prompt and continue full run after validation.')
    args = parser.parse_args()

    logger.info("RAGAS Evaluation for Master's Thesis")
    logger.info("=====================================\n")
    
    # Check OpenAI key
    if not os.getenv('OPENAI_API_KEY'):
        logger.error("ERROR: OPENAI_API_KEY not set")
        sys.exit(1)
    
    # Initialize evaluator
    evaluator = RAGASEvaluator()
    
    # Run validation
    if not evaluator.validate_small_batch(max_rows=max(1, args.max_rows)):
        logger.error("Validation failed - aborting")
        sys.exit(1)

    if args.validation_only:
        logger.info("Validation-only mode complete. Full run not started.")
        return
    
    # Check if user wants to continue
    if not args.yes:
        print("\nReady to start full evaluation? (Press Enter to continue, Ctrl+C to abort)")
        try:
            input()
        except KeyboardInterrupt:
            logger.info("\nAborted by user")
            sys.exit(0)
    
    # Run full evaluation
    evaluator.run_full_evaluation()


if __name__ == '__main__':
    main()
