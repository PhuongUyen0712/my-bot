from __future__ import annotations

from typing import List, Tuple

from .llm_gemini import GeminiClient
from .types import RetrievedChunk, UISignal


def build_context(chunks: List[RetrievedChunk], max_chars: int = 12000) -> str:
    parts = []
    total = 0
    for c in chunks:
        src = c.metadata.get("source_pdf", "")
        page = c.metadata.get("page", "")
        header = f"[SOURCE: {src} | page: {page} | id: {c.chunk_id} | score: {c.score:.4f}]"
        block = header + "\n" + c.text.strip()
        if total + len(block) > max_chars:
            break
        parts.append(block)
        total += len(block)
    return "\n\n---\n\n".join(parts)


def answer_question(
    gemini: GeminiClient,
    question: str,
    ui_signal: UISignal,
    ui_raw: str,
    chunks: List[RetrievedChunk],
    prompting: str = "cot",
) -> str:
    context = build_context(chunks)

    ui_summary = {
        "screen_title": ui_signal.screen_title,
        "module_guess": ui_signal.module_guess,
        "buttons": ui_signal.buttons or [],
        "menu_items": ui_signal.menu_items or [],
        "visible_text": ui_signal.visible_text,
    }

    if prompting == "direct":
        prompt = f"""
Bạn là trợ lý hướng dẫn sử dụng ứng dụng ClassIn.
Hãy trả lời đúng theo tài liệu, không bịa. Nếu thiếu thông tin, hãy hỏi lại.

CÂU HỎI: {question}

UI (JSON trích xuất): {ui_summary}

NGỮ CẢNH TÀI LIỆU:
{context}

YÊU CẦU:
- Trả lời tiếng Việt.
- Hướng dẫn từng bước, gắn với UI hiện tại.
- Cuối câu trả lời, liệt kê 1-3 nguồn (pdf + trang).
""".strip()
    else:
        # CoT-style but request final only
        prompt = f"""
Bạn là trợ lý hướng dẫn sử dụng ứng dụng ClassIn.
Nhiệm vụ: trả lời dựa trên tài liệu và UI hiện tại.

QUY TẮC:
- Hãy suy nghĩ từng bước *ở nội bộ*, nhưng CHỈ xuất ra câu trả lời cuối cùng.
- Không bịa thông tin; nếu không đủ ngữ cảnh thì hỏi lại 1-2 câu để làm rõ.

CÂU HỎI: {question}

UI (JSON trích xuất): {ui_summary}
UI (raw model output): {ui_raw}

NGỮ CẢNH TÀI LIỆU:
{context}

ĐẦU RA MONG MUỐN:
1) Xác định đúng màn hình/chức năng (dựa vào UI).
2) Hướng dẫn 5-10 bước thao tác cụ thể.
3) Nêu lưu ý/điều kiện (nếu có).
4) Trích nguồn: liệt kê các (pdf, trang).
""".strip()

    return gemini.generate_text(prompt)
