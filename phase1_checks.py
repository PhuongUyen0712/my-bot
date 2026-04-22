import json
import hashlib
from pathlib import Path
import pandas as pd

INPUT = Path('results/experiments/all_experiments_results.csv')
OUTPUT = Path('results/experiments/ragas_scores_detailed.csv')
SNAP_BEFORE = Path('results/experiments/phase1_snapshot_before.json')
SNAP_AFTER = Path('results/experiments/phase1_snapshot_after.json')
REPORT = Path('results/experiments/phase1_validation_report.json')

METRICS = [
    'answer_correctness',
    'answer_relevancy',
    'answer_similarity',
    'faithfulness',
    'context_precision',
    'context_recall',
]


def key_of(row):
    return f"{row['experiment']}::{row['id']}"


def row_fingerprint(row):
    # Include all metrics + processed_at so recompute/overwrite is detectable.
    payload = {
        'answer_correctness': row.get('answer_correctness'),
        'answer_relevancy': row.get('answer_relevancy'),
        'answer_similarity': row.get('answer_similarity'),
        'faithfulness': row.get('faithfulness'),
        'context_precision': row.get('context_precision'),
        'context_recall': row.get('context_recall'),
        'processed_at': row.get('processed_at'),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode('utf-8')).hexdigest()


def snapshot(path):
    df = pd.read_csv(OUTPUT, dtype={'id': str})
    snap = {
        'completed': int((df['eval_status'] == 'success').sum()),
        'nonnull_counts': {m: int(df[m].notna().sum()) for m in METRICS},
        'rows': {},
    }
    for _, r in df[df['eval_status'] == 'success'].iterrows():
        k = key_of(r)
        snap['rows'][k] = {
            'fingerprint': row_fingerprint(r),
            'processed_at': r.get('processed_at', ''),
            'experiment': r['experiment'],
            'id': r['id'],
        }
    path.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding='utf-8')


def generate_report():
    in_df = pd.read_csv(INPUT, dtype={'id': str})
    out_df = pd.read_csv(OUTPUT, dtype={'id': str})

    before = json.loads(SNAP_BEFORE.read_text(encoding='utf-8'))
    after = json.loads(SNAP_AFTER.read_text(encoding='utf-8'))

    in_keys = set(in_df.apply(key_of, axis=1))
    out_keys = set(out_df.apply(key_of, axis=1))

    new_keys = set(after['rows']) - set(before['rows'])
    unchanged_old = []
    changed_old = []
    for k in set(before['rows']):
        if k in after['rows']:
            if before['rows'][k]['fingerprint'] == after['rows'][k]['fingerprint']:
                unchanged_old.append(k)
            else:
                changed_old.append(k)

    # Metrics non-null counts should never decrease.
    nonnull_non_decreasing = {
        m: (after['nonnull_counts'][m] >= before['nonnull_counts'][m])
        for m in METRICS
    }

    # Preview tested rows: rows completed after second pass that are either newly completed or first-pass sample id(s).
    out_success = out_df[out_df['eval_status'] == 'success'].copy()
    out_success['key'] = out_success.apply(key_of, axis=1)
    preview = out_success[out_success['key'].isin(sorted(new_keys | set(before['rows']).intersection(set(after['rows']))))][[
        'experiment',
        'id',
        'answer_correctness',
        'answer_relevancy',
        'answer_similarity',
        'faithfulness',
        'context_precision',
        'context_recall',
        'eval_status',
        'processed_at',
    ]].sort_values(['id', 'experiment']).head(5)

    # Check retrieval metric applicability for newly tested rows only.
    tested_df = out_success[out_success['key'].isin(new_keys)]
    llm_rows = tested_df[tested_df['experiment'] == 'baseline_llm_only']
    rag_rows = tested_df[tested_df['experiment'].isin(['baseline_rag_text_only', 'proposed_full'])]

    llm_retrieval_all_nan = bool(llm_rows[['faithfulness', 'context_precision', 'context_recall']].isna().all().all()) if len(llm_rows) else True
    rag_retrieval_present = bool(rag_rows[['faithfulness', 'context_precision', 'context_recall']].notna().all().all()) if len(rag_rows) else False

    report = {
        'output_csv_path': str(OUTPUT),
        'rows_total': int(len(out_df)),
        'completed_before': before['completed'],
        'completed_after': after['completed'],
        'rows_tested_second_pass': int(after['completed'] - before['completed']),
        'key_match_input_output': {
            'same_key_set': in_keys == out_keys,
            'input_only_keys': sorted(list(in_keys - out_keys))[:5],
            'output_only_keys': sorted(list(out_keys - in_keys))[:5],
            'output_duplicate_keys': int(out_df.duplicated(['experiment', 'id']).sum()),
        },
        'no_recompute_of_existing_rows': {
            'unchanged_old_rows_count': len(unchanged_old),
            'changed_old_rows_count': len(changed_old),
            'changed_old_rows_sample': sorted(changed_old)[:5],
        },
        'non_null_metric_counts_before': before['nonnull_counts'],
        'non_null_metric_counts_after': after['nonnull_counts'],
        'non_null_counts_non_decreasing': nonnull_non_decreasing,
        'retrieval_metric_rules': {
            'baseline_llm_only_retrieval_metrics_all_nan': llm_retrieval_all_nan,
            'rag_methods_retrieval_metrics_present': rag_retrieval_present,
            'tested_new_rows_count': int(len(tested_df)),
        },
        'preview_rows': preview.to_dict(orient='records'),
    }

    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(str(REPORT))


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['snapshot-before', 'snapshot-after', 'report'], required=True)
    args = parser.parse_args()

    if args.mode == 'snapshot-before':
        snapshot(SNAP_BEFORE)
        print(str(SNAP_BEFORE))
    elif args.mode == 'snapshot-after':
        snapshot(SNAP_AFTER)
        print(str(SNAP_AFTER))
    else:
        generate_report()
