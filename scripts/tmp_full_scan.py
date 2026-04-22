from pathlib import Path
from pypdf import PdfReader
import re
pdf=Path(r"e:/o g/Cao học/Master/Tốt nghiệp/my-bot/documents/ClassIn-Student-Handbook.pdf")
r=PdfReader(str(pdf))
print('PDF_PAGES',len(r.pages))
for i,p in enumerate(r.pages, start=1):
    t=(p.extract_text() or '').strip()
    if not t:
        continue
    t=re.sub(r'\s+',' ',t)
    nums=re.findall(r'(?:^|\s)(\d{1,3})(?:\s|$)',t)
    footer=nums[-1] if nums else ''
    print(f"PDF {i:02d} | PRINT {footer:>3} | {t[:180]}")
