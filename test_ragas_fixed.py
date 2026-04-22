#!/usr/bin/env python3
"""
Quick test to verify JSON cleaning works with a small batch.
"""
import os
import pandas as pd
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def test_json_cleaning():
    """Test JSON cleaning on a small batch."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    base_path = Path("results/experiments/all_experiments_results.csv")
    base = pd.read_csv(base_path)
    
    # Take just first 5 rows for testing
    test_rows = base.head(5).copy()
    
    records = []
    for _, row in test_rows.iterrows():
        contexts = row.get("retrieved_contexts", "")
        if pd.isna(contexts) or contexts == "":
            contexts = []
        else:
            contexts = [str(contexts)]
        
        records.append({
            "user_input": str(row.get("question", "")),
            "response": str(row.get("generated_answer", "")),
            "retrieved_contexts": contexts,
            "reference": str(row.get("reference_answer", "")),
        })

    from datasets import Dataset
    ds = Dataset.from_list(records)
    
    from ragas import evaluate
    from ragas.metrics import answer_correctness, faithfulness
    from ragas.run_config import RunConfig
    from langchain_openai import ChatOpenAI

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        max_retries=10,
        api_key=api_key,
        timeout=60,
    )

    # Bind resources
    answer_correctness.llm = llm
    faithfulness.llm = llm

    run_config = RunConfig(
        timeout=120,
        max_retries=5,
        max_workers=1,  # Sequential for testing
        log_tenacity=False,
    )

    logger.info("🧪 Testing with 5 small samples...")
    logger.info(f"Sample 1: {records[0]['user_input'][:80]}...")
    
    try:
        result = evaluate(
            dataset=ds,
            metrics=[answer_correctness, faithfulness],
            run_config=run_config,
            raise_exceptions=False,
            show_progress=True,
        )

        df_result = result.to_pandas()
        logger.info(f"\n✅ Test SUCCESS! Got {len(df_result)} results")
        logger.info(f"\nResults preview:")
        print(df_result[['answer_correctness', 'faithfulness']])
        
        # Check for NaN
        nan_count_ac = df_result['answer_correctness'].isna().sum()
        nan_count_faith = df_result['faithfulness'].isna().sum()
        logger.info(f"\nNaN counts: answer_correctness={nan_count_ac}, faithfulness={nan_count_faith}")
        
        if nan_count_ac == 0 and nan_count_faith == 0:
            logger.info("✅ All 5 test samples evaluated successfully!")
            logger.info("📈 Ready to proceed with full evaluation")
            return True
        else:
            logger.warning(f"⚠️  Some metrics failed: {nan_count_ac + nan_count_faith} NaN values")
            return False
            
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = test_json_cleaning()
    exit(0 if success else 1)
