import json

sel = {
    ("documents/ClassIn-Student-Handbook.pdf", 22),
    ("documents/ClassIn-Student-Handbook.pdf", 24),
    ("documents/ClassIn-Student-Handbook.pdf", 30),
    ("documents/ClassIn-Student-Handbook.pdf", 31),
    ("documents/ClassIn-Student-Handbook.pdf", 35),
    ("documents/ClassIn-Student-Handbook.pdf", 51),
    ("documents/ClassIn-Student-Handbook.pdf", 57),
    ("documents/ClassIn-Student-Handbook.pdf", 65),
    ("documents/ClassIn-Student-Handbook.pdf", 70),
    ("documents/ClassIn-Teacher-Handbook.pdf", 16),
    ("documents/ClassIn-Teacher-Handbook.pdf", 42),
    ("documents/ClassIn-Teacher-Handbook.pdf", 53),
    ("documents/ClassIn-Teacher-Handbook.pdf", 57),
    ("documents/ClassIn-Teacher-Handbook.pdf", 60),
    ("documents/ClassIn-Teacher-Handbook.pdf", 64),
    ("documents/ClassIn-Teacher-Handbook.pdf", 158),
    ("documents/ClassIn-Teacher-Handbook.pdf", 159),
    ("documents/ClassIn-Teacher-Handbook.pdf", 160),
    ("documents/ClassIn-Teacher-Handbook.pdf", 161),
    ("documents/ClassIn-Teacher-Handbook.pdf", 192),
    ("documents/ClassIn-Teacher-Handbook.pdf", 199),
    ("documents/ClassIn-Teacher-Handbook.pdf", 200),
    ("documents/ClassIn-Teacher-Handbook.pdf", 203),
    ("documents/ClassIn-Teacher-Handbook.pdf", 204),
    ("documents/ClassIn-Teacher-Handbook.pdf", 212),
}

with open("results/ingest/pages.jsonl", encoding="utf-8") as f:
    for line in f:
        d = json.loads(line)
        key = (d["source_pdf"], d["page"])
        if key in sel:
            txt = " ".join(d.get("text", "").split())[:320]
            imgs = [im["path"] for im in d.get("images", [])[:3]]
            print(f"{d['source_pdf']}|p{d['page']}|imgs={len(d.get('images', []))}|{imgs}")
            print(txt)
            print("---")
