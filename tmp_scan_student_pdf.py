from pathlib import Path
import re
pdf_path = Path(r"e:/o g/Cao học/Master/Tốt nghiệp/my-bot/documents/ClassIn-Student-Handbook.pdf")

# Try pypdf first
try:
    from pypdf import PdfReader
except Exception as e:
    print('NO_PYPDF', e)
    raise SystemExit(1)

reader = PdfReader(str(pdf_path))
print('PAGES', len(reader.pages))
keywords = [
    'iPad','iPhone','Dynamic Island','To-do','Countdown','đếm ngược','vào lớp',
    'thiết bị','camera','micro','loa','cài đặt','Toolbox','Chat','Cloud Disk',
    'AI Tutor','AI Learning Analytics','Raise Hand','Giơ tay','Bắt đầu'
]

hits = []
for i, p in enumerate(reader.pages, start=1):
    text = (p.extract_text() or '').replace('\n',' ')
    low = text.lower()
    found = [k for k in keywords if k.lower() in low]
    if found:
        snippet = re.sub(r'\s+', ' ', text)[:220]
        hits.append((i, sorted(set(found)), snippet))

for i, found, snip in hits:
    print(f"PAGE {i} | {', '.join(found)} | {snip}")
