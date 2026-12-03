import functools
import os
from collections.abc import Callable
import shutil
import sys
from dataclasses import dataclass
from typing import Protocol

from PIL import Image


@dataclass(frozen=True)
class OcrLine:
    text: str
    confidence: float
    # Normalised box (x, y, width, height), origin top-left, values in [0, 1].
    bbox: tuple[float, float, float, float] | None = None
    # Exact box of characters [start, end) of ``text``, same convention as bbox,
    # when the engine knows it (Apple Vision). Used to cover values on scans.
    range_box: Callable[[int, int], tuple[float, float, float, float] | None] | None = None


class OcrEngine(Protocol):
    name: str

    def recognize(self, image: Image.Image, languages: tuple[str, ...]) -> list[OcrLine]: ...


@functools.cache
def get_engine() -> OcrEngine | None:
    """Best engine available locally, or None. ``DATACOOL_OCR_ENGINE`` forces a
    choice (apple, tesseract, none)."""
    forced = os.environ.get("DATACOOL_OCR_ENGINE", "").lower()
    if forced == "none":
        return None
    if forced in ("", "apple") and sys.platform == "darwin":
        try:
            from datacool.ocr.apple import AppleVisionEngine

            return AppleVisionEngine()
        except ImportError:
            if forced == "apple":
                raise
    if forced in ("", "tesseract") and shutil.which("tesseract"):
        from datacool.ocr.tesseract import TesseractEngine

        return TesseractEngine()
    return None
