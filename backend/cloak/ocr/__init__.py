"""Local OCR engines. Apple Vision on macOS, Tesseract when its binary is
installed (Docker image). No engine downloads anything at run time."""

from cloak.ocr.engine import OcrEngine, OcrLine, get_engine

__all__ = ["OcrEngine", "OcrLine", "get_engine"]
