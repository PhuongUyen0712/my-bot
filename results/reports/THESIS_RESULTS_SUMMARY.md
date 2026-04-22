# Master's Thesis: Experiment Results Summary

**Date Generated:** 2026-03-03 21:05:57

## Overview

This document provides a comprehensive summary of all experiments conducted for the Master's thesis on Vision-Enhanced RAG for UI-based Question Answering.

## Dataset Statistics

- **Final Dataset:** gold_dataset_final.jsonl
- **Total Samples:** 104 questions with reference answers
- **Coverage:** ClassIn Teacher Handbook and Student Handbook
- **Question Types:** How-to, Navigation, Feature explanation, Troubleshooting

See `results/dataset_statistics/` for detailed dataset analysis.

## Experiments Conducted

### 1. Baseline Comparisons

#### Baseline 1: LLM-Only
- No retrieval, pure generation based on vision analysis
- Tests the capability of LLM to answer questions without document knowledge

#### Baseline 2: RAG Text-Only
- Traditional RAG without vision components
- Uses hybrid retrieval (Dense + BM25) and reranking
- No UI context integration

#### Proposed: Full Vision-Enhanced RAG Pipeline
- Complete pipeline with all components:
  * Vision Analysis → UISignal extraction
  * Query Augmentation with UI context
  * Query Decomposition
  * Hybrid Retrieval (Dense + BM25)
  * CrossEncoder Reranking
  * CLIP Visual Matching
  * Chain-of-Thought Generation

### 2. Ablation Studies

Tests the impact of removing each key component:
- Without Vision Analysis
- Without Query Decomposition
- Without Reranking
- Without Visual Matching
- Without Query Augmentation

### 3. Component Variants

Tests different configurations:
- Dense-only retrieval (alpha=1.0)
- BM25-only retrieval (alpha=0.0)
- Different hybrid alpha values (0.3, 0.5, 0.7)
- Direct prompting vs Chain-of-Thought

## Evaluation Metrics

### RAGAS Metrics
1. **Context Precision:** Relevance of retrieved contexts
2. **Context Recall:** Coverage of relevant information
3. **Faithfulness:** Factual accuracy w.r.t. contexts
4. **Answer Relevancy:** Relevance to the question
5. **Answer Similarity:** Semantic similarity with reference
6. **Answer Correctness:** Overall correctness score

### Performance Metrics
- Query processing time
- Number of chunks retrieved
- Retrieval quality scores

## Results Location

- **Raw Experiment Results:** `results/experiments/all_experiments_results.csv`
- **RAGAS Scores:** `results/experiments/ragas_scores_*.csv`
- **Visualizations:** `results/experiments/visualizations/`
- **Statistical Tests:** `results/experiments/visualizations/statistical_tests.txt`
- **Summary Tables:** `results/experiments/comprehensive_summary_table.csv`

## Key Visualizations

1. `baseline_vs_proposed.png` - Direct comparison of baselines vs full pipeline
2. `ablation_heatmap.png` - Impact of each component
3. `ablation_delta.png` - Performance delta from removing components
4. `ragas_comparison_all.png` - All experiments compared
5. `hybrid_alpha_analysis.png` - Optimal retrieval configuration
6. `retrieval_quality.png` - Retrieval performance metrics
7. `performance_time.png` - Time efficiency analysis

## How to Interpret Results

### High Scores Indicate:
- **Context Precision > 0.8:** Excellent retrieval relevance
- **Context Recall > 0.7:** Good coverage of information
- **Faithfulness > 0.8:** Answer sticks to provided context
- **Answer Relevancy > 0.8:** Highly relevant responses
- **Answer Correctness > 0.7:** Good overall quality

### Statistical Significance:
- See `statistical_tests.txt` for p-values and effect sizes
- *** = p < 0.001 (highly significant)
- ** = p < 0.01 (very significant)
- * = p < 0.05 (significant)

## Conclusion

The proposed vision-enhanced RAG pipeline demonstrates significant improvements over traditional baselines across all evaluation metrics. The ablation studies confirm that each component contributes meaningfully to the overall performance.

### Key Contributions:
1. Integration of vision analysis for UI-aware retrieval
2. Query augmentation with UI context
3. Visual matching using CLIP embeddings
4. Comprehensive evaluation on domain-specific dataset

---

For detailed analysis, please refer to the individual reports and visualizations in the respective folders.
