from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .generation import answer_question
from .llm_gemini import GeminiClient
from .retrieval import HybridRetriever
from .rerank import CrossEncoderReranker
from .types import PipelineOptions, RetrievedChunk, UISignal
from .vision import parse_ui_screenshot
from .visual_match import visual_rerank_by_images


@dataclass
class RagPipeline:
    gemini: GeminiClient
    retriever: HybridRetriever
    reranker: Optional[CrossEncoderReranker] = None

    def run(self, question: str, screenshot_bytes: bytes, options: PipelineOptions) -> Dict[str, Any]:
        if options.use_vision_analysis:
            ui_signal, ui_raw = parse_ui_screenshot(self.gemini, screenshot_bytes)
        else:
            ui_signal, ui_raw = UISignal(), ""

        # Metadata filter (best-effort)
        where = None
        if ui_signal.module_guess:
            # if your PDFs have module tags in future, add them to metadata and filter here
            where = None

        # Query augmentation
        ui_terms = []
        if options.use_query_augmentation:
            if ui_signal.screen_title:
                ui_terms.append(f"screen: {ui_signal.screen_title}")
            if ui_signal.module_guess:
                ui_terms.append(f"module: {ui_signal.module_guess}")
            if ui_signal.buttons:
                ui_terms.append("buttons: " + ", ".join(ui_signal.buttons[:10]))
            if ui_signal.menu_items:
                ui_terms.append("menus: " + ", ".join(ui_signal.menu_items[:10]))

        augmented_query = question
        if ui_terms:
            augmented_query = question + "\n" + "\n".join(ui_terms)

        # Query decomposition (for complex questions)
        if options.use_query_decomposition:
            sub_questions = self.gemini.decompose_query(question)
        else:
            sub_questions = [question]

        # Hybrid retrieval (merge candidates from sub-questions)
        candidate_map: Dict[str, RetrievedChunk] = {}
        for sq in sub_questions:
            q = sq
            if ui_terms:
                q = sq + "\n" + "\n".join(ui_terms)
            partial = self.retriever.hybrid_search(
                q,
                alpha=options.hybrid_alpha,
                top_k_dense=options.top_k_dense,
                top_k_bm25=options.top_k_bm25,
                top_k=max(options.top_k_dense, options.top_k_bm25),
                where=where,
            )
            for c in partial:
                prev = candidate_map.get(c.chunk_id)
                if prev is None or c.score > prev.score:
                    candidate_map[c.chunk_id] = c

        retrieved = sorted(candidate_map.values(), key=lambda x: x.score, reverse=True)

        # Rerank
        final_chunks: List[RetrievedChunk] = retrieved
        if options.use_rerank and self.reranker is not None:
            final_chunks = self.reranker.rerank(augmented_query, retrieved[: options.top_k_dense], top_k=options.top_k_final)
        else:
            final_chunks = final_chunks[: options.top_k_final]

        # Visual match rerank (post)
        if options.use_visual_match:
            final_chunks = visual_rerank_by_images(screenshot_bytes, final_chunks, top_k=options.top_k_final)

        answer = answer_question(
            gemini=self.gemini,
            question=question,
            ui_signal=ui_signal,
            ui_raw=ui_raw,
            chunks=final_chunks,
            prompting=options.prompting,
        )

        return {
            "answer": answer,
            "ui_signal": ui_signal,
            "ui_raw": ui_raw,
            "augmented_query": augmented_query,
            "chunks": final_chunks,
        }
