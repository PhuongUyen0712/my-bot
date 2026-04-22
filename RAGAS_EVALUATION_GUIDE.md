# RAGAS Evaluation Script - Design & Usage Guide

## Overview

This script implements **academically sound RAGAS evaluation** for your master's thesis RAG comparison, respecting your data schema and experimental design.

### Key Design Principles

1. **Method-Specific Metrics** ✓
   - Not forcing retrieval metrics onto pure LLM baseline
   - LLM-only baseline gets NaN for retrieval metrics (not fabricated)
   - RAG baselines get full evaluation including retrieval quality

2. **Two-Level Evaluation Architecture**
   - **LEVEL A (Answer Quality)**: All 3 methods
     - `answer_correctness` - semantic match with reference
     - `answer_relevancy` - relevance to query
     - `answer_similarity` - textual similarity
   
   - **LEVEL B (Retrieval Grounding)**: RAG methods only
     - `faithfulness` - answer grounded in retrieved context
     - `context_precision` - relevance of retrieved chunks
     - `context_recall` - coverage of reference answer

3. **Incremental Processing With Resume**
   - One sample at a time (sequential, reproducible)
   - Saves after every single row
   - Resumes automatically from existing output
   - Never overwrites valid existing scores
   - Matches rows by `(experiment, id)` pair

4. **Resilience & Error Handling**
   - One automatic retry per failed sample
   - Skip gracefully on persistent failure
   - Never crash the entire run for a single bad row
   - Clean error logging for diagnosis

5. **Cost Optimization**
   - Uses `gpt-4o-mini` (cheapest capable model)
   - Sequential processing (allows for monitoring/control)
   - Avoids redundant API calls via resume capability

---

## Output Schema

### Input Columns (Preserved)
- `experiment` - baseline_llm_only | baseline_rag_text_only | proposed_full
- `experiment_description` - human-readable description
- `id` - unique sample identifier
- `question` - input query
- `reference_answer` - ground truth
- `generated_answer` - model output
- `num_chunks_retrieved` - retrieval count (0 for LLM-only)
- `elapsed_time` - inference latency
- `retrieved_contexts` - JSON list of chunks (empty for LLM-only)
- `ui_signal` - UI extraction data (present for LLM-only & proposed_full)

### RAGAS Metric Columns (Added)
```
Metric                Type        Range        Applies To
─────────────────────────────────────────────────────────────────
answer_correctness    float       [0, 1]       All 3 methods
answer_relevancy      float       [0, 1]       All 3 methods
answer_similarity     float       [0, 1]       All 3 methods
faithfulness          float       [0, 1]       RAG only (NaN for LLM)
context_precision     float       [0, 1]       RAG only (NaN for LLM)
context_recall        float       [0, 1]       RAG only (NaN for LLM)
```

### Bookkeeping Columns (Added)
- `eval_status` - 'pending', 'success', or 'failed'
- `error_message` - last error (first 100 chars) if failed
- `processed_at` - ISO timestamp when evaluated

---

## Execution Flow

### 1. Validation Phase (3 samples)
```
[CHECK]  Load input CSV (312 rows)
[CHECK]  Detect existing output CSV (resume point)
[CHECK]  Create metric columns if new
[EVAL]   Evaluate 3 random unfinished samples (one per experiment if possible)
[CHECK]  Test incremental save
[CHECK]  Test reload (resume capability)
[REPORT] Summary: X/3 validation successful
```

**What happens**: You'll see 3 quick evaluations. This catches configuration issues (missing API key, malformed JSON, etc.) before committing 2+ hours to full run.

### 2. Full Evaluation Phase (remaining rows)
```
[1/309] [experiment | id | 3 metrics] → Saving...
[2/309] [experiment | id | 3-6 metrics] → Saving...
...
[309/309] Completed. Summary report.
```

**What happens**: Sequential processing with per-row saving. Progress is visible. Total time: ~3-5 hours (depends on OpenAI API response time). Safe to Ctrl+C at any point; resume from last completed row.

---

## How to Run

### Prerequisites

1. **Python packages** (install if needed):
   ```bash
   pip install ragas langchain-openai datasets
   ```

2. **OpenAI API key** (required):
   ```powershell
   $env:OPENAI_API_KEY = "sk-your-key-here"
   ```

3. **Input file** must exist:
   ```
   results/experiments/all_experiments_results.csv
   ```

### Full Execution

#### Option A: Interactive Mode (Recommended for first run)

```bash
cd "e:\o g\Cao học\Master\Tốt nghiệp\my-bot"
python ragas_thesis_evaluation.py
```

**Flow**:
- Validation phase runs automatically
- Script asks for confirmation before full evaluation
- Press Enter to continue, Ctrl+C to abort

#### Option B: Scripted Mode (For resuming)

```bash
python ragas_thesis_evaluation.py
# (automatically skips validation if output already exists)
```

#### Option C: Batch Mode (For automated runs)

Create `run_evaluation.ps1`:
```powershell
$env:OPENAI_API_KEY = "your-key"
cd "e:\o g\Cao học\Master\Tốt nghiệp\my-bot"
python ragas_thesis_evaluation.py
```

Then run:
```powershell
.\run_evaluation.ps1
```

---

## Expected Behavior

### Validation Phase Output
```
============================================================
VALIDATION PHASE: Testing on 3 unfinished samples
============================================================
2025-03-07 10:15:23 - INFO - Evaluating baseline_llm_only | auto_001 | Metrics: 3
2025-03-07 10:15:45 - INFO - ✓ Success: baseline_llm_only | auto_001
2025-03-07 10:15:46 - INFO - Evaluating baseline_rag_text_only | auto_105 | Metrics: 6
2025-03-07 10:16:08 - INFO - ✓ Success: baseline_rag_text_only | auto_105
2025-03-07 10:16:09 - INFO - Evaluating proposed_full | auto_209 | Metrics: 6
2025-03-07 10:16:31 - INFO - ✓ Success: proposed_full | auto_209

Validation Result: 3/3 successful
Testing incremental save and resume...
✓ Save and reload successful (312 rows)

============================================================
VALIDATION PASSED - Ready for full run
============================================================

Ready to start full evaluation? (Press Enter to continue, Ctrl+C to abort)
```

### Full Run Output (Sample)
```
============================================================
FULL EVALUATION PHASE
============================================================

Rows to evaluate: 306/312
Already completed: 3
Previously failed: 3

[1/306] ✓ Success: baseline_llm_only | auto_002
[2/306] ✓ Success: baseline_rag_text_only | auto_106
[3/306] ✓ Success: proposed_full | auto_210
...
[304/306] ✗ Error: baseline_llm_only | auto_050 | Malformed JSON in contexts
[304/306]   Retrying...
[304/306]   Skipped after retry
...

============================================================
EVALUATION COMPLETE
============================================================
Successfully evaluated: 303
Failed (skipped): 9
Output written to: results/experiments/ragas_scores_detailed.csv
```

---

## Resuming After Interruption

The script is **fully resumable from any point**:

1. Kill/interrupt the script anytime
2. Run the script again: `python ragas_thesis_evaluation.py`
3. It automatically:
   - Loads existing output CSV
   - Skips validation (already tested)
   - Continues from first pending row
   - Never re-evaluates success rows

Example:
```
# First run: Evaluates rows 1-100, then Ctrl+C
# Second run: Automatically continues from row 101
```

---

## Understanding the Output CSV

### Row Structure
Each row has 23 columns:
- 10 preserved from input
- 6 RAGAS metric scores
- 3 bookkeeping fields

### Example Row (LLM-only)
```
experiment = "baseline_llm_only"
id = "auto_001"
answer_correctness = 0.82 (computed)
answer_relevancy = 0.91 (computed)
answer_similarity = 0.78 (computed)
faithfulness = NaN (not applicable)
context_precision = NaN (not applicable)
context_recall = NaN (not applicable)
eval_status = "success"
error_message = ""
processed_at = "2025-03-07T10:15:45.123456"
```

### Example Row (RAG method)
```
experiment = "baseline_rag_text_only"
id = "auto_105"
answer_correctness = 0.85 (computed)
answer_relevancy = 0.88 (computed)
answer_similarity = 0.81 (computed)
faithfulness = 0.87 (computed)
context_precision = 0.79 (computed)
context_recall = 0.92 (computed)
eval_status = "success"
error_message = ""
processed_at = "2025-03-07T10:16:08.456789"
```

### Example Row (Failed)
```
experiment = "baseline_llm_only"
id = "auto_042"
answer_correctness = NaN (not evaluated)
answer_relevancy = NaN (not evaluated)
answer_similarity = NaN (not evaluated)
faithfulness = NaN (not applicable)
context_precision = NaN (not applicable)
context_recall = NaN (not applicable)
eval_status = "failed"
error_message = "Context JSON unpack error: invalid utf-8"
processed_at = ""
```

---

## Cost Estimation

Using `gpt-4o-mini`:

| Experiment | Samples | Metrics | Avg Cost/Sample | Total |
|------------|---------|---------|-----------------|-------|
| LLM-only | 104 | 3 | ~$0.002 | ~$0.21 |
| RAG text | 104 | 6 | ~$0.004 | ~$0.42 |
| Proposed | 104 | 6 | ~$0.004 | ~$0.42 |
| **TOTAL** | **312** | **3-6** | **~$0.003 avg** | **~$1.05** |

**Estimated time**: 3-5 hours (mostly API latency, ~20 sec per sample)

---

## Troubleshooting

### "OPENAI_API_KEY not set"
**Fix**: Set the environment variable before running:
```powershell
$env:OPENAI_API_KEY = "sk-..."
python ragas_thesis_evaluation.py
```

### "Validation failed - aborting"
**Cause**: Usually bad API key, API limit, or malformed data  
**Fix**: 
1. Check API key is valid: `echo $env:OPENAI_API_KEY`
2. Check OpenAI account has credits
3. Check CSV file is readable: `python -c "import pandas as pd; pd.read_csv('results/experiments/all_experiments_results.csv')"`

### Script crashes on row N
**Safe**: Script won't crash entire run - that row gets marked `failed` and script continues  
**Resume**: Run script again, it skips row N and continues to N+1

### Partial results (67/312 evaluated)
**Expected**: This is fine. Resume by running the script again.

### "Never overwrite valid existing scores"
**What this means**: If row 50 already has `answer_correctness = 0.85`, and you resume, the script will NOT recompute it. It will skip that row and move to the next pending one.

---

## Academic Integrity Notes

This evaluation follows best practices for thesis work:

✓ **Data Schema Respect**
  - No invented metrics for methods that don't have retrieval
  - Explicit NaN for inapplicable metrics
  - Preserves all original data

✓ **Reproducibility**
  - Log all evaluation attempts
  - Timestamps for all evaluations
  - Resume capability ensures consistency

✓ **Fairness**
  - Same base LLM for all RAGAS metrics
  - Method-specific metric selection is documented
  - Raw results preserved for analysis

✓ **Transparency**
  - All errors logged
  - Failed rows clearly marked
  - No silent data cleaning or interpolation

---

## Next Steps After Evaluation

1. **Analyze results**:
   ```bash
   python -c "
   import pandas as pd
   df = pd.read_csv('results/experiments/ragas_scores_detailed.csv')
   print(df[['experiment', 'answer_correctness', 'faithfulness']].groupby('experiment').mean())
   "
   ```

2. **Create visualizations** (if needed)

3. **Document methodology** in thesis:
   - Reference this script
   - Include metric descriptions
   - Explain method-specific selection

4. **Export for publication**:
   - Clean CSV with no temp files
   - Summary statistics CSV
   - Raw results for replication

