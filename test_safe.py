#!/usr/bin/env python3
"""
TEST VERSION: ragas_safe on 3 samples only
Verify all mechanisms work before full run
"""
import os
import pandas as pd
from pathlib import Path
import logging
import time
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

TARGET_METRICS = ["answer_correctness", "faithfulness", "answer_relevancy", "context_precision"]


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
        raise RuntimeError("❌ OPENAI_API_KEY not set")

    base_path = Path("results/experiments/all_experiments_results.csv")
    detailed_path = Path("results/experiments/ragas_scores_test.csv")

    base = pd.read_csv(base_path).head(3).reset_index(drop=True)  # Only 3 rows
    
    if not detailed_path.exists():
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
            out[f"{metric}_status"] = "PENDING"
    else:
        out = pd.read_csv(detailed_path)

    logger.info("🧪 TEST: ragas_safe on 3 samples\n")

    # Find work
    work_needed = []
    for idx in range(len(out)):
        for metric in TARGET_METRICS:
            status_col = f"{metric}_status"
            if status_col not in out.columns:
                out[status_col] = "PENDING"
            if out.at[idx, status_col] not in ["DONE", "SKIPPED"]:
                work_needed.append((idx, metric))

    logger.info(f"Metrics to evaluate: {len(work_needed)}")
    
    if len(work_needed) == 0:
        logger.info("✓ All done!")
        return

    # Init LLM
    from ragas.metrics import answer_correctness, faithfulness, answer_relevancy, context_precision
    from ragas.dataset_schema import SingleTurnSample
    from langchain_openai import ChatOpenAI
    from langchain_community.embeddings import HuggingFaceEmbeddings
    import asyncio

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        max_retries=1,  # 1 RETRY ONLY
        api_key=api_key,
        timeout=90,
        model_kwargs={"response_format": {"type": "json_object"}},
    )

    emb = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"}
    )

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

    logger.info("✓ LLM initialized (zero retries)\n")

    # Evaluate
    stats = {"done": 0, "skipped": 0, "cost": 0.0}
    start_time = time.time()

    for idx_num, (row_idx, metric_name) in enumerate(work_needed, 1):
        row = base.loc[row_idx]
        exp = out.at[row_idx, "experiment"]
        sample_id = out.at[row_idx, "id"]
        
        logger.info(f"[{idx_num}/{len(work_needed)}] {exp} / {sample_id}")
        logger.info(f"  Evaluating: {metric_name}")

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

        metric_obj = metric_map[metric_name]
        
        try:
            score = asyncio.run(metric_obj.single_turn_ascore(sample))
            
            if score is not None and not pd.isna(score):
                out.at[row_idx, metric_name] = float(score)
                out.at[row_idx, f"{metric_name}_status"] = "DONE"
                logger.info(f"  ✓ DONE: {score:.3f}")
                stats["done"] += 1
                stats["cost"] += 0.0005
            else:
                out.at[row_idx, f"{metric_name}_status"] = "SKIPPED"
                logger.info(f"  ⊘ SKIPPED: returned None")
                stats["skipped"] += 1
                
        except Exception as e:
            out.at[row_idx, f"{metric_name}_status"] = "SKIPPED"
            logger.info(f"  ✗ SKIPPED: {str(e)[:60]}")
            stats["skipped"] += 1

        # SAVE immediately
        out.to_csv(detailed_path, index=False)
        logger.info(f"  💾 Saved\n")
        time.sleep(0.5)

    elapsed = time.time() - start_time
    logger.info(f"{'='*60}")
    logger.info(f"✅ TEST COMPLETE")
    logger.info(f"  Done: {stats['done']}")
    logger.info(f"  Skipped: {stats['skipped']}")
    logger.info(f"  Time: {elapsed:.1f}s")
    logger.info(f"  Cost: ${stats['cost']:.4f}")
    logger.info(f"{'='*60}")
    
    success_rate = stats['done'] / len(work_needed) * 100 if len(work_needed) > 0 else 0
    logger.info(f"\n✓ Success rate: {success_rate:.0f}%")
    
    if success_rate >= 80:
        logger.info("✅ READY FOR FULL RUN!")
        return True
    else:
        logger.warning(f"⚠️  Low success rate, needs investigation")
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
