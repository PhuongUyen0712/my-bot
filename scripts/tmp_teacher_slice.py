import json

inp = 'results/ingest/pages.jsonl'
out = 'scripts/tmp_teacher_slice_145_230.txt'

with open(inp, encoding='utf-8') as f, open(out, 'w', encoding='utf-8') as w:
    for ln in f:
        d = json.loads(ln)
        if d.get('source_pdf') != 'documents/ClassIn-Teacher-Handbook.pdf':
            continue
        pg = d['page']
        if 145 <= pg <= 230:
            t = ' '.join((d.get('text') or '').split())
            w.write(f"{pg}\t{t[:320]}\n")

print(out)
