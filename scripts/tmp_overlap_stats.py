import json,csv,re
from pathlib import Path
root=Path(r"e:/o g/Cao học/Master/Tốt nghiệp/my-bot")
hyb=root/'gold_dataset_hybrid_ui_final_50_refup_r2.jsonl'
td=root/'TD_STUDENT_18_blueprint_v3_final_refup_r2.csv'
rows=[]
for l in hyb.read_text(encoding='utf-8').splitlines():
    if l.strip():
        o=json.loads(l)
        rows.append((o['id'],o['question'],str(o['meta'].get('source_pages')),o['meta'].get('question_type')))
with td.open(encoding='utf-8-sig',newline='') as f:
    for r in csv.DictReader(f):
        rows.append((r['planned_id'],r['question_seed'],r['source_pages'],r['question_type']))

kw=['giơ tay','dynamic island','lịch','to-do','micro','camera','resources','ai tutor','ai learning analytics','chat','cloud disk','vào lớp','bật/tắt','quyền']
print('TOTAL',len(rows))
for k in kw:
    c=sum(1 for _,q,_,_ in rows if k in q.lower())
    print(f"{k}: {c}")

# show occupied student-page hotspots from accepted
page_counts={}
for rid,q,p,qt in rows:
    nums=[int(x) for x in re.findall(r'\d+',p)]
    for n in nums:
        page_counts[n]=page_counts.get(n,0)+1
print('HOT_PAGES')
for n,c in sorted(page_counts.items(), key=lambda x:(-x[1],x[0]))[:20]:
    print(n,c)
