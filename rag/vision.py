from __future__ import annotations

import io
from dataclasses import asdict
from typing import Optional

from PIL import Image

from .llm_gemini import GeminiClient
from .types import UISignal


_UI_JSON_PROMPT = """
Bạn là hệ thống phân tích UI từ ảnh chụp màn hình.
Hãy trích xuất thông tin có cấu trúc từ ảnh.

YÊU CẦU:
- Trả về JSON đúng format.
- Nếu không chắc, để null hoặc []

JSON schema:
{
  "screen_title": string|null,
  "module_guess": string|null,
  "buttons": [string],
  "menu_items": [string],
  "visible_text": string|null
}
""".strip()


def parse_ui_screenshot(gemini: GeminiClient, image_bytes: bytes) -> tuple[UISignal, str]:
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    raw = gemini.describe_image(image, _UI_JSON_PROMPT)
    data = gemini.extract_json(raw)

    signal = UISignal(
        screen_title=(data.get("screen_title") if isinstance(data, dict) else None),
        module_guess=(data.get("module_guess") if isinstance(data, dict) else None),
        buttons=(data.get("buttons") if isinstance(data, dict) else None),
        menu_items=(data.get("menu_items") if isinstance(data, dict) else None),
        visible_text=(data.get("visible_text") if isinstance(data, dict) else None),
    )

    # Normalize lists
    if signal.buttons is not None:
        signal.buttons = [str(x).strip() for x in signal.buttons if str(x).strip()]
    if signal.menu_items is not None:
        signal.menu_items = [str(x).strip() for x in signal.menu_items if str(x).strip()]

    return signal, raw
