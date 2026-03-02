from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

import google.generativeai as genai
from PIL import Image


class GeminiClient:
    def __init__(self, api_key: str, text_model: str, vision_model: str):
        genai.configure(api_key=api_key)
        self._text = genai.GenerativeModel(text_model)
        self._vision = genai.GenerativeModel(vision_model)

    def generate_text(self, prompt: str) -> str:
        resp = self._text.generate_content(prompt)
        return getattr(resp, "text", "") or ""

    def describe_image(self, image: Image.Image, prompt: str) -> str:
        resp = self._vision.generate_content([prompt, image])
        return getattr(resp, "text", "") or ""

    def extract_json(self, text: str) -> Dict[str, Any]:
        """Best-effort JSON extraction from model output."""
        text = text.strip()
        if not text:
            return {}

        # Try fenced code block
        m = re.search(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                pass

        # Try first {...}
        m = re.search(r"(\{.*\})", text, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                return {}

        return {}

    def decompose_query(self, question: str) -> List[str]:
        prompt = (
            "Bạn là trợ lý tách câu hỏi. Hãy tách câu hỏi phức tạp thành các câu hỏi con ngắn gọn. "
            "Trả về JSON đúng format: {\"sub_questions\": [\"...\", ...]}. "
            f"\n\nCâu hỏi: {question}"
        )
        txt = self.generate_text(prompt)
        data = self.extract_json(txt)
        sub = data.get("sub_questions") if isinstance(data, dict) else None
        if isinstance(sub, list) and all(isinstance(x, str) for x in sub) and sub:
            return [s.strip() for s in sub if s.strip()]
        return [question]
