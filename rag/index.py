from __future__ import annotations

import json
import os
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import chromadb
from chromadb.config import Settings as ChromaSettings
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from .chunking import Chunk, chunk_text
from .llm_gemini import GeminiClient
from .pdf_ingest import load_pages_jsonl, ocr_image


@dataclass
class BuiltIndex:
    chroma_dir: str
    collection_name: str
    bm25_path: str


def _tokenize(text: str) -> List[str]:
    # Simple tokenizer good enough for Vietnamese + English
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


def _caption_images_vlm(gemini: GeminiClient, image_paths: List[str]) -> Dict[str, str]:
    from PIL import Image

    captions: Dict[str, str] = {}
    prompt = (
        "Mô tả chi tiết ảnh giao diện phần mềm. "
        "Tập trung vào: tên màn hình, menu, nút bấm, trạng thái, form, bảng, icon. "
        "Viết tiếng Việt ngắn gọn nhưng đủ ý (4-8 câu)."
    )
    for p in image_paths:
        try:
            img = Image.open(p).convert("RGB")
            captions[p] = gemini.describe_image(img, prompt)
        except Exception:
            captions[p] = ""
    return captions


def build_index_from_pages(
    pages_jsonl: str,
    chroma_dir: str,
    bm25_dir: str,
    collection_name: str,
    embedding_model_name: str,
    indexing_strategy: str,
    gemini: Optional[GeminiClient] = None,
    chunk_size: int = 1200,
    chunk_overlap: int = 200,
) -> BuiltIndex:
    """Index chunks into Chroma + build BM25 pickles.

    indexing_strategy:
      - text: only PDF text
      - ocr: text + OCR of extracted images
      - vlm: text + VLM captions of extracted images
    """

    indexing_strategy = indexing_strategy.lower().strip()
    if indexing_strategy not in {"text", "ocr", "vlm"}:
        raise ValueError("indexing_strategy must be one of: text|ocr|vlm")

    if indexing_strategy == "vlm" and gemini is None:
        raise RuntimeError("VLM strategy requires a GeminiClient")

    pages = load_pages_jsonl(pages_jsonl)

    Path(chroma_dir).mkdir(parents=True, exist_ok=True)
    Path(bm25_dir).mkdir(parents=True, exist_ok=True)

    # Persistent Chroma
    client = chromadb.PersistentClient(path=chroma_dir, settings=ChromaSettings(allow_reset=True))
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass
    collection = client.get_or_create_collection(collection_name)

    embedder = SentenceTransformer(embedding_model_name)

    bm25_docs: List[str] = []
    bm25_ids: List[str] = []
    bm25_metadatas: List[Dict] = []

    # Batch insert
    all_ids: List[str] = []
    all_texts: List[str] = []
    all_embeddings: List[List[float]] = []
    all_metadatas: List[Dict] = []

    for page in pages:
        image_paths = [a.path for a in page.images]

        extra = ""
        image_captions: Dict[str, str] = {}

        if indexing_strategy == "ocr":
            ocrs = [ocr_image(p) for p in image_paths]
            extra = "\n\n".join([t for t in ocrs if t.strip()])
        elif indexing_strategy == "vlm":
            image_captions = _caption_images_vlm(gemini, image_paths)  # type: ignore[arg-type]
            extra = "\n\n".join([c for c in image_captions.values() if c.strip()])

        combined = page.text
        if extra.strip():
            combined = (combined + "\n\n[IMAGE_CONTEXT]\n" + extra).strip()

        meta = {
            "source_pdf": page.source_pdf,
            "page": page.page,
            "image_paths_json": json.dumps(image_paths, ensure_ascii=False),
            "image_count": len(image_paths),
            "indexing_strategy": indexing_strategy,
        }

        base_id = f"{Path(page.source_pdf).stem}_p{page.page:04d}"
        chunks = chunk_text(
            base_id=base_id,
            text=combined,
            metadata=meta,
            image_paths=image_paths,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        for ch in chunks:
            emb = embedder.encode(ch.text).tolist()
            all_ids.append(ch.chunk_id)
            all_texts.append(ch.text)
            all_embeddings.append(emb)
            all_metadatas.append({**ch.metadata, "chunk_id": ch.chunk_id})

            bm25_ids.append(ch.chunk_id)
            bm25_docs.append(ch.text)
            bm25_metadatas.append({**ch.metadata, "chunk_id": ch.chunk_id})

    # Write to chroma
    if all_ids:
        collection.add(ids=all_ids, documents=all_texts, embeddings=all_embeddings, metadatas=all_metadatas)

    # Build BM25
    tokenized = [_tokenize(d) for d in bm25_docs]
    bm25 = BM25Okapi(tokenized)

    bm25_path = str(Path(bm25_dir) / f"{collection_name}_bm25.pkl")
    payload = {
        "ids": bm25_ids,
        "docs": bm25_docs,
        "metadatas": bm25_metadatas,
        "bm25": bm25,
    }
    with open(bm25_path, "wb") as f:
        pickle.dump(payload, f)

    return BuiltIndex(chroma_dir=chroma_dir, collection_name=collection_name, bm25_path=bm25_path)
