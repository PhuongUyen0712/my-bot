from __future__ import annotations

from typing import List

from sentence_transformers import CrossEncoder

from .types import RetrievedChunk


class CrossEncoderReranker:
    def __init__(self, model_name: str):
        self._model = CrossEncoder(model_name)

    def rerank(self, query: str, chunks: List[RetrievedChunk], top_k: int) -> List[RetrievedChunk]:
        if not chunks:
            return []
        pairs = [(query, c.text) for c in chunks]
        scores = self._model.predict(pairs)
        reranked = []
        for c, s in zip(chunks, scores):
            c2 = RetrievedChunk(chunk_id=c.chunk_id, text=c.text, score=float(s), metadata=c.metadata, image_paths=c.image_paths)
            reranked.append(c2)
        reranked.sort(key=lambda x: x.score, reverse=True)
        return reranked[:top_k]
