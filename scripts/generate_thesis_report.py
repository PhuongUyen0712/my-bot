#!/usr/bin/env python3
"""
Generate comprehensive report and visualizations for thesis
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Set style for better visualizations
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

def generate_report():
    """Generate comprehensive report and visualizations"""
    
    # Paths
    results_csv = Path("results/experiments/all_experiments_results.csv")
    ragas_detailed_csv = Path("results/experiments/ragas_scores_detailed.csv")
    ragas_summary_csv = Path("results/experiments/ragas_scores_summary.csv")
    report_dir = Path("results/experiments/report")
    report_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info("📂 Loading data...")
    
    # Check files exist
    if not results_csv.exists():
        logger.error(f"❌ Results file not found: {results_csv}")
        return False
    
    if not ragas_detailed_csv.exists():
        logger.error(f"❌ RAGAS detailed results not found: {ragas_detailed_csv}")
        logger.info("ℹ️  Make sure RAGAS evaluation has completed")
        return False
    
    # Load data
    results_df = pd.read_csv(results_csv)
    ragas_df = pd.read_csv(ragas_detailed_csv)
    ragas_summary = pd.read_csv(ragas_summary_csv, index_col=0)
    
    logger.info(f"✅ Loaded {len(results_df)} experiment results")
    logger.info(f"✅ Loaded {len(ragas_df)} RAGAS evaluations")
    
    # Merge results with RAGAS scores
    merged_df = results_df.merge(ragas_df, left_index=True, right_index=True, how='left')
    
    logger.info("📊 Generating visualizations...")
    
    # 1. RAGAS Metrics Comparison by Experiment
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    fig.suptitle('RAGAS Metrics Comparison by Experiment', fontsize=16, fontweight='bold')
    
    metrics = ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall', 'answer_similarity']
    
    for idx, metric in enumerate(metrics):
        ax = axes[idx // 3, idx % 3]
        
        # Prepare data
        metric_data = []
        experiments = []
        for exp in merged_df['experiment'].unique():
            exp_data = merged_df[merged_df['experiment'] == exp][metric]
            metric_data.extend(exp_data)
            experiments.extend([exp] * len(exp_data))
        
        plot_df = pd.DataFrame({
            'Experiment': experiments,
            'Score': metric_data
        })
        
        # Boxplot
        sns.boxplot(data=plot_df, x='Experiment', y='Score', ax=ax)
        ax.set_title(metric.replace('_', ' ').title())
        ax.set_ylabel('Score')
        ax.set_ylim(-0.1, 1.1)
        ax.grid(True, alpha=0.3)
    
    # Remove extra subplot
    fig.delaxes(axes[1, 2])
    
    plt.tight_layout()
    plt.savefig(report_dir / "01_ragas_metrics_comparison.png", dpi=300, bbox_inches='tight')
    logger.info("✅ Saved: 01_ragas_metrics_comparison.png")
    plt.close()
    
    # 2. Mean Metrics Bar Chart
    fig, ax = plt.subplots(figsize=(12, 6))
    
    mean_metrics = {}
    for exp in merged_df['experiment'].unique():
        exp_data = merged_df[merged_df['experiment'] == exp]
        mean_metrics[exp] = [
            exp_data['faithfulness'].mean(),
            exp_data['answer_relevancy'].mean(),
            exp_data['context_precision'].mean(),
            exp_data['context_recall'].mean(),
            exp_data['answer_similarity'].mean(),
        ]
    
    x = np.arange(len(metrics))
    width = 0.25
    
    for idx, (exp, scores) in enumerate(mean_metrics.items()):
        ax.bar(x + idx * width, scores, width, label=exp)
    
    ax.set_ylabel('Mean Score', fontsize=12)
    ax.set_title('Average RAGAS Scores by Experiment', fontsize=14, fontweight='bold')
    ax.set_xticks(x + width)
    ax.set_xticklabels([m.replace('_', '\n') for m in metrics])
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')
    ax.set_ylim(0, 1)
    
    plt.tight_layout()
    plt.savefig(report_dir / "02_mean_metrics_per_experiment.png", dpi=300, bbox_inches='tight')
    logger.info("✅ Saved: 02_mean_metrics_per_experiment.png")
    plt.close()
    
    # 3. Experiment Performance Distribution
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    fig.suptitle('Experiment Performance Comparison', fontsize=16, fontweight='bold')
    
    for idx, exp in enumerate(sorted(merged_df['experiment'].unique())):
        ax = axes[idx]
        exp_data = merged_df[merged_df['experiment'] == exp]
        
        # Calculate average score across all metrics
        exp_data_copy = exp_data[metrics].copy()
        avg_scores = exp_data_copy.mean(axis=1)
        
        ax.hist(avg_scores, bins=20, alpha=0.7, edgecolor='black')
        ax.set_title(exp)
        ax.set_xlabel('Average Score')
        ax.set_ylabel('Frequency')
        ax.grid(True, alpha=0.3, axis='y')
        ax.set_xlim(0, 1)
        
        # Add statistics
        mean_val = avg_scores.mean()
        std_val = avg_scores.std()
        ax.axvline(mean_val, color='red', linestyle='--', linewidth=2, label=f'μ={mean_val:.3f}')
        ax.legend()
    
    plt.tight_layout()
    plt.savefig(report_dir / "03_experiment_distributions.png", dpi=300, bbox_inches='tight')
    logger.info("✅ Saved: 03_experiment_distributions.png")
    plt.close()
    
    # 4. Detailed Metrics Table (CSV)
    summary_table = ragas_summary.round(4)
    summary_table.to_csv(report_dir / "04_metrics_summary_table.csv")
    logger.info("✅ Saved: 04_metrics_summary_table.csv")
    
    # 5. Generate Summary Statistics
    summary_stats = []
    
    for exp in sorted(merged_df['experiment'].unique()):
        exp_data = merged_df[merged_df['experiment'] == exp]
        
        row = {
            'Experiment': exp,
            'Samples': len(exp_data),
        }
        
        for metric in metrics:
            metric_scores = exp_data[metric]
            row[f'{metric}_mean'] = metric_scores.mean()
            row[f'{metric}_std'] = metric_scores.std()
            row[f'{metric}_min'] = metric_scores.min()
            row[f'{metric}_max'] = metric_scores.max()
        
        summary_stats.append(row)
    
    summary_stats_df = pd.DataFrame(summary_stats)
    summary_stats_df.to_csv(report_dir / "05_comprehensive_statistics.csv", index=False)
    logger.info("✅ Saved: 05_comprehensive_statistics.csv")
    
    # 6. Generate Text Report
    report_text = []
    report_text.append("=" * 80)
    report_text.append("THESIS EVALUATION REPORT - Vision-Enhanced RAG Pipeline")
    report_text.append("=" * 80)
    report_text.append("")
    
    report_text.append("EXECUTIVE SUMMARY")
    report_text.append("-" * 80)
    report_text.append(f"Total Samples Evaluated: {len(merged_df)}")
    report_text.append(f"Evaluation Date: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_text.append("")
    
    report_text.append("EXPERIMENTS EVALUATED:")
    for exp in sorted(merged_df['experiment'].unique()):
        exp_count = len(merged_df[merged_df['experiment'] == exp])
        report_text.append(f"  - {exp}: {exp_count} samples")
    report_text.append("")
    
    report_text.append("METRICS EVALUATED:")
    for metric in metrics:
        report_text.append(f"  - {metric.replace('_', ' ').title()}")
    report_text.append("")
    
    report_text.append("DETAILED RESULTS BY EXPERIMENT")
    report_text.append("-" * 80)
    
    for exp in sorted(merged_df['experiment'].unique()):
        exp_data = merged_df[merged_df['experiment'] == exp]
        report_text.append(f"\n{exp.upper()}")
        report_text.append("~" * 80)
        
        for metric in metrics:
            vals = exp_data[metric].dropna()
            if len(vals) > 0:
                report_text.append(f"\n{metric.replace('_', ' ').title()}:")
                report_text.append(f"  Mean:   {vals.mean():.4f}")
                report_text.append(f"  Median: {vals.median():.4f}")
                report_text.append(f"  Std:    {vals.std():.4f}")
                report_text.append(f"  Min:    {vals.min():.4f}")
                report_text.append(f"  Max:    {vals.max():.4f}")
        
        report_text.append("")
    
    report_text.append("\n" + "=" * 80)
    report_text.append("INTERPRETATION GUIDE")
    report_text.append("=" * 80)
    report_text.append("""
Faithfulness (0-1):
  - Measures whether generated answers are factually consistent with context
  - Higher is better. Target: > 0.7

Answer Relevancy (0-1):
  - Measures whether generated answer addresses the user question
  - Higher is better. Target: > 0.7

Context Precision (0-1):
  - Measures proportion of retrieved context items that are relevant
  - Higher is better. Target: > 0.6

Context Recall (0-1):
  - Measures proportion of relevant information retrieved
  - Higher is better. Target: > 0.6

Answer Similarity (0-1):
  - Measures semantic similarity between generated and reference answer
  - Higher is better. Target: > 0.6
""")
    
    report_text.append("\nCONCLUSION")
    report_text.append("-" * 80)
    
    # Add comparison
    exp_means = {}
    for exp in sorted(merged_df['experiment'].unique()):
        exp_data = merged_df[merged_df['experiment'] == exp]
        overall_mean = exp_data[metrics].mean(axis=1).mean()
        exp_means[exp] = overall_mean
    
    best_exp = max(exp_means, key=exp_means.get)
    report_text.append(f"\nBest Performing: {best_exp}")
    report_text.append("\nMetrics Summary:")
    for exp, mean_score in sorted(exp_means.items(), key=lambda x: x[1], reverse=True):
        report_text.append(f"  {exp}: {mean_score:.4f} (avg across all metrics)")
    
    report_text.append("\n" + "=" * 80)
    
    # Save report
    report_path = report_dir / "06_THESIS_REPORT.txt"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report_text))
    
    logger.info(f"✅ Saved: 06_THESIS_REPORT.txt")
    
    # Print console summary
    print("\n" + "=" * 80)
    print("📊 REPORT GENERATION COMPLETE!")
    print("=" * 80)
    print(f"📂 All files saved to: {report_dir.absolute()}")
    print("\nGenerated Files:")
    print("  1. 01_ragas_metrics_comparison.png - Boxplot comparison")
    print("  2. 02_mean_metrics_per_experiment.png - Bar chart comparison")
    print("  3. 03_experiment_distributions.png - Distribution analysis")
    print("  4. 04_metrics_summary_table.csv - Summary statistics")
    print("  5. 05_comprehensive_statistics.csv - Detailed statistics")
    print("  6. 06_THESIS_REPORT.txt - Full text report")
    print("=" * 80 + "\n")
    
    return True

if __name__ == "__main__":
    logger.info("🚀 Starting Report Generation...")
    success = generate_report()
    if success:
        logger.info("✅ Report generation complete!")
    else:
        logger.error("❌ Report generation failed!")
