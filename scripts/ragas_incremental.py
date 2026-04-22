#!/usr/bin/env python3
"""
RAGAS evaluation with INCREMENTAL SAVING - saves after each sample.
Process one sample at a time, catch errors gracefully, save immediately.
NO BATCH PROCESSING to avoid losing progress.
"""
import os
import pandas as pd
from pathlib import Path
import logging
import time
from typing import Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

TARGET_METRICS = ["answer_correctness", "faithfulness", "answer_relevancy", "context_precision"]


def parse_contexts(ctx):
    """Parse retrieved contexts from various formats."""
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


def evaluate_single_metric(metric, data_dict: dict, metric_name: str) -> Optional[float]:
    """
    Evaluate a single metric on a single sample.
    Returns score or None if failed.
    """
    try:
        from datasets import Dataset
        ds = Dataset.from_list([data_dict])
        
        # Use single_turn_ascore() for async evaluation
        import asyncio
        from ragas.dataset_schema import SingleTurnSample
        
        # Build sample
        sample = SingleTurnSample(
            user_input=data_dict["user_input"],
            response=data_dict["response"],
            retrieved_contexts=data_dict["retrieved_contexts"],
            reference=data_dict.get("reference", "")
        )
        
        # Run metric
        result = asyncio.run(metric.single_turn_ascore(sample))
        
        if result is not None and not pd.isna(result):
            return float(result)
        return None
        
    except Exception as e:
        logger.warning(f"Failed to evaluate {metric_name}: {str(e)[:100]}")
        return None


def main():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    base_path = Path("results/experiments/all_experiments_results.csv")
    detailed_path = Path("results/experiments/ragas_scores_detailed.csv")

    if not base_path.exists():
        raise FileNotFoundError(str(base_path))

    base = pd.read_csv(base_path)
    base = base.reset_index(drop=True)

    # Load existing or create new
    if detailed_path.exists():
        existing = pd.read_csv(detailed_path).reset_index(drop=True)
        logger.info(f"✓ Loaded existing: {len(existing)} rows")
    else:
        existing = pd.DataFrame()
        logger.info("Starting fresh")

    # Prepare output frame
    out = pd.DataFrame({
        "experiment": base["experiment"],
        "id": base["id"],
        "user_input": base["question"],
        "retrieved_contexts": base["retrieved_contexts"],
        "response": base["generated_answer"],
        "reference": base["reference_answer"],
    })

    # Copy existing metrics
    for metric in TARGET_METRICS:
        if metric in existing.columns:
            out[metric] = pd.to_numeric(existing[metric], errors="coerce")
        else:
            out[metric] = pd.NA

    # Find rows needing work
    missing_mask = out[TARGET_METRICS].isna().any(axis=1)
    missing_idx = out.index[missing_mask].tolist()
    
    logger.info(f"\n📊 Status:")
    logger.info(f"   Total rows: {len(out)}")
    logger.info(f"   Rows needing work: {len(missing_idx)}")
    
    for metric in TARGET_METRICS:
        need = out[metric].isna().sum()
        logger.info(f"   {metric}: {need} rows need evaluation")

    if len(missing_idx) == 0:
        logger.info("✓ All complete!")
        return

    # Initialize metrics
    from ragas.metrics import answer_correctness, faithfulness, answer_relevancy, context_precision
    from langchain_openai import ChatOpenAI
    from langchain_community.embeddings import HuggingFaceEmbeddings

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        max_retries=3,  # Lower retries to avoid waste
        api_key=api_key,
        timeout=60,
    )

    emb = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2", 
        model_kwargs={"device": "cpu"}
    )

    # Bind resources
    answer_correctness.llm = llm
    faithfulness.llm = llm
    answer_relevancy.llm = llm
    answer_relevancy.embeddings = emb
    context_precision.llm = llm

    metric_map = {
        "answer_correctness": answer_correctness,
        "faithfulness": faithfulness,
        "answer_relevancy": answer_relevancy,
        "context_precision": context_precision,
    }

    logger.info(f"\n🚀 Starting INCREMENTAL evaluation...")
    logger.info(f"   Processing {len(missing_idx)} rows")
    logger.info(f"   Saving after EACH sample")
    
    total_api_calls = 0
    successful_metrics = 0
    failed_metrics = 0
    
    start_time = time.time()

    for idx_num, row_idx in enumerate(missing_idx, 1):
        row = base.loc[row_idx]
        exp = row["experiment"]
        sample_id = row["id"]
        
        # Check which metrics this row needs
        needed_metrics = [m for m in TARGET_METRICS if pd.isna(out.at[row_idx, m])]
        
        if not needed_metrics:
            continue
            
        logger.info(f"\n[{idx_num}/{len(missing_idx)}] {exp} / {sample_id}")
        logger.info(f"   Needs: {', '.join(needed_metrics)}")
        
        # Prepare data dict
        data_dict = {
            "user_input": str(row.get("question", "")),
            "response": str(row.get("generated_answer", "")),
            "retrieved_contexts": parse_contexts(row.get("retrieved_contexts", "")),
            "reference": str(row.get("reference_answer", "")),
        }
        
        row_updated = False
        
        # Evaluate each needed metric
        for metric_name in needed_metrics:
            metric_obj = metric_map[metric_name]
            
            try:
                score = evaluate_single_metric(metric_obj, data_dict, metric_name)
                total_api_calls += 1
                
                if score is not None:
                    out.at[row_idx, metric_name] = float(score)
                    logger.info(f"   ✓ {metric_name}: {score:.3f}")
                    successful_metrics += 1
                    row_updated = True
                else:
                    logger.warning(f"   ✗ {metric_name}: Failed (returned None)")
                    failed_metrics += 1
                    
            except Exception as e:
                logger.error(f"   ✗ {metric_name}: Exception - {str(e)[:80]}")
                failed_metrics += 1
                total_api_calls += 1
            
            # Small delay between metrics
            time.sleep(0.5)
        
        # SAVE IMMEDIATELY after processing this row
        if row_updated:
            out.to_csv(detailed_path, index=False)
            logger.info(f"   💾 Saved checkpoint")
        
        # Progress stats
        elapsed = time.time() - start_time
        avg_per_row = elapsed / idx_num
        remaining_rows = len(missing_idx) - idx_num
        eta_seconds = remaining_rows * avg_per_row
        eta_minutes = eta_seconds / 60
        
        if idx_num % 5 == 0:
            logger.info(f"\n📈 Progress: {idx_num}/{len(missing_idx)} rows")
            logger.info(f"   Success: {successful_metrics}, Failed: {failed_metrics}")
            logger.info(f"   API calls: {total_api_calls}")
            logger.info(f"   ETA: {eta_minutes:.1f} minutes")

    # Final save
    out.to_csv(detailed_path, index=False)
    
    elapsed_total = time.time() - start_time
    logger.info(f"\n✅ COMPLETED in {elapsed_total/60:.1f} minutes")
    logger.info(f"   Total API calls: {total_api_calls}")
    logger.info(f"   Successful: {successful_metrics}")
    logger.info(f"   Failed: {failed_metrics}")
    logger.info(f"   Success rate: {successful_metrics/(successful_metrics+failed_metrics)*100:.1f}%")
    
    # Final coverage
    coverage = out[TARGET_METRICS].notna().mean().to_dict()
    logger.info(f"\n📊 Final coverage:")
    for metric, cov in coverage.items():
        complete = out[metric].notna().sum()
        logger.info(f"   {metric}: {complete}/312 ({cov*100:.1f}%)")


if __name__ == "__main__":
    main()
