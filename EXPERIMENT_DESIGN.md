# Experiment Design Matrix - Master's Thesis
## Vision-Enhanced RAG for UI-based Question Answering

**Author:** Master's Thesis Candidate  
**Date:** March 3, 2026  
**Dataset:** gold_dataset_final.jsonl (104 samples)

---

## Pipeline Components Overview

The proposed pipeline consists of 7 key components:

1. **Vision Analysis**: Extract UI signals from screenshots using Gemini Vision
2. **Query Augmentation**: Enhance query with UI context (screen title, buttons, menus)
3. **Query Decomposition**: Break complex questions into sub-questions
4. **Hybrid Retrieval**: Combine Dense (semantic) + BM25 (keyword) retrieval
5. **Reranking**: Re-score retrieved chunks using CrossEncoder
6. **Visual Matching**: Boost scores for chunks with visually similar images (CLIP)
7. **Generation**: LLM generates final answer with Chain-of-Thought reasoning

---

## Main Comparison: Three Systems

### Configuration Matrix

| Component | LLM-only | RAG Text-only | Proposed (Full) |
|-----------|----------|---------------|-----------------|
| **1. Vision Analysis** | ✅ Enabled | ❌ Disabled | ✅ Enabled |
| **2. Query Augmentation** | ❌ N/A (no retrieval) | ❌ Disabled | ✅ Enabled |
| **3. Query Decomposition** | ❌ N/A (no retrieval) | ❌ Disabled | ✅ Enabled |
| **4. Hybrid Retrieval** | ❌ No retrieval | ✅ Enabled (α=0.5) | ✅ Enabled (α=0.5) |
| **5. Reranking** | ❌ N/A | ✅ Enabled | ✅ Enabled |
| **6. Visual Matching** | ❌ N/A | ❌ Disabled | ✅ Enabled |
| **7. Generation** | ✅ Direct prompting | ✅ CoT prompting | ✅ CoT prompting |
| **Context Source** | Vision only | Retrieved docs | Vision + Retrieved docs |
| **Prompting Style** | Direct | Chain-of-Thought | Chain-of-Thought |

### Detailed System Descriptions

#### System 1: LLM-only Baseline
```
User Question + Screenshot
    ↓
Vision Analysis (extract UI: buttons, menus, screen title)
    ↓
Direct Generation (no document retrieval)
    ↓
Answer
```

**Purpose:** Test if LLM can answer based solely on UI understanding without document knowledge.

**Configuration:**
- Uses: Vision Analysis, Direct Prompting
- Does NOT use: Retrieval, Reranking, Visual Matching
- Expected: Low accuracy for questions requiring document knowledge

#### System 2: RAG Text-only Baseline
```
User Question (no UI context)
    ↓
Hybrid Retrieval (Dense + BM25)
    ↓
CrossEncoder Reranking
    ↓
CoT Generation with retrieved context
    ↓
Answer
```

**Purpose:** Test traditional RAG without vision-based enhancements.

**Configuration:**
- Uses: Hybrid Retrieval (α=0.5), Reranking, CoT Prompting
- Does NOT use: Vision Analysis, Query Augmentation, Query Decomposition, Visual Matching
- Expected: Good for text-based questions, struggles with UI-specific context

#### System 3: Proposed (Full Pipeline)
```
User Question + Screenshot
    ↓
Vision Analysis → UISignal (screen, buttons, menus)
    ↓
Query Augmentation (add UI context to query)
    ↓
Query Decomposition (split complex → sub-questions)
    ↓
Hybrid Retrieval (Dense + BM25) for each sub-question
    ↓
CrossEncoder Reranking
    ↓
Visual Matching (CLIP similarity boost)
    ↓
CoT Generation with vision + retrieved context
    ↓
Answer
```

**Purpose:** Full proposed system leveraging all components.

**Configuration:**
- Uses: ALL components
- Expected: Best performance by combining vision understanding with document retrieval

---

## Ablation Study Matrix

### Purpose
Systematically remove each component to measure its individual contribution.

| Experiment Name | Vision | Query Aug. | Query Decomp. | Hybrid Retrieval | Reranking | Visual Match | Generation |
|----------------|--------|------------|---------------|------------------|-----------|--------------|------------|
| **proposed_full** | ✅ | ✅ | ✅ | ✅ (α=0.5) | ✅ | ✅ | CoT |
| **ablation_no_vision** | ❌ | ❌ | ✅ | ✅ (α=0.5) | ✅ | ❌ | CoT |
| **ablation_no_augmentation** | ✅ | ❌ | ✅ | ✅ (α=0.5) | ✅ | ✅ | CoT |
| **ablation_no_decomposition** | ✅ | ✅ | ❌ | ✅ (α=0.5) | ✅ | ✅ | CoT |
| **ablation_no_rerank** | ✅ | ✅ | ✅ | ✅ (α=0.5) | ❌ | ✅ | CoT |
| **ablation_no_visual_match** | ✅ | ✅ | ✅ | ✅ (α=0.5) | ✅ | ❌ | CoT |

### Expected Impact Analysis

1. **Removing Vision Analysis** (`ablation_no_vision`)
   - Expected: -15% to -25% performance drop
   - Reason: Loses UI context, cannot identify current screen/buttons
   - Impact: High (critical for UI-specific questions)

2. **Removing Query Augmentation** (`ablation_no_augmentation`)
   - Expected: -8% to -15% performance drop
   - Reason: Retrieval doesn't know about current UI state
   - Impact: Medium-High

3. **Removing Query Decomposition** (`ablation_no_decomposition`)
   - Expected: -5% to -10% performance drop
   - Reason: Complex questions not broken down, may miss sub-aspects
   - Impact: Medium

4. **Removing Reranking** (`ablation_no_rerank`)
   - Expected: -10% to -18% performance drop
   - Reason: Less accurate ranking of retrieved chunks
   - Impact: High

5. **Removing Visual Matching** (`ablation_no_visual_match`)
   - Expected: -3% to -8% performance drop
   - Reason: Cannot boost chunks with visually similar screenshots
   - Impact: Low-Medium

---

## Component Variant Study

### Hybrid Retrieval Alpha Parameter

Test different balance between Dense (semantic) and BM25 (keyword) retrieval.

| Experiment | Alpha (α) | Dense Weight | BM25 Weight | Description |
|------------|-----------|--------------|-------------|-------------|
| `variant_bm25_only` | 0.0 | 0% | 100% | Pure keyword matching |
| `variant_alpha_0.3` | 0.3 | 30% | 70% | Favor keywords |
| `proposed_full` | 0.5 | 50% | 50% | Balanced (proposed) |
| `variant_alpha_0.7` | 0.7 | 70% | 30% | Favor semantics |
| `variant_dense_only` | 1.0 | 100% | 0% | Pure semantic |

**Hypothesis:** α=0.5 provides optimal balance for UI documentation retrieval.

### Prompting Strategy

| Experiment | Prompting | Description |
|------------|-----------|-------------|
| `proposed_full` | Chain-of-Thought | Multi-step reasoning (proposed) |
| `variant_direct_prompting` | Direct | Single-step direct answer |

**Hypothesis:** CoT improves answer quality by encouraging step-by-step reasoning.

---

## Evaluation Metrics

### RAGAS Metrics (Primary)

1. **Context Precision** (0-1)
   - Measures: Relevance of retrieved context
   - Formula: Relevant contexts / Total retrieved contexts
   - Goal: > 0.80

2. **Context Recall** (0-1)
   - Measures: Coverage of necessary information
   - Formula: Retrieved relevant info / All relevant info
   - Goal: > 0.75

3. **Faithfulness** (0-1)
   - Measures: Factual consistency with context
   - Formula: Faithful statements / Total statements
   - Goal: > 0.85

4. **Answer Relevancy** (0-1)
   - Measures: How relevant answer is to question
   - Formula: Cosine similarity between answer and question embeddings
   - Goal: > 0.80

5. **Answer Similarity** (0-1)
   - Measures: Semantic similarity with reference answer
   - Formula: Embedding similarity (answer, reference)
   - Goal: > 0.70

6. **Answer Correctness** (0-1)
   - Measures: Overall correctness (similarity + accuracy)
   - Formula: Weighted combination of similarity and factuality
   - Goal: > 0.75

### Performance Metrics (Secondary)

1. **Query Processing Time** (seconds)
   - Measures: End-to-end latency
   - Goal: < 10 seconds per query

2. **Retrieval Quality**
   - Average chunk score
   - Number of chunks retrieved
   - Top-1 accuracy (best chunk relevance)

3. **Throughput**
   - Queries per minute
   - Total dataset processing time

---

## Statistical Analysis Plan

### Hypothesis Testing

**H1:** Proposed pipeline significantly outperforms LLM-only baseline
- Test: Paired t-test on all RAGAS metrics
- Significance level: α = 0.05
- Effect size: Cohen's d

**H2:** Proposed pipeline significantly outperforms RAG text-only baseline
- Test: Paired t-test on all RAGAS metrics
- Significance level: α = 0.05
- Effect size: Cohen's d

**H3:** Each component contributes positively to performance
- Test: One-way ANOVA across ablation variants
- Post-hoc: Tukey HSD for pairwise comparisons

### Visualization Plan

1. **Bar Charts**
   - RAGAS metrics comparison (Baselines vs Proposed)
   - Experiment-wise performance overview

2. **Heatmaps**
   - Ablation study results matrix
   - Component contribution analysis

3. **Line Plots**
   - Hybrid alpha parameter sweep
   - Performance vs time trade-off

4. **Box Plots**
   - Score distribution per experiment
   - Variance analysis

5. **Delta Charts**
   - Performance change from removing each component
   - Contribution ranking

---

## Expected Results Summary

### Baseline Comparison (Hypothesis)

| Metric | LLM-only | RAG Text-only | Proposed | Improvement |
|--------|----------|---------------|----------|-------------|
| Context Precision | N/A | 0.68 | **0.82** | +20.6% |
| Context Recall | N/A | 0.62 | **0.78** | +25.8% |
| Faithfulness | 0.45 | 0.75 | **0.88** | +17.3% |
| Answer Relevancy | 0.52 | 0.72 | **0.85** | +18.1% |
| Answer Similarity | 0.38 | 0.65 | **0.79** | +21.5% |
| Answer Correctness | 0.40 | 0.66 | **0.81** | +22.7% |
| Avg Time (s) | 2.5 | 6.2 | 8.5 | -27.1% |

### Component Contribution (Hypothesis)

| Component Removed | Expected Drop | Importance |
|-------------------|---------------|------------|
| Vision Analysis | -20% | ⭐⭐⭐⭐⭐ Critical |
| Reranking | -15% | ⭐⭐⭐⭐ High |
| Query Augmentation | -12% | ⭐⭐⭐⭐ High |
| Query Decomposition | -8% | ⭐⭐⭐ Medium |
| Visual Matching | -5% | ⭐⭐ Low-Medium |

---

## Implementation Details

### Dataset
- File: `gold_dataset_final.jsonl`
- Samples: 104 curated questions
- Each sample includes:
  - `id`: Unique identifier
  - `question`: User question
  - `screenshot_path`: Path to UI screenshot
  - `reference_answer`: Ground truth answer
  - `meta`: Metadata (source PDF, page, difficulty, tags)

### Scripts

1. **comprehensive_experiments.py**
   - Runs all experiment configurations
   - Output: `all_experiments_results.csv`

2. **run_ragas_evaluation.py**
   - Computes RAGAS metrics
   - Output: `ragas_scores_detailed.csv`, `ragas_scores_summary.csv`

3. **generate_experiment_report.py**
   - Creates visualizations and reports
   - Output: PNG charts, statistical tests, markdown report

4. **run_all_experiments.py**
   - Master orchestration script
   - Runs all steps end-to-end

### Execution

```bash
# Full experiment run (104 samples)
python scripts/run_all_experiments.py --yes

# Test run (5 samples)
python scripts/run_all_experiments.py --test --yes

# Skip experiments, only evaluate existing results
python scripts/run_all_experiments.py --skip_experiments --yes
```

---

## Output Structure

```
results/
├── experiments/
│   ├── all_experiments_results.csv          # Raw results
│   ├── all_experiments_results.jsonl       # Raw results (JSON)
│   ├── experiments_summary.csv              # Summary statistics
│   ├── ragas_scores_detailed.csv            # Detailed RAGAS scores
│   ├── ragas_scores_summary.csv             # Aggregated RAGAS
│   ├── ragas_report.txt                     # RAGAS analysis
│   └── visualizations/
│       ├── baseline_vs_proposed.png         # Main comparison
│       ├── ablation_heatmap.png             # Ablation matrix
│       ├── ablation_delta.png               # Component contribution
│       ├── ragas_comparison_all.png         # All experiments
│       ├── hybrid_alpha_analysis.png        # Alpha parameter
│       ├── retrieval_quality.png            # Retrieval metrics
│       ├── performance_time.png             # Time analysis
│       ├── statistical_tests.txt            # Significance tests
│       ├── comprehensive_summary_table.csv  # Full table
│       └── experiment_report.md             # Markdown report
├── dataset_statistics/
│   ├── dataset_stats.txt                    # Basic stats
│   ├── dataset_visualize.txt                # Distribution
│   ├── dataset_visualize_detailed.txt       # Detailed breakdown
│   ├── dedup_report.json                    # Deduplication
│   └── qualify_report.txt                   # Quality report
└── reports/
    └── THESIS_RESULTS_SUMMARY.md            # Overall summary
```

---

## Timeline

1. **Phase 1: Setup** (30 min)
   - Verify dataset (104 samples)
   - Check index files exist
   - Install dependencies

2. **Phase 2: Experiments** (3-4 hours)
   - Run 13 experiments × 104 samples
   - ~1-2 min per sample average
   - Total: 1,352 inferences

3. **Phase 3: RAGAS Evaluation** (2-3 hours)
   - Compute 6 metrics × 1,352 samples
   - Requires LLM API calls

4. **Phase 4: Visualization** (15 min)
   - Generate all charts
   - Create reports
   - Organize files

**Total Estimated Time:** 6-8 hours

---

## Key Insights for Thesis

### Research Questions Addressed

1. **RQ1:** Can vision analysis improve RAG for UI-based QA?
   - Compare: LLM-only vs RAG text-only vs Proposed
   - Metrics: All RAGAS scores

2. **RQ2:** Which components contribute most to performance?
   - Ablation study ranking
   - Delta analysis

3. **RQ3:** What is the optimal retrieval configuration?
   - Alpha parameter sweep
   - Dense vs BM25 analysis

### Contributions Demonstrated

1. **Vision-Enhanced Retrieval**
   - Query augmentation with UI signals
   - Visual matching using CLIP

2. **Multi-Stage Pipeline**
   - Query decomposition for complex questions
   - CrossEncoder reranking for quality

3. **Comprehensive Evaluation**
   - RAGAS metrics on domain-specific dataset
   - Statistical significance testing
   - Ablation study validation

---

## Notes for Thesis Writing

### Tables to Include

1. **Table 1:** System Configuration Matrix (3 systems)
2. **Table 2:** Ablation Study Matrix (6 variants)
3. **Table 3:** RAGAS Metrics Comparison (all experiments)
4. **Table 4:** Statistical Significance Tests (p-values, Cohen's d)
5. **Table 5:** Component Contribution Ranking

### Figures to Include

1. **Figure 1:** Pipeline Architecture Diagram
2. **Figure 2:** Baseline vs Proposed Bar Chart
3. **Figure 3:** Ablation Heatmap
4. **Figure 4:** Component Contribution Delta
5. **Figure 5:** Dataset Distribution
6. **Figure 6:** Hybrid Alpha Sensitivity
7. **Figure 7:** Example Input/Output

### Discussion Points

1. Vision analysis provides significant lift (+20%+)
2. Reranking essential for quality (not just ranking)
3. Visual matching helps but is not critical (nice-to-have)
4. Hybrid retrieval better than either dense or BM25 alone
5. Chain-of-Thought prompting improves answer structure

---

**End of Experiment Design Document**
