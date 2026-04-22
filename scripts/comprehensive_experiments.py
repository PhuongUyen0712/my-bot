"""
Comprehensive Experiments for Master's Thesis

This script runs all experiments to evaluate the proposed RAG pipeline:
1. Baseline comparisons (LLM-only, RAG-text-only, Proposed)
2. Ablation studies (removing key components)
3. Component variants (different embeddings, HyDE, etc.)
4. RAGAS evaluation on all configurations

Author: Master's Thesis Candidate
Date: 2026-03-03
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from tqdm import tqdm

from rag.config import load_settings
from rag.generation import build_context
from rag.index import build_index_from_pages
from rag.llm_gemini import GeminiClient
from rag.pipeline import RagPipeline
from rag.pdf_ingest import extract_pdf, save_pages_jsonl
from rag.retrieval import HybridRetriever
from rag.rerank import CrossEncoderReranker
from rag.types import PipelineOptions
from rag.vision import parse_ui_screenshot


@dataclass
class ExperimentConfig:
    """Configuration for a single experiment variant"""
    name: str
    description: str
    
    # Pipeline components
    use_vision: bool = True
    use_query_augmentation: bool = True
    use_query_decomposition: bool = True
    use_retrieval: bool = True
    hybrid_alpha: float = 0.5  # 1.0 = dense only, 0.0 = BM25 only
    use_rerank: bool = True
    use_visual_match: bool = True
    prompting: str = "cot"  # 'cot' or 'direct'
    
    # Retrieval params
    top_k_dense: int = 20
    top_k_bm25: int = 20
    top_k_final: int = 5


def load_gold_dataset(path: str) -> List[Dict[str, Any]]:
    """Load gold dataset from JSONL file"""
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def ensure_required_indexes(st, gemini: GeminiClient, collection_base: str) -> Dict[str, str]:
    """Ensure required indexes exist for text-only and proposed runs."""
    bm25_dir = Path(st.bm25_dir)
    chroma_dir = Path(st.chroma_dir)
    ingest_dir = Path(st.ingest_dir)
    pages_jsonl = ingest_dir / "pages.jsonl"

    index_defs = {
        "text": {
            "collection": f"{collection_base}_text",
            "strategy": "text",
            "bm25_path": bm25_dir / f"{collection_base}_text_bm25.pkl",
        },
        "vlm": {
            "collection": f"{collection_base}_vlm",
            "strategy": "vlm",
            "bm25_path": bm25_dir / f"{collection_base}_vlm_bm25.pkl",
        },
    }

    missing = [k for k, v in index_defs.items() if not v["bm25_path"].exists()]
    if not missing:
        return {
            "text_collection": index_defs["text"]["collection"],
            "text_bm25": str(index_defs["text"]["bm25_path"]),
            "vlm_collection": index_defs["vlm"]["collection"],
            "vlm_bm25": str(index_defs["vlm"]["bm25_path"]),
        }

    print(f"📦 Missing indexes: {', '.join(missing)}. Building now...")

    if not pages_jsonl.exists():
        pdf_dir = Path("documents")
        pdfs = sorted([p for p in pdf_dir.iterdir() if p.suffix.lower() == ".pdf"])
        if not pdfs:
            raise RuntimeError(f"No PDFs found in {pdf_dir}")

        all_pages = []
        for pdf in pdfs:
            pages = extract_pdf(str(pdf), out_dir=st.ingest_dir)
            all_pages.extend(pages)
        ingest_dir.mkdir(parents=True, exist_ok=True)
        save_pages_jsonl(all_pages, str(pages_jsonl))

    bm25_dir.mkdir(parents=True, exist_ok=True)
    chroma_dir.mkdir(parents=True, exist_ok=True)

    for key in missing:
        info = index_defs[key]
        build_index_from_pages(
            pages_jsonl=str(pages_jsonl),
            chroma_dir=st.chroma_dir,
            bm25_dir=st.bm25_dir,
            collection_name=str(info["collection"]),
            embedding_model_name=st.embedding_model,
            indexing_strategy=str(info["strategy"]),
            gemini=gemini if info["strategy"] == "vlm" else None,
            chunk_size=1200,
            chunk_overlap=200,
        )

    return {
        "text_collection": index_defs["text"]["collection"],
        "text_bm25": str(index_defs["text"]["bm25_path"]),
        "vlm_collection": index_defs["vlm"]["collection"],
        "vlm_bm25": str(index_defs["vlm"]["bm25_path"]),
    }


def run_llm_only_baseline(
    gemini: GeminiClient,
    question: str,
    screenshot_bytes: bytes,
) -> Dict[str, Any]:
    """Baseline 1: Pure LLM without retrieval"""
    ui_signal, ui_raw = parse_ui_screenshot(gemini, screenshot_bytes)
    
    prompt = f"""
Bạn là trợ lý hướng dẫn sử dụng ứng dụng ClassIn.
Hãy dựa vào phân tích UI hiện tại để trả lời câu hỏi của người dùng.

CÂU HỎI: {question}

UI HIỆN TẠI:
- Tiêu đề màn hình: {ui_signal.screen_title}
- Module: {ui_signal.module_guess}
- Các nút: {', '.join(ui_signal.buttons or [])}
- Menu: {', '.join(ui_signal.menu_items or [])}
- Văn bản hiển thị: {ui_signal.visible_text}

YÊU CẦU:
- Trả lời bằng tiếng Việt
- Hướng dẫn từng bước cụ thể
- Nếu không chắc chắn, hãy nói rõ

TRẢ LỜI:
""".strip()
    
    answer = gemini.generate_text(prompt)
    
    return {
        "answer": answer,
        "ui_signal": ui_signal,
        "ui_raw": ui_raw,
        "chunks": [],
        "augmented_query": question,
    }


def run_rag_text_only_baseline(
    gemini: GeminiClient,
    retriever: HybridRetriever,
    reranker: Optional[CrossEncoderReranker],
    question: str,
    screenshot_bytes: bytes,
    config: ExperimentConfig,
) -> Dict[str, Any]:
    """Baseline 2: RAG with text-only (no vision analysis, no visual matching)"""
    # Simple retrieval without vision enhancement
    retrieved = retriever.hybrid_search(
        question,
        alpha=config.hybrid_alpha,
        top_k_dense=config.top_k_dense,
        top_k_bm25=config.top_k_bm25,
        top_k=max(config.top_k_dense, config.top_k_bm25),
        where=None,
    )
    
    # Rerank if enabled
    final_chunks = retrieved
    if config.use_rerank and reranker is not None:
        final_chunks = reranker.rerank(question, retrieved[:config.top_k_dense], top_k=config.top_k_final)
    else:
        final_chunks = final_chunks[:config.top_k_final]
    
    # Generate answer without UI context
    context = build_context(final_chunks)
    
    prompt = f"""
Bạn là trợ lý hướng dẫn sử dụng ứng dụng ClassIn.
Hãy trả lời dựa trên tài liệu được cung cấp.

CÂU HỎI: {question}

TÀI LIỆU THAM KHẢO:
{context}

YÊU CẦU:
- Trả lời bằng tiếng Việt
- Hướng dẫn từng bước cụ thể dựa trên tài liệu
- Trích nguồn (PDF và trang)

TRẢ LỜI:
""".strip()
    
    answer = gemini.generate_text(prompt)
    
    return {
        "answer": answer,
        "ui_signal": None,
        "ui_raw": "",
        "chunks": final_chunks,
        "augmented_query": question,
    }


def run_single_experiment(
    config: ExperimentConfig,
    gemini: GeminiClient,
    retriever: HybridRetriever,
    reranker: Optional[CrossEncoderReranker],
    pipeline: RagPipeline,
    question: str,
    screenshot_path: str,
) -> Dict[str, Any]:
    """Run a single experiment with given configuration"""
    
    with open(screenshot_path, "rb") as f:
        screenshot_bytes = f.read()
    
    start_time = time.time()
    
    # LLM-only baseline
    if not config.use_retrieval:
        result = run_llm_only_baseline(gemini, question, screenshot_bytes)
    
    # RAG text-only baseline
    elif not config.use_vision and not config.use_visual_match:
        result = run_rag_text_only_baseline(
            gemini, retriever, reranker, question, screenshot_bytes, config
        )
    
    # Full pipeline or ablation variants
    else:
        options = PipelineOptions(
            hybrid_alpha=config.hybrid_alpha,
            use_vision_analysis=config.use_vision,
            use_query_augmentation=config.use_query_augmentation,
            use_query_decomposition=config.use_query_decomposition,
            use_rerank=config.use_rerank,
            use_visual_match=config.use_visual_match,
            prompting=config.prompting,
            top_k_dense=config.top_k_dense,
            top_k_bm25=config.top_k_bm25,
            top_k_final=config.top_k_final,
        )
        result = pipeline.run(question, screenshot_bytes, options)
    
    elapsed = time.time() - start_time
    
    return {
        "answer": result["answer"],
        "ui_signal": result.get("ui_signal"),
        "ui_raw": result.get("ui_raw", ""),
        "chunks": result.get("chunks", []),
        "augmented_query": result.get("augmented_query", question),
        "elapsed_time": elapsed,
    }


def define_experiments() -> List[ExperimentConfig]:
    """Define all experiment configurations"""
    
    experiments = []
    
    # ===== 1. BASELINES =====
    experiments.append(ExperimentConfig(
        name="baseline_llm_only",
        description="Baseline 1: Pure LLM without retrieval (only vision + generation)",
        use_vision=True,
        use_query_augmentation=False,
        use_query_decomposition=False,
        use_retrieval=False,
        use_rerank=False,
        use_visual_match=False,
        prompting="direct",
    ))
    
    experiments.append(ExperimentConfig(
        name="baseline_rag_text_only",
        description="Baseline 2: Traditional RAG (text-only, no vision)",
        use_vision=False,
        use_query_augmentation=False,
        use_query_decomposition=False,
        use_retrieval=True,
        hybrid_alpha=0.5,
        use_rerank=True,
        use_visual_match=False,
        prompting="cot",
    ))
    
    # ===== 2. PROPOSED (FULL PIPELINE) =====
    experiments.append(ExperimentConfig(
        name="proposed_full",
        description="Proposed: Full pipeline with all components",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.5,
        use_rerank=True,
        use_visual_match=True,
        prompting="cot",
    ))
    
    # ===== 3. ABLATION STUDIES =====
    # Remove vision analysis
    experiments.append(ExperimentConfig(
        name="ablation_no_vision",
        description="Ablation: Without vision analysis",
        use_vision=False,
        use_query_augmentation=False,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.5,
        use_rerank=True,
        use_visual_match=False,
        prompting="cot",
    ))
    
    # Remove query decomposition
    experiments.append(ExperimentConfig(
        name="ablation_no_decomposition",
        description="Ablation: Without query decomposition",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=False,
        use_retrieval=True,
        hybrid_alpha=0.5,
        use_rerank=True,
        use_visual_match=True,
        prompting="cot",
    ))
    
    # Remove reranking
    experiments.append(ExperimentConfig(
        name="ablation_no_rerank",
        description="Ablation: Without CrossEncoder reranking",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.5,
        use_rerank=False,
        use_visual_match=True,
        prompting="cot",
    ))
    
    # Remove visual matching
    experiments.append(ExperimentConfig(
        name="ablation_no_visual_match",
        description="Ablation: Without CLIP visual matching",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.5,
        use_rerank=True,
        use_visual_match=False,
        prompting="cot",
    ))
    
    # Remove query augmentation
    experiments.append(ExperimentConfig(
        name="ablation_no_augmentation",
        description="Ablation: Without query augmentation",
        use_vision=True,
        use_query_augmentation=False,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.5,
        use_rerank=True,
        use_visual_match=True,
        prompting="cot",
    ))
    
    # ===== 4. HYBRID RETRIEVAL VARIANTS =====
    # Dense only
    experiments.append(ExperimentConfig(
        name="variant_dense_only",
        description="Variant: Dense retrieval only (alpha=1.0)",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=1.0,
        use_rerank=True,
        use_visual_match=True,
        prompting="cot",
    ))
    
    # BM25 only
    experiments.append(ExperimentConfig(
        name="variant_bm25_only",
        description="Variant: BM25 only (alpha=0.0)",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.0,
        use_rerank=True,
        use_visual_match=True,
        prompting="cot",
    ))
    
    # Different alpha values
    experiments.append(ExperimentConfig(
        name="variant_alpha_0.3",
        description="Variant: Hybrid with alpha=0.3 (more BM25)",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.3,
        use_rerank=True,
        use_visual_match=True,
        prompting="cot",
    ))
    
    experiments.append(ExperimentConfig(
        name="variant_alpha_0.7",
        description="Variant: Hybrid with alpha=0.7 (more Dense)",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.7,
        use_rerank=True,
        use_visual_match=True,
        prompting="cot",
    ))
    
    # ===== 5. PROMPTING VARIANTS =====
    experiments.append(ExperimentConfig(
        name="variant_direct_prompting",
        description="Variant: Direct prompting instead of CoT",
        use_vision=True,
        use_query_augmentation=True,
        use_query_decomposition=True,
        use_retrieval=True,
        hybrid_alpha=0.5,
        use_rerank=True,
        use_visual_match=True,
        prompting="direct",
    ))
    
    return experiments


def main():
    ap = argparse.ArgumentParser(
        description="Run comprehensive experiments for Master's thesis evaluation"
    )
    ap.add_argument("--gold", default="gold_dataset_final.jsonl", help="Gold dataset file")
    ap.add_argument("--collection", default="classin_docs", help="Collection base name")
    ap.add_argument("--out_dir", default="results/experiments", help="Output directory")
    ap.add_argument("--sample_size", type=int, default=None, help="Limit number of samples (for testing)")
    ap.add_argument(
        "--experiments",
        default="all",
        help="Comma-separated experiment names or 'all' (e.g., 'baseline_llm_only,proposed_full')"
    )
    args = ap.parse_args()
    
    # Setup
    st = load_settings()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize components
    print("🔧 Initializing components...")
    gemini = GeminiClient(st.google_api_key, st.gemini_text_model, st.gemini_vision_model)
    
    # Find existing BM25 index
    # Note: This script focuses on pipeline logic comparison, not indexing strategy
    possible_paths = [
        Path(st.bm25_dir) / f"{args.collection}_bm25.pkl",
        Path(st.bm25_dir) / f"{args.collection}_text_bm25.pkl",
        Path(st.bm25_dir) / f"{args.collection}_vlm_bm25.pkl",
    ]
    bm25_path = None
    for p in possible_paths:
        if p.exists():
            bm25_path = str(p)
            print(f"   ✓ Using existing index: {p.name}")
            break
    
    if not bm25_path:
        print(f"\n❌ Error: No BM25 index found!")
        print(f"   Please run: python scripts/build_index.py")
        print(f"   Searched in: {st.bm25_dir}")
        return
    
    # Use single retriever for all experiments
    retriever = HybridRetriever(
        chroma_dir=st.chroma_dir,
        collection_name=args.collection,
        bm25_path=bm25_path,
        embedding_model_name=st.embedding_model,
    )
    
    reranker = CrossEncoderReranker(st.reranker_model)
    pipeline = RagPipeline(gemini=gemini, retriever=retriever, reranker=reranker)
    
    # Load gold dataset
    print(f"📚 Loading gold dataset from {args.gold}...")
    gold_data = load_gold_dataset(args.gold)
    
    if args.sample_size:
        gold_data = gold_data[:args.sample_size]
        print(f"   Using sample of {args.sample_size} items for testing")
    
    print(f"   Loaded {len(gold_data)} samples")
    
    # Define experiments
    all_experiments = define_experiments()
    
    # Filter experiments if specified
    if args.experiments != "all":
        selected_names = set(args.experiments.split(","))
        all_experiments = [e for e in all_experiments if e.name in selected_names]
    
    print(f"\n🧪 Running {len(all_experiments)} experiments on {len(gold_data)} samples")
    print("=" * 80)
    
    # Run experiments
    results = []
    
    for exp_config in all_experiments:
        print(f"\n📊 Experiment: {exp_config.name}")
        print(f"   Description: {exp_config.description}")
        
        exp_results = []
        
        for item in tqdm(gold_data, desc=f"  Processing"):
            item_id = item.get("id")
            question = item.get("question")
            screenshot_path = item.get("screenshot_path")
            reference_answer = item.get("reference_answer", "")
            
            if not question or not screenshot_path:
                continue
            
            try:
                result = run_single_experiment(
                    config=exp_config,
                    gemini=gemini,
                    retriever=retriever,
                    reranker=reranker,
                    pipeline=pipeline,
                    question=question,
                    screenshot_path=screenshot_path,
                )
                
                # Collect results
                exp_results.append({
                    "experiment": exp_config.name,
                    "experiment_description": exp_config.description,
                    "id": item_id,
                    "question": question,
                    "reference_answer": reference_answer,
                    "generated_answer": result["answer"],
                    "augmented_query": result["augmented_query"],
                    "num_chunks_retrieved": len(result["chunks"]),
                    "top_chunk_scores": [c.score for c in result["chunks"][:5]],
                    "elapsed_time": result["elapsed_time"],
                    "ui_signal": json.dumps(asdict(result["ui_signal"]), ensure_ascii=False) if result["ui_signal"] else "",
                    "retrieved_contexts": [c.text for c in result["chunks"]],
                    "source_pages": [
                        f"{c.metadata.get('source_pdf', 'unknown')} - page {c.metadata.get('page', 'unknown')}"
                        for c in result["chunks"]
                    ],
                })
                
            except Exception as e:
                print(f"   ⚠️  Error processing {item_id}: {e}")
                continue
        
        results.extend(exp_results)
        
        # Save intermediate results after each experiment
        df = pd.DataFrame(results)
        df.to_csv(out_dir / "all_experiments_results.csv", index=False, encoding="utf-8-sig")
        
        print(f"   ✅ Completed {len(exp_results)} samples")
    
    # Save final results
    print(f"\n💾 Saving final results...")
    df = pd.DataFrame(results)
    
    df.to_csv(out_dir / "all_experiments_results.csv", index=False, encoding="utf-8-sig")
    df.to_json(out_dir / "all_experiments_results.jsonl", orient="records", lines=True, force_ascii=False)
    
    # Generate summary statistics
    summary_stats = df.groupby("experiment").agg({
        "elapsed_time": ["mean", "std", "min", "max"],
        "num_chunks_retrieved": "mean",
    }).round(4)
    
    summary_stats.to_csv(out_dir / "experiments_summary.csv", encoding="utf-8-sig")
    
    print(f"\n✅ All experiments completed!")
    print(f"   Results saved to: {out_dir}")
    print(f"   Total samples processed: {len(results)}")
    print(f"   Experiments run: {len(all_experiments)}")
    print("\n" + "=" * 80)
    print("\n📈 Summary Statistics:")
    print(summary_stats)
    print("\n" + "=" * 80)
    print("\n🎯 Next steps:")
    print("   1. Run RAGAS evaluation: python scripts/run_ragas_evaluation.py")
    print("   2. Generate visualizations: python scripts/generate_experiment_report.py")


if __name__ == "__main__":
    main()
