from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Tuple

import fitz  # PyMuPDF
from PIL import Image


@dataclass
class ImageAsset:
    path: str
    page: int
    index: int
    width: int
    height: int


@dataclass
class PageRecord:
    source_pdf: str
    page: int
    text: str
    images: List[ImageAsset]


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def extract_pdf(
    pdf_path: str,
    out_dir: str,
    max_pages: int | None = None,
    max_images_per_page: int | None = None,
    skip_large_images_px: int = 12_000_000,
) -> List[PageRecord]:
    """Extract text per page + embedded images to disk.

    Notes:
    - Some PDFs contain very large or exotic embedded images; extraction can be slow.
    - This function is best-effort: it will skip images that fail to extract.
    """
    out_base = Path(out_dir)
    _ensure_dir(out_base)

    pdf_path_p = Path(pdf_path)
    doc = fitz.open(pdf_path)

    pdf_name = pdf_path_p.stem
    img_dir = out_base / "images" / pdf_name
    _ensure_dir(img_dir)

    pages: List[PageRecord] = []

    page_count = len(doc)
    if max_pages is not None:
        page_count = min(page_count, int(max_pages))

    for page_index in range(page_count):
        page = doc[page_index]
        text = page.get_text("text") or ""

        images: List[ImageAsset] = []
        image_list = page.get_images(full=True)
        if max_images_per_page is not None:
            image_list = image_list[: int(max_images_per_page)]
        for img_i, img in enumerate(image_list):
            xref = img[0]
            img_path = img_dir / f"page_{page_index+1:04d}_img_{img_i:02d}.png"

            # Robust extraction: use Pixmap and save to PNG
            w, h = 0, 0
            try:
                pix = fitz.Pixmap(doc, xref)
                w, h = int(pix.width), int(pix.height)

                if w > 0 and h > 0 and (w * h) > int(skip_large_images_px):
                    # Skip very large images (slow + not useful for UI screenshots)
                    pix = None  # type: ignore[assignment]
                    continue

                if pix.alpha or pix.n > 3:
                    pix = fitz.Pixmap(fitz.csRGB, pix)

                pix.save(str(img_path))
            except Exception:
                # Skip problematic images
                continue

            images.append(
                ImageAsset(
                    path=str(img_path.as_posix()),
                    page=page_index + 1,
                    index=img_i,
                    width=w,
                    height=h,
                )
            )

        pages.append(
            PageRecord(
                source_pdf=str(pdf_path_p.as_posix()),
                page=page_index + 1,
                text=text,
                images=images,
            )
        )

    doc.close()
    return pages


def ocr_image(image_path: str) -> str:
    try:
        try:
            import pytesseract  # type: ignore
        except Exception:
            return ""

        img = Image.open(image_path).convert("RGB")
        return pytesseract.image_to_string(img) or ""
    except Exception:
        return ""


def save_pages_jsonl(pages: List[PageRecord], out_jsonl: str) -> None:
    Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
    with open(out_jsonl, "w", encoding="utf-8") as f:
        for p in pages:
            f.write(
                json.dumps(
                    {
                        "source_pdf": p.source_pdf,
                        "page": p.page,
                        "text": p.text,
                        "images": [a.__dict__ for a in p.images],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )


def load_pages_jsonl(path: str) -> List[PageRecord]:
    pages: List[PageRecord] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            assets = [ImageAsset(**a) for a in obj.get("images", [])]
            pages.append(
                PageRecord(
                    source_pdf=obj.get("source_pdf", ""),
                    page=int(obj.get("page", 0)),
                    text=obj.get("text", "") or "",
                    images=assets,
                )
            )
    return pages
