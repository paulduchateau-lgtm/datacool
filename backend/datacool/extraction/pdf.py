"""PDF: native text when the page has a text layer, OCR otherwise. Mixed
documents are handled page by page.

pypdf reads the text layer; pypdfium2 renders pages for OCR and counts image
objects. Neither executes JavaScript or fetches remote content.
"""

import io
import re

import pypdf
import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c

from datacool.extraction.ocr_pages import ocr_image
from datacool.ingestion.interfaces import Fragment, NormalisedDocument, Unprocessed

# A page with fewer native characters than this is treated as scanned.
MIN_NATIVE_CHARS = 25
RENDER_SCALE = 3  # 216 dpi
MAX_PAGES = 2_000


def extract(data: bytes, languages: tuple[str, ...]) -> NormalisedDocument:
    reader = pypdf.PdfReader(io.BytesIO(data))
    rendered = pdfium.PdfDocument(data)
    out = NormalisedDocument(page_count=len(reader.pages))
    for index, page in enumerate(reader.pages[:MAX_PAGES]):
        number = index + 1
        native = (page.extract_text() or "").strip()
        images = _image_count(rendered[index])
        if len(native) >= MIN_NATIVE_CHARS:
            out.fragments.extend(Fragment(text=p, page=number) for p in _paragraphs(native))
            if images:
                out.unprocessed.append(Unprocessed("image", page=number, count=images))
        else:
            ocr_image(out, rendered[index].render(scale=RENDER_SCALE).to_pil(), number, languages)
            if images:
                out.unprocessed.append(Unprocessed("image", page=number, count=images))
        if page.get("/Annots"):
            out.unprocessed.append(Unprocessed("comments", page=number))
    if len(reader.pages) > MAX_PAGES:
        out.unprocessed.append(Unprocessed("page_not_processed", count=len(reader.pages) - MAX_PAGES))
    if reader.metadata:
        out.unprocessed.append(Unprocessed("metadata"))
    if reader.attachments or "/JavaScript" in str(reader.trailer["/Root"].get("/Names", {})):
        out.unprocessed.append(Unprocessed("embedded_object"))
    return out


def _image_count(page: "pdfium.PdfPage") -> int:
    return sum(1 for _ in page.get_objects(filter=(pdfium_c.FPDF_PAGEOBJ_IMAGE,)))


def _paragraphs(text: str) -> list[str]:
    """pypdf returns one line per visual line: join lines into paragraphs so a
    name broken across two lines is still detected."""
    paragraphs, current = [], []
    for line in (raw.strip() for raw in text.splitlines()):
        if not line:
            if current:
                paragraphs.append(" ".join(current))
                current = []
            continue
        current.append(line)
        if re.search(r"[.:;!?]$", line) or len(line) < 40:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs
