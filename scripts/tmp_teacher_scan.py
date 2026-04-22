import json

p = 'results/gold_gen/pages.jsonl'
kws = [
    'on-stage', 'tu dong', 'bat', 'tat', 'dang', 'khong the', 'chi co',
    'hop thoai', 'qr', 'link', 'record', 'ghi hinh', 'livestream',
    'playback', 'co-teacher', 'head teacher', 'teacher desktop sharing',
    'custom area', 'raise hand', 'poll', 'roster', 'mute', 'camera',
    'screen', 'browser', 'toolbox', 'classroom settings', 'course settings',
]


def simplify(s: str) -> str:
    s = (s or '').lower()
    repl = {
        'đ': 'd', 'ă': 'a', 'â': 'a', 'á': 'a', 'à': 'a', 'ạ': 'a', 'ả': 'a', 'ã': 'a',
        'ê': 'e', 'é': 'e', 'è': 'e', 'ẹ': 'e', 'ẻ': 'e', 'ẽ': 'e',
        'ô': 'o', 'ơ': 'o', 'ó': 'o', 'ò': 'o', 'ọ': 'o', 'ỏ': 'o', 'õ': 'o',
        'ư': 'u', 'ú': 'u', 'ù': 'u', 'ụ': 'u', 'ủ': 'u', 'ũ': 'u',
        'í': 'i', 'ì': 'i', 'ị': 'i', 'ỉ': 'i', 'ĩ': 'i',
        'ý': 'y', 'ỳ': 'y', 'ỵ': 'y', 'ỷ': 'y', 'ỹ': 'y',
    }
    for a, b in repl.items():
        s = s.replace(a, b)
    return ' '.join(s.split())

rows = []
with open(p, encoding='utf-8') as f:
    for ln in f:
        d = json.loads(ln)
        if d.get('source_pdf') != 'documents/ClassIn-Teacher-Handbook.pdf':
            continue
        t = ' '.join((d.get('text') or '').split())
        tl = simplify(t)
        m = [k for k in kws if k in tl]
        if m:
            rows.append((d['page'], m[:8], t[:260]))

rows.sort(key=lambda x: x[0])
print('teacher_pages_with_hits', len(rows))
for pg, m, s in rows:
    print(f"{pg}\t{'|'.join(m)}\t{s}")
