import pandas as pd
import numpy as np

# Load the checkpoint CSV
df = pd.read_csv('results/experiments/ragas_scores_detailed.csv')

print('=' * 80)
print('📊 CHECKPOINT DATA ANALYSIS')
print('=' * 80)
print(f'\nTotal rows: {len(df)}')
print(f'\nColumns with NaN counts:')
print(df[['answer_correctness', 'faithfulness', 'answer_relevancy', 'context_precision']].isnull().sum())

print(f'\n\n🔍 Row completion status:')
# Count rows by completion level
metrics = ['answer_correctness', 'faithfulness', 'answer_relevancy', 'context_precision']
df['complete_count'] = df[metrics].notna().sum(axis=1)

print(f'Rows with 4/4 metrics complete: {(df["complete_count"] == 4).sum()}')
print(f'Rows with 3/4 metrics: {(df["complete_count"] == 3).sum()}')
print(f'Rows with 2/4 metrics: {(df["complete_count"] == 2).sum()}')
print(f'Rows with 1/4 metrics: {(df["complete_count"] == 1).sum()}')
print(f'Rows with 0/4 metrics (all NaN): {(df["complete_count"] == 0).sum()}')

print(f'\n\n📈 By experiment:')
for exp in df['experiment'].unique():
    exp_df = df[df['experiment'] == exp]
    complete = (exp_df['complete_count'] == 4).sum()
    total = len(exp_df)
    print(f'  {exp}: {complete}/{total} complete')

print(f'\n\n⚠️  Rows needing work:')
needs_work = df[df['complete_count'] < 4]
print(f'Total rows needing at least one more metric: {len(needs_work)}')

# Show some examples of partially complete rows
if len(needs_work) > 0:
    print(f'\nFirst 5 partially complete rows:')
    print(needs_work[['experiment', 'id', 'complete_count']].head())
