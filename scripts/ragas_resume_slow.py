#!/usr/bin/env python3
import os
import pandas as pd
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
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


def build_summary(df_out: pd.DataFrame) -> pd.DataFrame:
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
        logger.info(f"Loaded existing detailed file with {len(existing)} rows")
    else:
        existing = pd.DataFrame(index=base.index)
        logger.info("No existing detailed file found; starting fresh")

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
    logger.info(f"Rows needing backfill: {len(missing_idx)} / {len(out)}")

    if len(missing_idx) == 0:
        logger.info("No missing rows; only regenerating summary.")
        summary_df = build_summary(out)
        out.to_csv(detailed_path, index=False)
        summary_df.to_csv(summary_path, index=False)
        logger.info("Done.")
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

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        max_retries=12,
        api_key=api_key,
    )

    emb = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2", model_kwargs={"device": "cpu"})

    # Bind resources
    answer_correctness.llm = llm
    faithfulness.llm = llm
    answer_relevancy.llm = llm
    context_precision.llm = llm
    answer_relevancy.embeddings = emb

    run_config = RunConfig(
        timeout=240,
        max_retries=15,
        max_wait=90,
        max_workers=2,
        log_tenacity=False,
    )

    logger.info("Starting slow/resume evaluation to avoid 429...")
    result = evaluate(
        dataset=ds,
        metrics=[answer_correctness, faithfulness, answer_relevancy, context_precision],
        run_config=run_config,
        batch_size=4,
        raise_exceptions=False,
        show_progress=True,
    )

    new_df = result.to_pandas().reset_index(drop=True)

    # write back only missing rows
    for i, global_idx in enumerate(missing_idx):
        for metric in TARGET_METRICS:
            if metric in new_df.columns:
                val = pd.to_numeric(pd.Series([new_df.loc[i, metric]]), errors="coerce").iloc[0]
                if pd.notna(val):
                    out.at[global_idx, metric] = float(val)

    out.to_csv(detailed_path, index=False)
    summary_df = build_summary(out)
    summary_df.to_csv(summary_path, index=False)

    coverage = out[TARGET_METRICS].notna().mean().to_dict()
    logger.info(f"Coverage after backfill: {coverage}")
    logger.info(f"Saved: {detailed_path}")
    logger.info(f"Saved: {summary_path}")


if __name__ == "__main__":
    main()
