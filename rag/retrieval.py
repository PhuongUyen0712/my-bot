from __future__ import annotations

import json
import math
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import chromadb
from chromadb.config import Settings as ChromaSettings
from rapidfuzz import fuzz
from sentence_transformers import SentenceTransformer

from .types import RetrievedChunk


def _tokenize(text: str) -> List[str]:
    text = text.lower()
    tokens = []
    current = []
    for ch in text:
        if ch.isalnum() or ch in ["_", "-", "/"]:
            current.append(ch)
        else:
            if current:
                tokens.append("".join(current))
                current = []
    if current:
        tokens.append("".join(current))
    return tokens


def _minmax_norm(scores: List[float]) -> List[float]:
    if not scores:
        return []
    lo, hi = min(scores), max(scores)
    if math.isclose(lo, hi):
        return [1.0 for _ in scores]
    return [(s - lo) / (hi - lo) for s in scores]


def _token_overlap_boost(query: str, text: str) -> float:
    # Small boost for exact keyword overlaps (button names, menu names)
    q = query.lower()
    t = text.lower()
    if len(q) < 3 or len(t) < 3:
        return 0.0
    ratio = fuzz.partial_ratio(q, t) / 100.0
    return max(0.0, ratio - 0.7) * 0.2


@dataclass
class HybridRetriever:
    chroma_dir: str
    collection_name: str
    bm25_path: str
    embedding_model_name: str

    def __post_init__(self):
        self._client = chromadb.PersistentClient(path=self.chroma_dir, settings=ChromaSettings())
        self._collection = self._client.get_or_create_collection(self.collection_name)
        self._embedder = SentenceTransformer(self.embedding_model_name)
        with open(self.bm25_path, "rb") as f:
            payload = pickle.load(f)
        self._bm25 = payload["bm25"]
        self._bm25_ids = payload["ids"]
        self._bm25_docs = payload["docs"]
        self._bm25_metas = payload["metadatas"]

    def dense_search(self, query: str, top_k: int, where: Optional[Dict[str, Any]] = None):
        emb = self._embedder.encode(query).tolist()
        res = self._collection.query(query_embeddings=[emb], n_results=top_k, where=where)
        docs = res.get("documents", [[]])[0]
        ids = res.get("ids", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        # chroma returns distances sometimes; if missing, use rank-based score
        dists = res.get("distances", [[]])[0] if "distances" in res else None
        scores: List[float] = []
        if dists:
            # convert L2 distance-like to similarity-ish
            scores = [1.0 / (1.0 + float(d)) for d in dists]
        else:
            scores = [1.0 - (i / max(1, len(ids))) for i in range(len(ids))]
        return ids, docs, metas, scores

    def bm25_search(self, query: str, top_k: int):
        tokens = _tokenize(query)
        scores = self._bm25.get_scores(tokens)
        # top-k indices
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        ids = [self._bm25_ids[i] for i in ranked]
        docs = [self._bm25_docs[i] for i in ranked]
        metas = [self._bm25_metas[i] for i in ranked]
        sc = [float(scores[i]) for i in ranked]
        return ids, docs, metas, sc

    def hybrid_search(
        self,
        query: str,
        alpha: float,
        top_k_dense: int,
        top_k_bm25: int,
        top_k: int,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievedChunk]:
        alpha = max(0.0, min(1.0, alpha))

        d_ids, d_docs, d_metas, d_scores = self.dense_search(query, top_k_dense, where=where)
        b_ids, b_docs, b_metas, b_scores = self.bm25_search(query, top_k_bm25)

        d_norm = _minmax_norm(d_scores)
        b_norm = _minmax_norm(b_scores)

        merged: Dict[str, Dict[str, Any]] = {}
        for i, cid in enumerate(d_ids):
            merged[cid] = {
                "text": d_docs[i],
                "meta": d_metas[i] or {},
                "dense": d_norm[i],
                "bm25": 0.0,
            }
        for i, cid in enumerate(b_ids):
            if cid not in merged:
                merged[cid] = {"text": b_docs[i], "meta": b_metas[i] or {}, "dense": 0.0, "bm25": b_norm[i]}
            else:
                merged[cid]["bm25"] = max(merged[cid]["bm25"], b_norm[i])

        scored: List[RetrievedChunk] = []
        for cid, v in merged.items():
            base = alpha * float(v["dense"]) + (1 - alpha) * float(v["bm25"])
            base += _token_overlap_boost(query, v["text"])
            meta = v.get("meta") or {}
            image_paths = meta.get("image_paths") or []
            if (not image_paths) and isinstance(meta.get("image_paths_json"), str):
                try:
                    image_paths = json.loads(meta["image_paths_json"])
                except Exception:
                    image_paths = []
            if not isinstance(image_paths, list):
                image_paths = []
            scored.append(
                RetrievedChunk(
                    chunk_id=cid,
                    text=v["text"],
                    score=float(base),
                    metadata=meta,
                    image_paths=[str(p) for p in image_paths],
                )
            )

        scored.sort(key=lambda x: x.score, reverse=True)
        return scored[:top_k]
