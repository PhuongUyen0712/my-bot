import re
from pathlib import Path
from pypdf import PdfReader
pdf = Path(r"e:/o g/Cao học/Master/Tốt nghiệp/my-bot/documents/ClassIn-Student-Handbook.pdf")
r = PdfReader(str(pdf))
for i,p in enumerate(r.pages, start=1):
    t = (p.extract_text() or '').strip()
    if not t:
        continue
    # try footer-like last standalone number in text
    nums = re.findall(r"(?:^|\s)(\d{1,3})(?:\s|$)", t)
    footer = nums[-1] if nums else ''
    if i >= 60:
        head = re.sub(r"\s+", " ", t)[:80]
        print(f"PDF {i:02d} -> footer {footer:>3} | {head}")
