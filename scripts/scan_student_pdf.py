from pathlib import Path
import re
from pypdf import PdfReader

pdf_path = Path(r"e:/o g/Cao học/Master/Tốt nghiệp/my-bot/documents/ClassIn-Student-Handbook.pdf")
reader = PdfReader(str(pdf_path))

keywords = [
    "iPad",
    "iPhone",
    "Dynamic Island",
    "To-do",
    "đếm ngược",
    "Vào lớp",
    "thiết bị",
    "camera",
    "micro",
    "loa",
    "Cài đặt",
    "Chat",
    "Cloud Disk",
    "AI Tutor",
    "AI Learning Analytics",
    "Giơ tay",
    "Bắt đầu",
    "Lịch học",
    "Resources",
]

print(f"PAGES {len(reader.pages)}")
for i, page in enumerate(reader.pages, start=1):
    text = (page.extract_text() or "").replace("\n", " ")
    low = text.lower()
    found = [k for k in keywords if k.lower() in low]
    if found:
        snippet = re.sub(r"\s+", " ", text)[:220]
        uniq = ", ".join(sorted(set(found)))
        print(f"PAGE {i} | {uniq} | {snippet}")
