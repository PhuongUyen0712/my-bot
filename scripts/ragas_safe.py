#!/usr/bin/env python3
"""
ULTRA-SAFE RAGAS Evaluation - Zero wasted API calls
- Save after EACH metric (not batch)
- FAIL ONCE = SKIP (no retries = no waste)
- Resume from exact checkpoint
- Real-time cost tracking
"""
import os
import pandas as pd
from pathlib import Path
import logging
import time
import json
from typing import Optional, Dict
from datetime import datetime
import argparse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

TARGET_METRICS = ["answer_correctness", "faithfulness", "answer_relevancy", "context_precision"]
COST_PER_METRIC = 0.0005  # Rough estimate for gpt-4o-mini per metric eval


def parse_contexts(ctx):
    """Parse retrieved contexts."""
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
    parser = argparse.ArgumentParser(description="Ultra-safe incremental RAGAS evaluator")
    parser.add_argument("--retry-skipped", action="store_true", help="Retry metrics that were marked SKIPPED")
    parser.add_argument("--start-row", type=int, default=0, help="Only process rows with index >= start-row")
    parser.add_argument("--max-items", type=int, default=0, help="Process at most N metric items (0 = all)")
    parser.add_argument(
        "--metrics",
        type=str,
        default=",".join(TARGET_METRICS),
        help="Comma-separated metrics to process (e.g. answer_correctness,faithfulness)",
    )
    args = parser.parse_args()

    selected_metrics = [m.strip() for m in args.metrics.split(",") if m.strip()]
    invalid_metrics = [m for m in selected_metrics if m not in TARGET_METRICS]
    if invalid_metrics:
        raise ValueError(f"Invalid metrics: {invalid_metrics}. Valid metrics: {TARGET_METRICS}")

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("❌ OPENAI_API_KEY not set")

    base_path = Path("results/experiments/all_experiments_results.csv")
    detailed_path = Path("results/experiments/ragas_scores_detailed.csv")
    log_path = Path("results/experiments/ragas_safe.log")

    if not base_path.exists():
        raise FileNotFoundError(f"❌ {base_path} not found")

    base = pd.read_csv(base_path).reset_index(drop=True)
    
    # Load or create checkpoint
    if detailed_path.exists():
        out = pd.read_csv(detailed_path).reset_index(drop=True)
        logger.info(f"✓ Loaded checkpoint: {len(out)} rows")
    else:
        out = pd.DataFrame({
            "experiment": base["experiment"],
            "id": base["id"],
            "user_input": base["question"],
            "retrieved_contexts": base["retrieved_contexts"],
            "response": base["generated_answer"],
            "reference": base["reference_answer"],
        })
        for metric in TARGET_METRICS:
            out[metric] = pd.NA
            out[f"{metric}_status"] = "PENDING"  # PENDING/DONE/SKIPPED/FAILED
            out[f"{metric}_error"] = ""
        logger.info("✓ Started fresh")

    # Find what needs work
    work_needed = []
    for idx, row in out.iterrows():
        if idx < args.start_row:
            continue
        for metric in selected_metrics:
            status_col = f"{metric}_status"
            error_col = f"{metric}_error"
            if status_col not in out.columns:
                out[status_col] = "PENDING"
            if error_col not in out.columns:
                out[error_col] = ""
            
            status = out.at[idx, status_col]
            if status == "DONE":
                continue
            if status == "SKIPPED" and not args.retry_skipped:
                continue
            if status in ["PENDING", "FAILED"] or (status == "SKIPPED" and args.retry_skipped):
                work_needed.append((idx, metric))

    if args.max_items > 0:
        work_needed = work_needed[: args.max_items]

    logger.info(f"\n📊 CHECKPOINT ANALYSIS:")
    logger.info(f"   Total rows: {len(out)}")
    logger.info(f"   Total metrics needed: {len(work_needed)}")
    
    # Summary by status
    for metric in selected_metrics:
        done = (out[f"{metric}_status"] == "DONE").sum()
        skipped = (out[f"{metric}_status"] == "SKIPPED").sum()
        pending = (out[f"{metric}_status"] == "PENDING").sum()
        failed = (out[f"{metric}_status"] == "FAILED").sum()
        logger.info(f"   {metric}: {done} done, {skipped} skipped, {failed} failed, {pending} pending")

    if len(work_needed) == 0:
        logger.info("✅ All metrics complete!")
        return

    # Initialize RAGAS
    from ragas.metrics import answer_correctness, faithfulness, answer_relevancy, context_precision
    from ragas.dataset_schema import SingleTurnSample
    from langchain_openai import ChatOpenAI
    from langchain_community.embeddings import HuggingFaceEmbeddings
    import asyncio

    logger.info("\n🔧 Initializing LLM & Embeddings...")
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        max_retries=1,  # ⭐ 1 RETRY ONLY - fail twice = skip (still minimal)
        api_key=api_key,
        timeout=90,
        model_kwargs={"response_format": {"type": "json_object"}},
    )

    needs_answer_relevancy = any(metric_name == "answer_relevancy" for _, metric_name in work_needed)
    emb = None
    if needs_answer_relevancy:
        emb = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"}
        )

    # Bind
    answer_correctness.llm = llm
    faithfulness.llm = llm
    answer_relevancy.llm = llm
    if emb is not None:
        answer_relevancy.embeddings = emb
    context_precision.llm = llm

    metric_map = {
        "answer_correctness": answer_correctness,
        "faithfulness": faithfulness,
        "answer_relevancy": answer_relevancy,
        "context_precision": context_precision,
    }

    logger.info(f"✓ LLM ready (gpt-4o-mini, max_retries=1)")
    if emb is not None:
        logger.info("✓ Embeddings ready (all-MiniLM-L6-v2)\n")
    else:
        logger.info("✓ Embeddings skipped (not needed for selected metrics)\n")

    # Main loop
    logger.info(f"🚀 Starting evaluation: {len(work_needed)} metrics to process\n")
    
    stats = {
        "done": 0,
        "skipped": 0,
        "failed": 0,
        "api_calls": 0,
        "estimated_cost": 0.0,
    }
    
    start_time = time.time()

    for work_idx, (row_idx, metric_name) in enumerate(work_needed, 1):
        # Get row data
        row = base.loc[row_idx]
        exp = out.at[row_idx, "experiment"]
        sample_id = out.at[row_idx, "id"]
        
        # Progress indicator
        pct = (work_idx / len(work_needed)) * 100
        elapsed = time.time() - start_time
        per_item = elapsed / work_idx if work_idx > 0 else 0
        remaining = (len(work_needed) - work_idx) * per_item
        
        if work_idx % 20 == 0 or work_idx == 1:
            logger.info(f"[{work_idx:4d}/{len(work_needed)}] {pct:5.1f}% | "
                       f"Done: {stats['done']} | Skipped: {stats['skipped']} | "
                       f"ETA: {remaining/60:.1f}m | Cost: ${stats['estimated_cost']:.2f}")

        # Prepare sample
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

        # Try to evaluate - FAIL ONCE = SKIP
        metric_obj = metric_map[metric_name]
        
        try:
            score = asyncio.run(metric_obj.single_turn_ascore(sample))
            
            if score is not None and not pd.isna(score):
                out.at[row_idx, metric_name] = float(score)
                out.at[row_idx, f"{metric_name}_status"] = "DONE"
                out.at[row_idx, f"{metric_name}_error"] = ""
                stats["done"] += 1
                stats["api_calls"] += 1
                stats["estimated_cost"] += COST_PER_METRIC
            else:
                # Returned None
                out.at[row_idx, f"{metric_name}_status"] = "SKIPPED"
                out.at[row_idx, f"{metric_name}_error"] = "returned_none"
                stats["skipped"] += 1
                stats["api_calls"] += 1
                logger.debug(f"  ⊘ {exp}/{sample_id}: {metric_name} returned None")
                
        except Exception as e:
            # FAIL = SKIP (no retry)
            out.at[row_idx, f"{metric_name}_status"] = "SKIPPED"
            out.at[row_idx, f"{metric_name}_error"] = str(e)[:200]
            stats["skipped"] += 1
            error_msg = str(e)[:80]
            logger.debug(f"  ✗ {exp}/{sample_id}: {metric_name} failed - {error_msg}")

        # SAVE IMMEDIATELY after each metric
        out.to_csv(detailed_path, index=False)

        # Quick delay between requests
        time.sleep(0.1)

    # Final stats
    elapsed_total = time.time() - start_time
    logger.info(f"\n{'='*80}")
    logger.info(f"✅ EVALUATION COMPLETE")
    logger.info(f"{'='*80}")
    logger.info(f"Time: {elapsed_total/60:.1f} minutes")
    logger.info(f"Metrics processed: {len(work_needed)}")
    logger.info(f"  ✓ Done: {stats['done']} ({stats['done']/len(work_needed)*100:.1f}%)")
    logger.info(f"  ⊘ Skipped: {stats['skipped']} ({stats['skipped']/len(work_needed)*100:.1f}%)")
    logger.info(f"API calls: {stats['api_calls']}")
    logger.info(f"Estimated cost: ${stats['estimated_cost']:.2f}")
    logger.info(f"{'='*80}\n")

    # Final coverage
    logger.info("📊 FINAL COVERAGE:")
    for metric in selected_metrics:
        done = (out[f"{metric}_status"] == "DONE").sum()
        total = len(out)
        logger.info(f"   {metric}: {done}/{total} ({done/total*100:.1f}%)")

    logger.info(f"\n✓ Saved: {detailed_path}")
    logger.info(f"✓ Log: {log_path}")


if __name__ == "__main__":
    main()
