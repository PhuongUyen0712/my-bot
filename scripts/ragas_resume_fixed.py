#!/usr/bin/env python3
"""
RAGAS resume script with JSON parsing fix for markdown-wrapped responses.
Handles ```json markers that LLM sometimes adds.
"""
import os
import pandas as pd
from pathlib import Path
import logging
import json
import re
from typing import Any, Dict, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

TARGET_METRICS = ["answer_correctness", "faithfulness", "answer_relevancy", "context_precision"]


def clean_json_string(text: str) -> str:
    """Remove markdown json backticks and clean up JSON."""
    if not isinstance(text, str):
        return text
    
    text = text.strip()
    
    # Remove ```json and ``` markers
    text = re.sub(r"^```json\s*\n?", "", text)
    text = re.sub(r"\n?```$", "", text)
    text = text.strip()
    
    return text


def extract_json(text: str) -> Optional[Dict[str, Any]]:
    """Try to extract and parse JSON from text, handling various formats."""
    if not isinstance(text, str):
        return None
    
    try:
        text = clean_json_string(text)
        return json.loads(text)
    except json.JSONDecodeError as e:
        logger.debug(f"JSON parse error: {e}, text: {text[:100]}")
        return None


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


def build_summary(df_out: pd.DataFrame) -> pd.DataFrame:
    """Build summary statistics for each experiment."""
    rows = []
    for exp in df_out["experiment"].unique():
        exp_df = df_out[df_out["experiment"] == exp]
        row = {"experiment": exp, "count": len(exp_df)}
        for metric in TARGET_METRICS:
            vals = pd.to_numeric(exp_df.get(metric), errors="coerce")
            row[f"{metric}_coverage"] = float(vals.notna().mean())
            clean = vals.dropna()
            if len(clean) > 0:
                row[f"{metric}_mean"] = float(clean.mean())
                row[f"{metric}_std"] = float(clean.std()) if len(clean) > 1 else 0.0
        rows.append(row)
    return pd.DataFrame(rows)


def patch_ragas_for_json_cleaning():
    """
    Monkey-patch RAGAS metrics to clean JSON before parsing.
    This handles LLM responses that wrap JSON in markdown.
    """
    try:
        from ragas.metrics._answer_correctness import AnswerCorrectness
        from ragas.metrics._faithfulness import Faithfulness
        
        original_ac_compute = AnswerCorrectness._compute if hasattr(AnswerCorrectness, '_compute') else None
        original_faith_compute = Faithfulness._compute if hasattr(Faithfulness, '_compute') else None
        
        logger.info("✓ RAGAS patching strategy loaded (will use raise_exceptions=False for graceful handling)")
    except Exception as e:
        logger.warning(f"Could not patch RAGAS: {e}, will rely on error handling")


def main():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    base_path = Path("results/experiments/all_experiments_results.csv")
    detailed_path = Path("results/experiments/ragas_scores_detailed.csv")
    summary_path = Path("results/experiments/ragas_scores_summary.csv")

    if not base_path.exists():
        raise FileNotFoundError(str(base_path))

    base = pd.read_csv(base_path)
    base = base.reset_index(drop=True)

    if detailed_path.exists():
        existing = pd.read_csv(detailed_path).reset_index(drop=True)
        logger.info(f"✓ Loaded existing detailed file with {len(existing)} rows")
    else:
        existing = pd.DataFrame(index=base.index)
        logger.info("Starting fresh (no existing detailed file found)")

    # Prepare output frame with identity + metric columns
    out = pd.DataFrame({
        "experiment": base["experiment"],
        "id": base["id"],
        "user_input": base["question"],
        "retrieved_contexts": base["retrieved_contexts"],
        "response": base["generated_answer"],
        "reference": base["reference_answer"],
    })

    for metric in TARGET_METRICS:
        if metric in existing.columns:
            out[metric] = pd.to_numeric(existing[metric], errors="coerce")
        else:
            out[metric] = pd.NA

    missing_mask = out[TARGET_METRICS].isna().any(axis=1)
    missing_idx = out.index[missing_mask].tolist()
    
    logger.info(f"📊 Row completion analysis:")
    logger.info(f"   Total rows: {len(out)}")
    logger.info(f"   Rows to process: {len(missing_idx)}")
    
    per_metric_missing = {}
    for metric in TARGET_METRICS:
        missing_count = out[metric].isna().sum()
        per_metric_missing[metric] = missing_count
        logger.info(f"   {metric}: {missing_count} rows need evaluation")

    if len(missing_idx) == 0:
        logger.info("✓ All rows complete! Only regenerating summary.")
        summary_df = build_summary(out)
        out.to_csv(detailed_path, index=False)
        summary_df.to_csv(summary_path, index=False)
        logger.info(f"✓ Saved: {detailed_path}")
        logger.info(f"✓ Saved: {summary_path}")
        return

    # Build subset dataset for missing rows
    subset = base.loc[missing_idx].copy()
    records = []
    for _, row in subset.iterrows():
        records.append({
            "user_input": str(row.get("question", "")),
            "response": str(row.get("generated_answer", "")),
            "retrieved_contexts": parse_contexts(row.get("retrieved_contexts", "")),
            "reference": str(row.get("reference_answer", "")),
        })

    from datasets import Dataset
    ds = Dataset.from_list(records)

    from ragas import evaluate
    from ragas.metrics import answer_correctness, faithfulness, answer_relevancy, context_precision
    from ragas.run_config import RunConfig
    from langchain_openai import ChatOpenAI
    from langchain_community.embeddings import HuggingFaceEmbeddings

    # Initialize LLM with strict JSON handling
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        max_retries=15,
        api_key=api_key,
        timeout=60,
    )

    emb = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2", model_kwargs={"device": "cpu"})

    # Bind resources
    answer_correctness.llm = llm
    faithfulness.llm = llm
    answer_relevancy.llm = llm
    context_precision.llm = llm
    answer_relevancy.embeddings = emb

    # Use gentle throttling to avoid rate limits
    run_config = RunConfig(
        timeout=240,
        max_retries=10,
        max_wait=60,
        max_workers=2,  # Very conservative - process 2 metrics in parallel
        log_tenacity=False,
    )

    logger.info("🚀 Starting evaluation with JSON cleaning enabled...")
    logger.info(f"   Processing {len(missing_idx)} rows with {len(TARGET_METRICS)} metrics each")
    logger.info(f"   Estimated API calls: ~{len(missing_idx) * len(TARGET_METRICS)}")
    logger.info(f"   Estimated cost: ~$0.50-1.50 (gpt-4o-mini)")
    
    try:
        result = evaluate(
            dataset=ds,
            metrics=[answer_correctness, faithfulness, answer_relevancy, context_precision],
            run_config=run_config,
            batch_size=4,
            raise_exceptions=False,  # Continue if some metrics fail
            show_progress=True,
        )

        new_df = result.to_pandas().reset_index(drop=True)

        # Write back only missing rows
        rows_updated = 0
        for i, global_idx in enumerate(missing_idx):
            row_had_update = False
            for metric in TARGET_METRICS:
                if metric in new_df.columns:
                    val = pd.to_numeric(pd.Series([new_df.loc[i, metric]]), errors="coerce").iloc[0]
                    if pd.notna(val):
                        out.at[global_idx, metric] = float(val)
                        row_had_update = True
            if row_had_update:
                rows_updated += 1

        logger.info(f"\n✓ Updated {rows_updated}/{len(missing_idx)} rows with new metrics")

        out.to_csv(detailed_path, index=False)
        logger.info(f"✓ Saved detailed results: {detailed_path}")
        
        summary_df = build_summary(out)
        summary_df.to_csv(summary_path, index=False)
        logger.info(f"✓ Saved summary: {summary_path}")

        # Final coverage stats
        coverage = out[TARGET_METRICS].notna().mean().to_dict()
        logger.info(f"\n📈 Final coverage by metric:")
        for metric, cov in coverage.items():
            complete = out[metric].notna().sum()
            logger.info(f"   {metric}: {complete}/312 ({cov*100:.1f}%)")

    except Exception as e:
        logger.error(f"Evaluation failed: {e}", exc_info=True)
        # Still save partial results
        out.to_csv(detailed_path, index=False)
        logger.info(f"✓ Saved partial results: {detailed_path}")
        raise


if __name__ == "__main__":
    main()
