import io
from pathlib import Path

import streamlit as st
from PIL import Image

from rag.config import load_settings
from rag.llm_gemini import GeminiClient
from rag.pipeline import RagPipeline
from rag.retrieval import HybridRetriever
from rag.rerank import CrossEncoderReranker
from rag.types import PipelineOptions


st.set_page_config(layout="wide", page_title="Advanced Multimodal RAG - ClassIn")
st.title("Advanced Multimodal RAG - ClassIn")


@st.cache_resource
def load_runtime():
    settings = load_settings()
    gemini = GeminiClient(settings.google_api_key, settings.gemini_text_model, settings.gemini_vision_model)

    collection = "classin_docs"
    bm25_path = str(Path(settings.bm25_dir) / f"{collection}_bm25.pkl")
    retriever = HybridRetriever(
        chroma_dir=settings.chroma_dir,
        collection_name=collection,
        bm25_path=bm25_path,
        embedding_model_name=settings.embedding_model,
    )
    reranker = CrossEncoderReranker(settings.reranker_model)
    pipe = RagPipeline(gemini=gemini, retriever=retriever, reranker=reranker)
    return settings, pipe


def index_ready(settings) -> bool:
    chroma_ok = Path(settings.chroma_dir).exists() and any(Path(settings.chroma_dir).glob("**/*"))
    bm25_ok = Path(settings.bm25_dir).exists() and any(Path(settings.bm25_dir).glob("**/*bm25.pkl"))
    return chroma_ok and bm25_ok


try:
    settings, pipeline = load_runtime()
except Exception as e:
    st.error(f"Runtime init failed: {e}")
    st.stop()

if not index_ready(settings):
    st.warning("Chưa có index. Hãy chạy: `python scripts\\build_index.py --pdf_dir documents --strategy vlm`")
    st.stop()

st.sidebar.success("Index ready")

st.sidebar.header("Pipeline Options")
alpha = st.sidebar.slider("Hybrid alpha (dense weight)", 0.0, 1.0, 0.5, 0.05)
use_rerank = st.sidebar.toggle("Use re-ranking (CrossEncoder)", value=True)
use_visual = st.sidebar.toggle("Use visual matching (CLIP best-effort)", value=True)
prompting = st.sidebar.selectbox("Prompting", ["cot", "direct"], index=0)
top_k_dense = st.sidebar.slider("TopK dense", 5, 50, 20, 5)
top_k_bm25 = st.sidebar.slider("TopK BM25", 5, 50, 20, 5)
top_k_final = st.sidebar.slider("TopK final", 1, 10, 5, 1)

opts = PipelineOptions(
    hybrid_alpha=alpha,
    use_rerank=use_rerank,
    use_visual_match=use_visual,
    prompting=prompting,
    top_k_dense=top_k_dense,
    top_k_bm25=top_k_bm25,
    top_k_final=top_k_final,
)

col1, col2 = st.columns([0.45, 0.55])
with col1:
    st.header("Input")
    question = st.text_area("Câu hỏi", height=120, placeholder="Ví dụ: Làm sao tạo bài tập và giao cho lớp?")
    uploaded = st.file_uploader("Ảnh screenshot UI hiện tại", type=["png", "jpg", "jpeg"])
    screenshot_bytes = None
    if uploaded:
        screenshot_bytes = uploaded.getvalue()
        st.image(Image.open(io.BytesIO(screenshot_bytes)), caption="Screenshot", use_container_width=True)

with col2:
    st.header("Answer")
    if st.button("Run", use_container_width=True):
        if not question.strip() or not screenshot_bytes:
            st.error("Cần nhập câu hỏi và upload screenshot.")
        else:
            with st.spinner("Running multimodal RAG..."):
                out = pipeline.run(question=question.strip(), screenshot_bytes=screenshot_bytes, options=opts)
            st.subheader("Kết quả")
            st.markdown(out["answer"])

            with st.expander("Debug"):
                st.text_area("Augmented query", out["augmented_query"], height=120)
                st.text_area("UI raw", out["ui_raw"], height=180)

                st.write("Top chunks")
                for c in out["chunks"]:
                    src = c.metadata.get("source_pdf")
                    page = c.metadata.get("page")
                    st.markdown(f"**{c.chunk_id}** | score={c.score:.4f} | page={page} | {src}")
                    st.caption(c.text[:500] + ("..." if len(c.text) > 500 else ""))
                    if c.image_paths:
                        show_imgs = c.image_paths[:2]
                        cols = st.columns(len(show_imgs))
                        for i, p in enumerate(show_imgs):
                            try:
                                cols[i].image(Image.open(p), caption=Path(p).name, use_container_width=True)
                            except Exception:
                                cols[i].write(p)
