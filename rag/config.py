from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    google_api_key: str

    gemini_text_model: str = "gemini-2.5-flash"
    gemini_vision_model: str = "gemini-2.5-flash"

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    chroma_dir: str = "results/chroma"
    bm25_dir: str = "results/bm25"
    ingest_dir: str = "results/ingest"


def load_settings() -> Settings:
    load_dotenv()

    google_api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not google_api_key:
        raise RuntimeError("Missing GOOGLE_API_KEY. Put it in .env or environment variables.")

    return Settings(
        google_api_key=google_api_key,
        gemini_text_model=os.getenv("GEMINI_TEXT_MODEL", "gemini-2.5-flash"),
        gemini_vision_model=os.getenv("GEMINI_VISION_MODEL", "gemini-2.5-flash"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
        reranker_model=os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"),
        chroma_dir=os.getenv("CHROMA_DIR", "results/chroma"),
        bm25_dir=os.getenv("BM25_DIR", "results/bm25"),
        ingest_dir=os.getenv("INGEST_DIR", "results/ingest"),
    )
