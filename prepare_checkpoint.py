#!/usr/bin/env python3
"""
Prepare checkpoint for safe evaluation:
- Add status columns for tracking
- Verify data integrity
- Test on 3 samples only
"""
import os
import pandas as pd
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

TARGET_METRICS = ["answer_correctness", "faithfulness", "answer_relevancy", "context_precision"]


def main():
    detailed_path = Path("results/experiments/ragas_scores_detailed.csv")
    
    logger.info("🔧 Preparing checkpoint...\n")
    
    # Load
    df = pd.read_csv(detailed_path)
    logger.info(f"Loaded: {len(df)} rows\n")
    
    # Add or ensure status columns
    for metric in TARGET_METRICS:
        status_col = f"{metric}_status"
        if status_col not in df.columns:
            df[status_col] = "PENDING"
            logger.info(f"✓ Added column: {status_col}")
    
    # Mark already-complete metrics as DONE
    for metric in TARGET_METRICS:
        status_col = f"{metric}_status"
        # If metric value is not NaN, mark as DONE
        df.loc[df[metric].notna(), status_col] = "DONE"
    
    logger.info("\n📊 Current status:")
    for metric in TARGET_METRICS:
        status_col = f"{metric}_status"
        done = (df[status_col] == "DONE").sum()
        logger.info(f"   {metric}: {done}/312 already done")
    
    # Save updated checkpoint
    df.to_csv(detailed_path, index=False)
    logger.info(f"\n✓ Checkpoint updated: {detailed_path}")
    
    # Now prepare test subset (first 3 rows)
    test_path = Path("results/experiments/ragas_scores_test.csv")
    test_df = df.iloc[:3].copy()
    
    # Reset status for test
    for metric in TARGET_METRICS:
        status_col = f"{metric}_status"
        test_df[status_col] = "PENDING"
        test_df[metric] = pd.NA
    
    test_df.to_csv(test_path, index=False)
    logger.info(f"✓ Test subset: {test_path} (3 rows)")
    
    logger.info("\n✅ Ready for testing!")


if __name__ == "__main__":
    main()
