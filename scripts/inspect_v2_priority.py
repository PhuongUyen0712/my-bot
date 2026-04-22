import json
from pathlib import Path

p = Path('dataset/gold_dataset_hybrid_ui_draft_v2.jsonl')
rows = [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]

priority = set([
    'stu_hyb_015','stu_hyb_016','stu_hyb_017','stu_hyb_018',
    'tch_hyb_009','tch_hyb_010','tch_hyb_011','tch_hyb_012','tch_hyb_013','tch_hyb_014','tch_hyb_015','tch_hyb_016','tch_hyb_017','tch_hyb_018',
    'tch_hyb_019','tch_hyb_020','tch_hyb_021','tch_hyb_022','tch_hyb_023','tch_hyb_024',
    'tch_hyb_028','tch_hyb_029','tch_hyb_030'
])

for r in rows:
    if r['id'] in priority:
        m = r['meta']
        print(r['id'], '|', m['category'], '|', m['difficulty'], '|', m['question_type'])
        print('Q:', r['question'])
        print('A:', r['reference_answer'])
        print('shot:', r['screenshot_path'])
        print('pages:', m['source_pages'])
        print('---')

print('total', len(rows))
