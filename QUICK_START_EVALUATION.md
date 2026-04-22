# RAGAS Evaluation for Master's Thesis - Quick Start

## ⚡ Fast Setup (5 minutes)

### Step 1: Install Required Packages
```powershell
cd "e:\o g\Cao học\Master\Tốt nghiệp\my-bot"
python setup_install.py
```

Or manually:
```powershell
pip install ragas langchain-openai
```

### Step 2: Set OpenAI API Key
```powershell
$env:OPENAI_API_KEY = "sk-your-actual-api-key"
```

### Step 3: Verify Everything Works
```powershell
python verify_setup.py
```

Should see: ✓ 9/9 checks passed

### Step 4: Run Full Evaluation
```powershell
python ragas_thesis_evaluation.py
```

---

## 📊 What This Script Does

**Input**: `results/experiments/all_experiments_results.csv` (312 rows, 3 methods)  
**Output**: `results/experiments/ragas_scores_detailed.csv` (312 rows + RAGAS metrics)

### Evaluation Design

| Level | Metrics | Applies To |
|-------|---------|-----------|
| **A** | answer_correctness, answer_relevancy, answer_similarity | All 3 methods |
| **B** | faithfulness, context_precision, context_recall | RAG methods only |

**For baseline_llm_only**: Retrieval metrics are NaN (not fabricated).

### Three Methods Evaluated

1. **baseline_llm_only** (104 samples)
   - Pure LLM, no retrieval
   - Gets 3 LEVEL A metrics
   - Retrieval metrics = NaN

2. **baseline_rag_text_only** (104 samples)
   - RAG with text chunks only
   - Gets 3 LEVEL A + 3 LEVEL B metrics

3. **proposed_full** (104 samples)
   - RAG + Vision signals
   - Gets 3 LEVEL A + 3 LEVEL B metrics

---

## 🔄 How It Works

### Execution Flow

```
START
  ↓
Load input CSV (312 rows)
  ↓
Check for existing output (resume point)
  ↓
VALIDATION PHASE (3 samples)
  ├─ Evaluate 3 random pending samples
  ├─ Test incremental save
  └─ Test resume capability
  ↓
[Confirm to continue]
  ↓
FULL EVALUATION PHASE (remaining rows)
  ├─ Process one sample at a time
  ├─ Save after each row
  └─ Resume from last completed if interrupted
  ↓
DONE
  └─ Output: ragas_scores_detailed.csv
```

### Key Features

✓ **Resumable**: Stop anytime, run again to continue  
✓ **Incremental Save**: No data loss, can track progress  
✓ **Safe**: Never overwrites valid scores, one retry on failure  
✓ **Smart**: Method-specific metrics, respects data schema  
✓ **Cheap**: Uses gpt-4o-mini (~$1 total)  
✓ **Logged**: All errors and timestamps recorded  

---

## 📈 Expected Results Summary

After evaluation, you'll have a CSV with:

```
experiment | id | question | answer_correctness | ... | eval_status
──────────────────────────────────────────────────────────────────────
baseline_llm_only | auto_001 | "How do..." | 0.82 | ... | success
baseline_rag_text_only | auto_105 | "How do..." | 0.85 | ... | success
proposed_full | auto_209 | "How do..." | 0.87 | ... | success
...
```

### Typical Metrics Range (Vietnamese RAG data)
- **answer_correctness**: 0.7-0.95 (semantic match with ground truth)
- **answer_relevancy**: 0.75-0.99 (relevance to query)
- **answer_similarity**: 0.65-0.95 (textual similarity)
- **faithfulness**: 0.80-0.99 (grounded in context, RAG only)
- **context_precision**: 0.60-0.95 (chunk relevance, RAG only)
- **context_recall**: 0.70-0.99 (answer coverage by context, RAG only)

---

## ⏱️ Timing Estimates

| Phase | Time | What's Happening |
|-------|------|------------------|
| Setup | 5 min | Install, set API key |
| Validation | 1-2 min | Test 3 samples |
| Full Run | 3-5 hours | 309 samples × ~20-30 sec each |
| **Total** | **~3-5 hours** | Ready for analysis |

Cost: ~$1.00 using gpt-4o-mini

---

## 🎓 Academic Integrity

This approach ensures:

✓ **Data Schema Respect**
  - No invented data for methods without retrieval
  - Explicit NaN for inapplicable metrics
  - All original columns preserved

✓ **Reproducibility**
  - All attempts logged with timestamps
  - Resume capability ensures consistency
  - Raw results for verification

✓ **Fairness**
  - Same LLM for all methods
  - Method-specific rules are documented
  - No post-hoc adjustments

✓ **Transparency**
  - Failed rows clearly marked
  - Error messages recorded
  - No silent failures or interpolation

---

## 🔧 Troubleshooting

### "OPENAI_API_KEY not set"
```powershell
$env:OPENAI_API_KEY = "sk-your-key"
python ragas_thesis_evaluation.py
```

### "Module 'ragas' not found"
```powershell
pip install --upgrade ragas
```

### "Script got interrupted - how to resume?"
Just run it again! It automatically continues from the last completed row.

### "Got 50/312 evaluated and need to stop"
Press Ctrl+C anytime. Next run will continue from row 51.

### "One row keeps failing"
It will try once, then mark it `failed` and skip to next. You can analyze failed rows later.

### "How do I check that existing scores aren't re-evaluated?"
Look at output CSV: rows with `eval_status=success` won't be re-evaluated.

---

## 📁 Output Files

After running:

```
results/experiments/
├── all_experiments_results.csv       (original input, 312 rows)
├── ragas_scores_detailed.csv         (output with metrics, 312 rows)
├── ragas_scores_detailed.tmp.csv     (intermediate save point)
└── ...
```

To analyze:
```powershell
python -c "
import pandas as pd
df = pd.read_csv('results/experiments/ragas_scores_detailed.csv')
print('Evaluation Summary:')
print(df.groupby('experiment')[['answer_correctness', 'faithfulness']].mean())
print()
print('Failed Samples:')
print(df[df['eval_status']=='failed'][['experiment', 'id', 'error_message']])
"
```

---

## 📖 Files Included

1. **ragas_thesis_evaluation.py** - Main evaluation script
2. **verify_setup.py** - Check dependencies before running
3. **setup_install.py** - One-command installation
4. **RAGAS_EVALUATION_GUIDE.md** - Detailed technical documentation
5. **QUICK_START.md** - This file

---

## ❓ Questions?

Check `RAGAS_EVALUATION_GUIDE.md` for:
- Detailed design explanation
- Schema descriptions  
- Complete troubleshooting guide
- Cost/time breakdown
- Next steps after evaluation

---

## 🚀 Ready? Let's Go!

```powershell
# Quick setup
python setup_install.py

# Set API key
$env:OPENAI_API_KEY = "your-key"

# Verify
python verify_setup.py

# Run!
python ragas_thesis_evaluation.py
```

Good luck with your thesis! 🎓

