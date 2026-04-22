from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class UISignal:
    screen_title: Optional[str] = None
    module_guess: Optional[str] = None
    buttons: Optional[List[str]] = None
    menu_items: Optional[List[str]] = None
    visible_text: Optional[str] = None


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    score: float
    metadata: Dict[str, Any]
    image_paths: List[str]


@dataclass
class PipelineOptions:
    indexing_strategy: str = "vlm"  # text|ocr|vlm
    hybrid_alpha: float = 0.5
    use_vision_analysis: bool = True
    use_query_augmentation: bool = True
    use_query_decomposition: bool = True
    use_rerank: bool = True
    use_visual_match: bool = True
    prompting: str = "cot"  # direct|cot
    top_k_dense: int = 20
    top_k_bm25: int = 20
    top_k_final: int = 5
