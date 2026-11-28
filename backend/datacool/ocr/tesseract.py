"""Tesseract through its command-line binary (installed in the Docker image
with the French model). Input goes through stdin, output through stdout: no
temporary file holds the page image."""

import csv
import io
import subprocess

from PIL import Image

from datacool.ocr.engine import OcrLine

_LANGS = {"fr": "fra", "en": "eng"}


class TesseractEngine:
    name = "tesseract"

    def recognize(self, image: Image.Image, languages: tuple[str, ...]) -> list[OcrLine]:
        buf = io.BytesIO()
        image.convert("RGB").save(buf, "PNG")
        lang = "+".join(_LANGS.get(lang, "fra") for lang in languages) or "fra"
        proc = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", lang, "--psm", "3", "tsv"],
            input=buf.getvalue(), capture_output=True, timeout=120, check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError("ocr_failed")
        return _lines(proc.stdout.decode("utf-8", "replace"), image.width, image.height)


def _lines(tsv: str, width: int, height: int) -> list[OcrLine]:
    """Group Tesseract words into lines, averaging word confidence."""
    groups: dict[tuple[str, str, str], list[dict]] = {}
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row.get("level") == "5" and (row.get("text") or "").strip():
            groups.setdefault((row["block_num"], row["par_num"], row["line_num"]), []).append(row)
    lines = []
    for words in groups.values():
        left = min(int(w["left"]) for w in words)
        top = min(int(w["top"]) for w in words)
        right = max(int(w["left"]) + int(w["width"]) for w in words)
        bottom = max(int(w["top"]) + int(w["height"]) for w in words)
        conf = sum(max(0.0, float(w["conf"])) for w in words) / len(words) / 100
        lines.append(OcrLine(" ".join(w["text"] for w in words), conf,
                             (left / width, top / height, (right - left) / width, (bottom - top) / height)))
    return lines
