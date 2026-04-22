# Quick Reference: Experiment Configurations

## Three Main Systems for Baseline Comparison

### System 1: LLM-only
```python
# No retrieval, vision only
{
    "use_vision": True,
    "use_retrieval": False,
    "use_rerank": False,
    "use_visual_match": False,
    "prompting": "direct"
}
```

### System 2: RAG Text-only
```python
# Traditional RAG, no vision
{
    "use_vision": False,
    "use_retrieval": True,
    "hybrid_alpha": 0.5,
    "use_rerank": True,
    "use_visual_match": False,
    "prompting": "cot"
}
```

### System 3: Proposed (Full Pipeline)
```python
# All components enabled
{
    "use_vision": True,
    "use_query_augmentation": True,
    "use_query_decomposition": True,
    "use_retrieval": True,
    "hybrid_alpha": 0.5,
    "use_rerank": True,
    "use_visual_match": True,
    "prompting": "cot"
}
```

## Quick Comparison Table

| Feature | LLM-only | RAG Text-only | Proposed |
|---------|----------|---------------|----------|
| Vision Analysis | ✅ | ❌ | ✅ |
| Query Augmentation | ❌ | ❌ | ✅ |
| Query Decomposition | ❌ | ❌ | ✅ |
| Hybrid Retrieval | ❌ | ✅ | ✅ |
| Reranking | ❌ | ✅ | ✅ |
| Visual Matching | ❌ | ❌ | ✅ |
| Chain-of-Thought | ❌ | ✅ | ✅ |

## Ablation Studies (Remove one component at a time)

1. **ablation_no_vision**: Remove vision analysis
2. **ablation_no_augmentation**: Remove query augmentation  
3. **ablation_no_decomposition**: Remove query decomposition
4. **ablation_no_rerank**: Remove reranking
5. **ablation_no_visual_match**: Remove visual matching

## Variants (Test different configurations)

1. **variant_bm25_only**: Alpha = 0.0 (pure keyword)
2. **variant_alpha_0.3**: Alpha = 0.3 (more keyword)
3. **variant_alpha_0.7**: Alpha = 0.7 (more semantic)
4. **variant_dense_only**: Alpha = 1.0 (pure semantic)
5. **variant_direct_prompting**: Use direct instead of CoT

## Expected Rankings (hypothesis)

### Best to Worst (Overall)
1. Proposed (Full) - **Best**
2. RAG Text-only
3. Variant with alpha=0.7
4. Ablation without visual matching
5. Ablation without decomposition
6. Variant with alpha=0.3
7. Ablation without augmentation
8. Variant with BM25 only
9. Variant with dense only
10. Ablation without reranking
11. Ablation without vision
12. LLM-only - **Worst**

### Most Important Components (expected)
1. **Vision Analysis** - Critical (~20% improvement)
2. **Reranking** - High impact (~15% improvement)
3. **Query Augmentation** - High impact (~12% improvement)
4. **Hybrid Retrieval** - Essential (baseline)
5. **Query Decomposition** - Medium impact (~8% improvement)
6. **Visual Matching** - Low-Medium impact (~5% improvement)

## Run Commands

```bash
# Full run (104 samples, ~6-8 hours)
python scripts/run_all_experiments.py --yes

# Test run (5 samples, ~5 minutes)
python scripts/run_all_experiments.py --test --yes

# Only RAGAS evaluation
python scripts/run_ragas_evaluation.py

# Only visualization
python scripts/generate_experiment_report.py
```
