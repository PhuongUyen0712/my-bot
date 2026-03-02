from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple


@dataclass
class Chunk:
    chunk_id: str
    text: str
    metadata: Dict
    image_paths: List[str]


def _clean_text(t: str) -> str:
    t = t.replace("\u00a0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def chunk_text(
    base_id: str,
    text: str,
    metadata: Dict,
    image_paths: List[str],
    chunk_size: int = 1200,
    chunk_overlap: int = 200,
) -> List[Chunk]:
    text = _clean_text(text)
    if not text:
        return []

    chunks: List[Chunk] = []
    start = 0
    i = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        part = text[start:end]
        chunk_id = f"{base_id}_c{i:04d}"
        chunks.append(
            Chunk(
                chunk_id=chunk_id,
                text=part,
                metadata=dict(metadata),
                image_paths=list(image_paths),
            )
        )
        i += 1
        if end == len(text):
            break
        start = max(0, end - chunk_overlap)

    return chunks
