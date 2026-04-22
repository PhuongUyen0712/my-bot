"""
Generate Comprehensive Experiment Report with Visualizations

This script generates detailed visualizations and reports for the thesis:
- Bar charts comparing all experiments
- Ablation study analysis
- Retrieval quality metrics
- Time/performance analysis
- Statistical significance tests

Author: Master's Thesis Candidate
Date: 2026-03-03
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# Set style for publication-quality plots
plt.style.use('seaborn-v0_8-paper')
sns.set_palette("husl")
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9


def load_data(experiments_path: str, ragas_path: str):
    """Load experiment results and RAGAS scores"""
    df_exp = pd.read_csv(experiments_path, encoding="utf-8-sig")
    
    try:
        df_ragas = pd.read_csv(ragas_path, encoding="utf-8-sig")
    except:
        print("⚠️  RAGAS scores not found, skipping RAGAS visualizations")
        df_ragas = None
    
    return df_exp, df_ragas


def categorize_experiments(exp_name: str) -> str:
    """Categorize experiment by type"""
    if "baseline" in exp_name:
        return "Baseline"
    elif "proposed" in exp_name:
        return "Proposed"
    elif "ablation" in exp_name:
        return "Ablation"
    elif "variant" in exp_name:
        return "Variant"
    else:
        return "Other"


def plot_ragas_comparison(df_ragas: pd.DataFrame, out_dir: Path):
    """Plot RAGAS metrics comparison across experiments"""
    if df_ragas is None or df_ragas.empty:
        return
    
    # Get metric columns
    metric_cols = [col for col in df_ragas.columns 
                   if col not in ["experiment", "id", "question", "answer", "contexts", "ground_truth"]]
    
    if not metric_cols:
        return
    
    # Group by experiment and calculate means
    summary = df_ragas.groupby("experiment")[metric_cols].mean()
    
    # Sort experiments: baselines first, then proposed, then ablations
    def sort_key(exp):
        if "baseline_llm" in exp:
            return (0, exp)
        elif "baseline_rag" in exp:
            return (1, exp)
        elif "proposed" in exp:
            return (2, exp)
        elif "ablation" in exp:
            return (3, exp)
        else:
            return (4, exp)
    
    summary = summary.loc[sorted(summary.index, key=sort_key)]
    
    # Plot grouped bar chart
    fig, ax = plt.subplots(figsize=(14, 8))
    
    x = np.arange(len(summary))
    width = 0.12
    multiplier = 0
    
    for metric in metric_cols:
        offset = width * multiplier
        ax.bar(x + offset, summary[metric], width, label=metric)
        multiplier += 1
    
    ax.set_xlabel('Experiment')
    ax.set_ylabel('Score')
    ax.set_title('RAGAS Metrics Comparison Across All Experiments', fontsize=14, fontweight='bold')
    ax.set_xticks(x + width * (len(metric_cols) - 1) / 2)
    ax.set_xticklabels(summary.index, rotation=45, ha='right')
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    ax.grid(axis='y', alpha=0.3)
    ax.set_ylim(0, 1.0)
    
    plt.tight_layout()
    plt.savefig(out_dir / "ragas_comparison_all.png", bbox_inches='tight')
    plt.close()
    
    print(f"✅ Generated: ragas_comparison_all.png")


def plot_baseline_comparison(df_ragas: pd.DataFrame, out_dir: Path):
    """Plot focused comparison of baselines vs proposed"""
    if df_ragas is None or df_ragas.empty:
        return
    
    baselines = ["baseline_llm_only", "baseline_rag_text_only", "proposed_full"]
    
    df_subset = df_ragas[df_ragas["experiment"].isin(baselines)]
    
    if df_subset.empty:
        return
    
    metric_cols = [col for col in df_subset.columns 
                   if col not in ["experiment", "id", "question", "answer", "contexts", "ground_truth"]]
    
    summary = df_subset.groupby("experiment")[metric_cols].mean()
    summary = summary.loc[[exp for exp in baselines if exp in summary.index]]
    
    # Create grouped bar chart
    fig, ax = plt.subplots(figsize=(12, 6))
    
    x = np.arange(len(summary))
    width = 0.12
    multiplier = 0
    
    for metric in metric_cols:
        offset = width * multiplier
        rects = ax.bar(x + offset, summary[metric], width, label=metric)
        
        # Add value labels on bars
        for rect in rects:
            height = rect.get_height()
            ax.text(rect.get_x() + rect.get_width()/2., height,
                   f'{height:.3f}',
                   ha='center', va='bottom', fontsize=8)
        
        multiplier += 1
    
    ax.set_xlabel('Configuration', fontweight='bold')
    ax.set_ylabel('Score', fontweight='bold')
    ax.set_title('Baseline vs Proposed: RAGAS Metrics', fontsize=14, fontweight='bold')
    ax.set_xticks(x + width * (len(metric_cols) - 1) / 2)
    ax.set_xticklabels(["LLM Only", "RAG Text-Only", "Proposed (Full)"], fontsize=11)
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    ax.grid(axis='y', alpha=0.3)
    ax.set_ylim(0, 1.0)
    
    plt.tight_layout()
    plt.savefig(out_dir / "baseline_vs_proposed.png", bbox_inches='tight')
    plt.close()
    
    print(f"✅ Generated: baseline_vs_proposed.png")


def plot_ablation_analysis(df_ragas: pd.DataFrame, out_dir: Path):
    """Plot ablation study results"""
    if df_ragas is None or df_ragas.empty:
        return
    
    # Get proposed and ablation experiments
    ablation_exps = ["proposed_full"] + [exp for exp in df_ragas["experiment"].unique() if "ablation" in exp]
    
    df_subset = df_ragas[df_ragas["experiment"].isin(ablation_exps)]
    
    if df_subset.empty:
        return
    
    metric_cols = [col for col in df_subset.columns 
                   if col not in ["experiment", "id", "question", "answer", "contexts", "ground_truth"]]
    
    # Calculate mean scores
    summary = df_subset.groupby("experiment")[metric_cols].mean()
    
    # Sort with proposed first
    if "proposed_full" in summary.index:
        order = ["proposed_full"] + [exp for exp in summary.index if exp != "proposed_full"]
        summary = summary.loc[order]
    
    # Create heatmap
    fig, ax = plt.subplots(figsize=(10, 8))
    
    sns.heatmap(summary.T, annot=True, fmt=".3f", cmap="RdYlGn", 
                vmin=0, vmax=1, cbar_kws={"label": "Score"},
                linewidths=0.5, ax=ax)
    
    ax.set_xlabel('Experiment', fontweight='bold')
    ax.set_ylabel('RAGAS Metric', fontweight='bold')
    ax.set_title('Ablation Study: Impact of Removing Components', fontsize=14, fontweight='bold')
    
    # Improve x-axis labels
    labels = []
    for exp in summary.index:
        if exp == "proposed_full":
            labels.append("Full Pipeline")
        else:
            labels.append(exp.replace("ablation_", "w/o ").replace("_", " ").title())
    ax.set_xticklabels(labels, rotation=45, ha='right')
    
    plt.tight_layout()
    plt.savefig(out_dir / "ablation_heatmap.png", bbox_inches='tight')
    plt.close()
    
    print(f"✅ Generated: ablation_heatmap.png")


def plot_ablation_delta(df_ragas: pd.DataFrame, out_dir: Path):
    """Plot delta (change) from full pipeline for each ablation"""
    if df_ragas is None or df_ragas.empty:
        return
    
    if "proposed_full" not in df_ragas["experiment"].unique():
        return
    
    ablation_exps = [exp for exp in df_ragas["experiment"].unique() if "ablation" in exp]
    
    if not ablation_exps:
        return
    
    metric_cols = [col for col in df_ragas.columns 
                   if col not in ["experiment", "id", "question", "answer", "contexts", "ground_truth"]]
    
    # Get proposed baseline
    proposed_scores = df_ragas[df_ragas["experiment"] == "proposed_full"][metric_cols].mean()
    
    # Calculate deltas
    deltas = []
    for exp in ablation_exps:
        exp_scores = df_ragas[df_ragas["experiment"] == exp][metric_cols].mean()
        delta = exp_scores - proposed_scores
        deltas.append({"experiment": exp, **delta.to_dict()})
    
    df_deltas = pd.DataFrame(deltas).set_index("experiment")
    
    # Plot
    fig, ax = plt.subplots(figsize=(12, 6))
    
    df_deltas.T.plot(kind='bar', ax=ax)
    
    ax.set_xlabel('RAGAS Metric', fontweight='bold')
    ax.set_ylabel('Score Change from Full Pipeline', fontweight='bold')
    ax.set_title('Ablation Study: Impact on Performance (Δ from Full Pipeline)', 
                 fontsize=14, fontweight='bold')
    ax.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
    ax.grid(axis='y', alpha=0.3)
    ax.legend(title='Removed Component', bbox_to_anchor=(1.05, 1), loc='upper left')
    
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(out_dir / "ablation_delta.png", bbox_inches='tight')
    plt.close()
    
    print(f"✅ Generated: ablation_delta.png")


def plot_retrieval_quality(df_exp: pd.DataFrame, out_dir: Path):
    """Plot retrieval quality metrics"""
    
    # Parse top chunk scores
    def parse_scores(scores_str):
        try:
            scores = json.loads(scores_str) if isinstance(scores_str, str) else scores_str
            return scores if isinstance(scores, list) else []
        except:
            return []
    
    df_exp["chunk_scores"] = df_exp["top_chunk_scores"].apply(parse_scores)
    df_exp["avg_top_score"] = df_exp["chunk_scores"].apply(lambda x: np.mean(x) if x else 0)
    df_exp["max_score"] = df_exp["chunk_scores"].apply(lambda x: max(x) if x else 0)
    
    # Group by experiment
    retrieval_stats = df_exp.groupby("experiment").agg({
        "num_chunks_retrieved": "mean",
        "avg_top_score": "mean",
        "max_score": "mean",
    }).round(4)
    
    # Plot
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    
    # Num chunks
    retrieval_stats["num_chunks_retrieved"].plot(kind='barh', ax=axes[0], color='skyblue')
    axes[0].set_xlabel('Average Number of Chunks')
    axes[0].set_title('Retrieved Chunks per Query')
    axes[0].grid(axis='x', alpha=0.3)
    
    # Avg top score
    retrieval_stats["avg_top_score"].plot(kind='barh', ax=axes[1], color='lightcoral')
    axes[1].set_xlabel('Average Score')
    axes[1].set_title('Average Top-5 Chunk Score')
    axes[1].grid(axis='x', alpha=0.3)
    
    # Max score
    retrieval_stats["max_score"].plot(kind='barh', ax=axes[2], color='lightgreen')
    axes[2].set_xlabel('Max Score')
    axes[2].set_title('Max Chunk Score')
    axes[2].grid(axis='x', alpha=0.3)
    
    plt.suptitle('Retrieval Quality Analysis', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(out_dir / "retrieval_quality.png", bbox_inches='tight')
    plt.close()
    
    print(f"✅ Generated: retrieval_quality.png")


def plot_performance_time(df_exp: pd.DataFrame, out_dir: Path):
    """Plot time performance comparison"""
    
    time_stats = df_exp.groupby("experiment")["elapsed_time"].agg(["mean", "std"]).round(3)
    time_stats = time_stats.sort_values("mean")
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    x = np.arange(len(time_stats))
    ax.barh(x, time_stats["mean"], xerr=time_stats["std"], 
            color='steelblue', alpha=0.7, capsize=5)
    
    ax.set_yticks(x)
    ax.set_yticklabels(time_stats.index, fontsize=9)
    ax.set_xlabel('Time (seconds)', fontweight='bold')
    ax.set_title('Average Query Processing Time by Experiment', fontsize=14, fontweight='bold')
    ax.grid(axis='x', alpha=0.3)
    
    # Add value labels
    for i, (mean_val, std_val) in enumerate(zip(time_stats["mean"], time_stats["std"])):
        ax.text(mean_val + std_val + 0.1, i, f'{mean_val:.2f}s', 
                va='center', fontsize=8)
    
    plt.tight_layout()
    plt.savefig(out_dir / "performance_time.png", bbox_inches='tight')
    plt.close()
    
    print(f"✅ Generated: performance_time.png")


def plot_hybrid_alpha_analysis(df_ragas: pd.DataFrame, out_dir: Path):
    """Analyze impact of different hybrid alpha values"""
    if df_ragas is None or df_ragas.empty:
        return
    
    # Get variant experiments with different alphas
    alpha_exps = [exp for exp in df_ragas["experiment"].unique() 
                  if "variant_alpha" in exp or "dense_only" in exp or "bm25_only" in exp or "proposed_full" in exp]
    
    if len(alpha_exps) < 2:
        return
    
    df_subset = df_ragas[df_ragas["experiment"].isin(alpha_exps)]
    
    metric_cols = [col for col in df_subset.columns 
                   if col not in ["experiment", "id", "question", "answer", "contexts", "ground_truth"]]
    
    summary = df_subset.groupby("experiment")[metric_cols].mean()
    
    # Map experiments to alpha values
    alpha_map = {
        "variant_bm25_only": 0.0,
        "variant_alpha_0.3": 0.3,
        "proposed_full": 0.5,
        "variant_alpha_0.7": 0.7,
        "variant_dense_only": 1.0,
    }
    
    # Filter and sort by alpha
    summary_filtered = summary.loc[[exp for exp in alpha_map.keys() if exp in summary.index]]
    summary_filtered["alpha"] = [alpha_map[exp] for exp in summary_filtered.index]
    summary_filtered = summary_filtered.sort_values("alpha")
    
    # Plot
    fig, ax = plt.subplots(figsize=(10, 6))
    
    for metric in metric_cols:
        ax.plot(summary_filtered["alpha"], summary_filtered[metric], 
                marker='o', label=metric, linewidth=2, markersize=8)
    
    ax.set_xlabel('Hybrid Alpha (0=BM25 only, 1=Dense only)', fontweight='bold')
    ax.set_ylabel('Score', fontweight='bold')
    ax.set_title('Impact of Hybrid Retrieval Alpha Parameter', fontsize=14, fontweight='bold')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(0, 1.0)
    
    plt.tight_layout()
    plt.savefig(out_dir / "hybrid_alpha_analysis.png", bbox_inches='tight')
    plt.close()
    
    print(f"✅ Generated: hybrid_alpha_analysis.png")


def perform_statistical_tests(df_ragas: pd.DataFrame, out_dir: Path):
    """Perform statistical significance tests"""
    if df_ragas is None or df_ragas.empty:
        return
    
    report_lines = []
    report_lines.append("=" * 80)
    report_lines.append("STATISTICAL SIGNIFICANCE TESTS")
    report_lines.append("=" * 80)
    report_lines.append("")
    
    # Compare proposed vs baselines
    baselines = ["baseline_llm_only", "baseline_rag_text_only"]
    proposed = "proposed_full"
    
    if proposed not in df_ragas["experiment"].unique():
        return
    
    metric_cols = [col for col in df_ragas.columns 
                   if col not in ["experiment", "id", "question", "answer", "contexts", "ground_truth"]]
    
    for baseline in baselines:
        if baseline not in df_ragas["experiment"].unique():
            continue
        
        report_lines.append(f"\n### {proposed.upper()} vs {baseline.upper()}")
        report_lines.append("-" * 80)
        
        for metric in metric_cols:
            proposed_scores = df_ragas[df_ragas["experiment"] == proposed][metric].dropna()
            baseline_scores = df_ragas[df_ragas["experiment"] == baseline][metric].dropna()
            
            if len(proposed_scores) < 2 or len(baseline_scores) < 2:
                continue
            
            # Paired t-test
            t_stat, p_value = stats.ttest_rel(proposed_scores, baseline_scores)
            
            # Effect size (Cohen's d)
            mean_diff = proposed_scores.mean() - baseline_scores.mean()
            pooled_std = np.sqrt((proposed_scores.std()**2 + baseline_scores.std()**2) / 2)
            cohens_d = mean_diff / pooled_std if pooled_std > 0 else 0
            
            significance = "***" if p_value < 0.001 else "**" if p_value < 0.01 else "*" if p_value < 0.05 else "ns"
            
            report_lines.append(f"\n{metric}:")
            report_lines.append(f"  Proposed mean: {proposed_scores.mean():.4f} ± {proposed_scores.std():.4f}")
            report_lines.append(f"  Baseline mean: {baseline_scores.mean():.4f} ± {baseline_scores.std():.4f}")
            report_lines.append(f"  Difference: {mean_diff:.4f}")
            report_lines.append(f"  t-statistic: {t_stat:.4f}")
            report_lines.append(f"  p-value: {p_value:.6f} {significance}")
            report_lines.append(f"  Cohen's d: {cohens_d:.4f}")
        
        report_lines.append("")
    
    report_lines.append("\n" + "=" * 80)
    report_lines.append("Significance levels: *** p<0.001, ** p<0.01, * p<0.05, ns=not significant")
    report_lines.append("=" * 80)
    
    # Save report
    report_path = out_dir / "statistical_tests.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    
    print(f"✅ Generated: statistical_tests.txt")


def generate_summary_table(df_exp: pd.DataFrame, df_ragas: pd.DataFrame, out_dir: Path):
    """Generate comprehensive summary table"""
    
    # Compute experiment-level statistics
    summary_data = []
    
    experiments = df_exp["experiment"].unique()
    
    for exp in experiments:
        exp_data = df_exp[df_exp["experiment"] == exp]
        
        row = {
            "Experiment": exp,
            "Category": categorize_experiments(exp),
            "Num Samples": len(exp_data),
            "Avg Time (s)": exp_data["elapsed_time"].mean(),
            "Std Time (s)": exp_data["elapsed_time"].std(),
            "Avg Chunks": exp_data["num_chunks_retrieved"].mean(),
        }
        
        # Add RAGAS metrics if available
        if df_ragas is not None and not df_ragas.empty:
            exp_ragas = df_ragas[df_ragas["experiment"] == exp]
            
            metric_cols = [col for col in df_ragas.columns 
                          if col not in ["experiment", "id", "question", "answer", "contexts", "ground_truth"]]
            
            for metric in metric_cols:
                if metric in exp_ragas.columns:
                    row[f"{metric}_mean"] = exp_ragas[metric].mean()
                    row[f"{metric}_std"] = exp_ragas[metric].std()
        
        summary_data.append(row)
    
    df_summary = pd.DataFrame(summary_data)
    
    # Sort: baselines, proposed, ablations, variants
    def sort_key(row):
        cat = row["Category"]
        name = row["Experiment"]
        if cat == "Baseline":
            return (0, name)
        elif cat == "Proposed":
            return (1, name)
        elif cat == "Ablation":
            return (2, name)
        else:
            return (3, name)
    
    df_summary["_sort"] = df_summary.apply(sort_key, axis=1)
    df_summary = df_summary.sort_values("_sort").drop("_sort", axis=1)
    
    # Save
    summary_path = out_dir / "comprehensive_summary_table.csv"
    df_summary.to_csv(summary_path, index=False, encoding="utf-8-sig", float_format="%.4f")
    
    print(f"✅ Generated: comprehensive_summary_table.csv")
    
    return df_summary


def generate_markdown_report(df_summary: pd.DataFrame, out_dir: Path):
    """Generate markdown report for thesis"""
    
    md_lines = []
    
    md_lines.append("# Comprehensive Experiment Results")
    md_lines.append("")
    md_lines.append("## Summary Table")
    md_lines.append("")
    md_lines.append(df_summary.to_markdown(index=False))
    md_lines.append("")
    
    md_lines.append("## Key Findings")
    md_lines.append("")
    
    # Extract proposed
    proposed = df_summary[df_summary["Category"] == "Proposed"]
    if not proposed.empty:
        md_lines.append("### Proposed Pipeline Performance")
        md_lines.append("")
        for _, row in proposed.iterrows():
            md_lines.append(f"- **{row['Experiment']}**")
            md_lines.append(f"  - Processing time: {row['Avg Time (s)']:.3f}s ± {row['Std Time (s)']:.3f}s")
            md_lines.append(f"  - Chunks retrieved: {row['Avg Chunks']:.1f}")
            
            # Add RAGAS metrics if available
            ragas_cols = [col for col in row.index if "_mean" in col and "time" not in col.lower() and "chunk" not in col.lower()]
            if ragas_cols:
                md_lines.append(f"  - RAGAS Metrics:")
                for col in ragas_cols:
                    metric_name = col.replace("_mean", "")
                    std_col = f"{metric_name}_std"
                    if std_col in row.index:
                        md_lines.append(f"    - {metric_name}: {row[col]:.4f} ± {row[std_col]:.4f}")
            md_lines.append("")
    
    # Compare baselines
    baselines = df_summary[df_summary["Category"] == "Baseline"]
    if not baselines.empty:
        md_lines.append("### Baseline Comparisons")
        md_lines.append("")
        for _, row in baselines.iterrows():
            md_lines.append(f"- **{row['Experiment']}**: Processing time {row['Avg Time (s)']:.3f}s")
        md_lines.append("")
    
    # Save
    report_path = out_dir / "experiment_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    
    print(f"✅ Generated: experiment_report.md")


def main():
    ap = argparse.ArgumentParser(description="Generate comprehensive experiment report")
    ap.add_argument(
        "--experiments",
        default="results/experiments/all_experiments_results.csv",
        help="Experiment results CSV"
    )
    ap.add_argument(
        "--ragas",
        default="results/experiments/ragas_scores_detailed.csv",
        help="RAGAS scores CSV"
    )
    ap.add_argument(
        "--out_dir",
        default="results/experiments/visualizations",
        help="Output directory for visualizations"
    )
    args = ap.parse_args()
    
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("📊 GENERATING COMPREHENSIVE EXPERIMENT REPORT")
    print("=" * 80)
    
    # Load data
    print("\n📂 Loading data...")
    df_exp, df_ragas = load_data(args.experiments, args.ragas)
    print(f"   Experiments: {len(df_exp)} samples from {df_exp['experiment'].nunique()} experiments")
    
    if df_ragas is not None:
        print(f"   RAGAS scores: {len(df_ragas)} evaluations")
    
    # Generate visualizations
    print("\n🎨 Generating visualizations...")
    
    if df_ragas is not None:
        plot_ragas_comparison(df_ragas, out_dir)
        plot_baseline_comparison(df_ragas, out_dir)
        plot_ablation_analysis(df_ragas, out_dir)
        plot_ablation_delta(df_ragas, out_dir)
        plot_hybrid_alpha_analysis(df_ragas, out_dir)
        perform_statistical_tests(df_ragas, out_dir)
    
    plot_retrieval_quality(df_exp, out_dir)
    plot_performance_time(df_exp, out_dir)
    
    # Generate summary tables
    print("\n📋 Generating summary tables...")
    df_summary = generate_summary_table(df_exp, df_ragas, out_dir)
    generate_markdown_report(df_summary, out_dir)
    
    print("\n" + "=" * 80)
    print("✅ REPORT GENERATION COMPLETED!")
    print("=" * 80)
    print(f"\n📁 All outputs saved to: {out_dir}")
    print("\nGenerated files:")
    for file in sorted(out_dir.iterdir()):
        print(f"   - {file.name}")


if __name__ == "__main__":
    main()
