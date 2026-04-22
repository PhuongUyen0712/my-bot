#!/usr/bin/env python3
"""Test incremental approach on 3 samples."""
import os
import pandas as pd
from pathlib import Path
import logging
import time

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def parse_contexts(ctx):
    if pd.isna(ctx) or ctx == "" or ctx == "[]":
        return []
    if isinstance(ctx, list):
        return [str(c) for c in ctx if c]
    if isinstance(ctx, str):
        try:
            if ctx.startswith("["):
                import ast
                parsed = ast.literal_eval(ctx)
                return [str(c) for c in parsed if c]
        except Exception:
            pass
        if "\n" in ctx:
            return [c.strip() for c in ctx.split("\n") if c.strip()]
    return [str(ctx)]


def main():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    base_path = Path("results/experiments/all_experiments_results.csv")
    base = pd.read_csv(base_path)
    
    # Take first 3 rows only
    test_rows = base.head(3)
    
    from ragas.metrics import answer_correctness, faithfulness
    from ragas.dataset_schema import SingleTurnSample
    from langchain_openai import ChatOpenAI
    import asyncio
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        max_retries=2,
        api_key=api_key,
        timeout=60,
    )
    
    answer_correctness.llm = llm
    faithfulness.llm = llm
    
    logger.info("🧪 Testing incremental approach on 3 samples...")
    
    results = []
    
    for idx, row in test_rows.iterrows():
        logger.info(f"\n[Sample {idx+1}/3] {row['experiment']} / {row['id']}")
        
        data_dict = {
            "user_input": str(row.get("question", "")),
            "response": str(row.get("generated_answer", "")),
            "retrieved_contexts": parse_contexts(row.get("retrieved_contexts", "")),
            "reference": str(row.get("reference_answer", "")),
        }
        
        sample = SingleTurnSample(
            user_input=data_dict["user_input"],
            response=data_dict["response"],
            retrieved_contexts=data_dict["retrieved_contexts"],
            reference=data_dict.get("reference", "")
        )
        
        # Test answer_correctness
        try:
            logger.info("  Testing answer_correctness...")
            score_ac = asyncio.run(answer_correctness.single_turn_ascore(sample))
            logger.info(f"  ✓ answer_correctness: {score_ac}")
            results.append(("answer_correctness", score_ac, True))
        except Exception as e:
            logger.error(f"  ✗ answer_correctness failed: {str(e)[:80]}")
            results.append(("answer_correctness", None, False))
        
        time.sleep(1)
        
        # Test faithfulness
        try:
            logger.info("  Testing faithfulness...")
            score_faith = asyncio.run(faithfulness.single_turn_ascore(sample))
            logger.info(f"  ✓ faithfulness: {score_faith}")
            results.append(("faithfulness", score_faith, True))
        except Exception as e:
            logger.error(f"  ✗ faithfulness failed: {str(e)[:80]}")
            results.append(("faithfulness", None, False))
        
        time.sleep(1)
    
    # Summary
    success_count = sum(1 for _, _, ok in results if ok)
    total = len(results)
    logger.info(f"\n✅ Test complete: {success_count}/{total} metrics successful ({success_count/total*100:.0f}%)")
    
    if success_count >= total * 0.6:  # 60% threshold
        logger.info("✅ Ready for full run!")
        return True
    else:
        logger.warning("⚠️  Too many failures, need more debugging")
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
