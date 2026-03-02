from __future__ import annotations

import io
from typing import List, Tuple

import numpy as np
from PIL import Image

from .types import RetrievedChunk


_CLIP_MODEL = None


def _try_clip_embed(image: Image.Image) -> np.ndarray | None:
    """Optional CLIP embedding via sentence-transformers if available.

    This is intentionally best-effort to avoid forcing heavy torch deps.
    """
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore

        global _CLIP_MODEL
        if _CLIP_MODEL is None:
            _CLIP_MODEL = SentenceTransformer("sentence-transformers/clip-ViT-B-32")
        emb = _CLIP_MODEL.encode(image)
        return np.asarray(emb, dtype=np.float32)
    except Exception:
        return None


def _cos_sim(a: np.ndarray, b: np.ndarray) -> float:
    a = a / (np.linalg.norm(a) + 1e-8)
    b = b / (np.linalg.norm(b) + 1e-8)
    return float(np.dot(a, b))


def visual_rerank_by_images(user_image_bytes: bytes, chunks: List[RetrievedChunk], top_k: int) -> List[RetrievedChunk]:
    if not chunks:
        return []

    user_img = Image.open(io.BytesIO(user_image_bytes)).convert("RGB")
    user_emb = _try_clip_embed(user_img)
    if user_emb is None:
        # If CLIP not available, skip visual matching
        return chunks[:top_k]

    scored: List[RetrievedChunk] = []
    for c in chunks:
        best = None
        for p in c.image_paths:
            try:
                img = Image.open(p).convert("RGB")
            except Exception:
                continue
            emb = _try_clip_embed(img)
            if emb is None:
                continue
            sim = _cos_sim(user_emb, emb)
            best = sim if best is None else max(best, sim)

        bonus = 0.0 if best is None else max(0.0, best) * 0.15
        scored.append(
            RetrievedChunk(
                chunk_id=c.chunk_id,
                text=c.text,
                score=float(c.score + bonus),
                metadata=c.metadata,
                image_paths=c.image_paths,
            )
        )

    scored.sort(key=lambda x: x.score, reverse=True)
    return scored[:top_k]
