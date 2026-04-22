from pathlib import Path
from pypdf import PdfReader
import re
pdf = Path(r"e:/o g/Cao học/Master/Tốt nghiệp/my-bot/documents/ClassIn-Student-Handbook.pdf")
r = PdfReader(str(pdf))
for i in range(63,80):
    t = (r.pages[i-1].extract_text() or '').strip()
    t = re.sub(r"\s+", " ", t)
    print(f"===PDF {i}===")
    print(t[:1200])
