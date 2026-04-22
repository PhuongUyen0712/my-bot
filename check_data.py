import pandas as pd
df = pd.read_csv('results/experiments/all_experiments_results.csv')
print('Shape:', df.shape)
print('\nExperiment counts:')
print(df['experiment'].value_counts())
print('\nColumns:', len(df.columns), 'columns')
print('First column:', df.columns[0])
print('\nFirst row (baseline_llm_only):')
row = df.iloc[0]
print(f'  experiment: {row["experiment"]}')
print(f'  num_chunks_retrieved: {row["num_chunks_retrieved"]}')
print(f'  ui_signal len: {len(str(row["ui_signal"]))}')
print(f'  retrieved_contexts: {row["retrieved_contexts"][:50]}...' if len(str(row["retrieved_contexts"])) > 50 else f'  retrieved_contexts: {row["retrieved_contexts"]}')
