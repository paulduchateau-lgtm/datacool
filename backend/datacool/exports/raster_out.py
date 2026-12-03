"""PDF, scans and images in their own format: each page is redrawn as an
image, detected values are covered by a box carrying their replacement, and
(PDF only) an invisible text layer holds the protected text so it can still
be selected and read by an AI (decision of Paul, 1 Dec. 2026).

Nothing of the original file is carried over: no text objects, fonts,
metadata, annotations, forms, attachments or scripts. Only pixels.

What gets covered on a page:
- native text page: every occurrence of each replaced value, located with
  PDFium's character boxes; images on the page (logos, signatures, stamps:
  never analysed) are covered too;
- scanned page or image file: the replaced part of each OCR line, widened to
  whole words; and every line the OCR reads at export time that is not a
  line Datacool analysed (low-confidence zones).

The caller checks the text layer, and the pixels when an OCR engine is
available (``visual_text``): a value still readable blocks the file.
"""

import io
import re
from dataclasses import dataclass

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
from PIL import Image, ImageDraw, ImageFont

from datacool.ingestion.interfaces import Fragment
from datacool.ocr import get_engine

SCALE = 2  # 144 dpi: readable, files stay reasonable
PAD = 2
BOX_FILL = (255, 255, 255)
BOX_EDGE = (120, 120, 120)
INK = (20, 38, 31)
IMAGE_FILL = (232, 232, 232)
IMAGES = {"image/png": ("png", "PNG"), "image/jpeg": ("jpg", "JPEG"), "image/tiff": ("tiff", "TIFF")}


@dataclass
class Page:
    image: Image.Image
    width_pt: float
    height_pt: float
    text: list[str]  # protected text of the page, for the invisible layer


def supported(mime: str | None) -> bool:
    return mime == "application/pdf" or mime in IMAGES


def build(mime: str, original: bytes, fragments: list[Fragment], texts: list[str],
          spans: list[list[tuple[int, int, str]]], languages: tuple[str, ...]) -> tuple[bytes, str, list[Image.Image]]:
    """(file bytes, extension, page images for the visual check)."""
    items = list(zip(fragments, texts, spans, strict=True))
    if mime in IMAGES:
        image = Image.open(io.BytesIO(original))
        image.load()
        page = _ocr_page(image.convert("RGB"), items, languages)  # one image: every fragment is on it
        extension, kind = IMAGES[mime]
        out = io.BytesIO()
        page.image.save(out, kind, **({"quality": 90} if kind == "JPEG" else {}))
        return out.getvalue(), extension, [page.image]
    pdf = pdfium.PdfDocument(original)
    pages = []
    for index in range(len(pdf)):
        number = index + 1
        on_page = [i for i in items if i[0].page == number]
        page = pdf[index]
        if any(f.kind == "ocr_line" for f, _, _ in on_page):
            width, height = page.get_size()
            image = page.render(scale=SCALE, draw_annots=False).to_pil().convert("RGB")
            redrawn = _ocr_page(image, on_page, languages)
            pages.append(Page(redrawn.image, width, height, redrawn.text))
        else:
            pages.append(_native_page(page, on_page))
    return _pdf(pages), "pdf", [p.image for p in pages]


# -- native text pages --


def _native_page(page: "pdfium.PdfPage", items: list[tuple[Fragment, str, list]]) -> Page:  # type: ignore[type-arg]
    width, height = page.get_size()
    image = page.render(scale=SCALE, draw_annots=False, may_draw_forms=False).to_pil().convert("RGB")
    draw = ImageDraw.Draw(image)
    for obj in page.get_objects(filter=(pdfium_c.FPDF_PAGEOBJ_IMAGE,)):
        left, bottom, right, top = obj.get_pos()
        draw.rectangle(_px(left, top, right, bottom, height), fill=IMAGE_FILL)
    textpage = page.get_textpage()
    raw = textpage.get_text_range()
    if len(raw) != textpage.count_chars():
        raw = "".join(textpage.get_text_range(i, 1) or " " for i in range(textpage.count_chars()))
    flat, index = _normalise(raw)
    for fragment, _text, spans in items:
        for start, end, replacement in spans:
            needle, _ = _normalise(fragment.text[start:end])
            needle = needle.strip()
            if not needle:
                continue
            for match in re.finditer(re.escape(needle), flat):
                chars = index[match.start():match.end()]
                for box in _line_boxes(textpage, chars):
                    _cover(draw, _px(*box, height), replacement)
    return Page(image, width, height, [t for _, t, _ in items])


def _normalise(text: str) -> tuple[str, list[int]]:
    """Whitespace runs collapsed to one space (lines joined by pypdf at
    extraction, broken by PDFium here); ``index`` maps back to char indices."""
    out, index, space = [], [], False
    for i, ch in enumerate(text):
        if ch.isspace():
            if not space:
                out.append(" ")
                index.append(i)
            space = True
            continue
        space = False
        out.append(ch.casefold())
        index.append(i)
    return "".join(out), index


def _line_boxes(textpage, chars: list[int]) -> list[tuple[float, float, float, float]]:  # type: ignore[no-untyped-def]
    """Character boxes merged per visual line: (left, top, right, bottom) in points."""
    lines: list[list[float]] = []
    for i in chars:
        try:
            left, bottom, right, top = textpage.get_charbox(i, loose=True)
        except pdfium.PdfiumError:
            continue
        if right - left <= 0:
            continue
        for line in lines:
            if abs(line[1] - top) < (top - bottom) * 0.5:
                line[0], line[2] = min(line[0], left), max(line[2], right)
                line[1], line[3] = max(line[1], top), min(line[3], bottom)
                break
        else:
            lines.append([left, top, right, bottom])
    return [tuple(line) for line in lines]  # type: ignore[misc]


def _px(left: float, top: float, right: float, bottom: float, height: float) -> tuple[int, int, int, int]:
    return (int(left * SCALE) - PAD, int((height - top) * SCALE) - PAD,
            int(right * SCALE) + PAD, int((height - bottom) * SCALE) + PAD)


# -- scanned pages and image files --


def _ocr_page(image: Image.Image, items: list[tuple[Fragment, str, list]], languages: tuple[str, ...]) -> Page:  # type: ignore[type-arg]
    width, height = image.size
    draw = ImageDraw.Draw(image)
    engine = get_engine()
    # Read the page again: exact character boxes, and the lines never analysed.
    lines = engine.recognize(image, languages) if engine is not None else []
    analysed = []

    def px(b: tuple[float, float, float, float], pad: int) -> tuple[int, int, int, int]:
        x, y, w, h = b
        return (int(x * width) - pad, int(y * height) - pad, int((x + w) * width) + pad, int((y + h) * height) + pad)

    for fragment, _text, spans in items:
        if fragment.bbox is None:
            continue
        analysed.append(fragment.bbox)
        same = next((ln for ln in lines if ln.text == fragment.text and ln.bbox and _overlap(ln.bbox, fragment.bbox)), None)
        for start, end, replacement in spans:
            start, end = _whole_words(fragment.text, start, end)
            exact = same.range_box(start, end) if same is not None and same.range_box is not None else None
            if exact is not None:
                _cover(draw, px(exact, PAD + 2), replacement)
                continue
            # Estimate from the line box, widened by one character each side.
            x, y, w, h = fragment.bbox
            n = max(len(fragment.text), 1)
            a, b = max(start - 1, 0), min(end + 1, n)
            _cover(draw, px((x + w * a / n, y, w * (b - a) / n, h), PAD + 2), replacement)
    for line in lines:
        if line.bbox and not any(_overlap(line.bbox, b) for b in analysed):
            draw.rectangle(px(line.bbox, PAD), fill=IMAGE_FILL)
    return Page(image, width, height, [t for _, t, _ in items])


def _whole_words(text: str, start: int, end: int) -> tuple[int, int]:
    while start > 0 and not text[start - 1].isspace():
        start -= 1
    while end < len(text) and not text[end].isspace():
        end += 1
    return start, end


def _overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    return ix * iy > 0.5 * min(aw * ah, bw * bh)


# -- drawing --


def _cover(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str) -> None:
    left, top, right, bottom = box
    draw.rectangle(box, fill=BOX_FILL, outline=BOX_EDGE, width=1)
    height = max(bottom - top - 4, 6)
    size = height
    font = ImageFont.load_default(size=size)
    while size > 6 and draw.textlength(text, font=font) > (right - left - 4):
        size -= 1
        font = ImageFont.load_default(size=size)
    draw.text((left + 2, top + (bottom - top - size) / 2), text, font=font, fill=INK)


def _pdf(pages: list[Page]) -> bytes:
    """Image pages plus an invisible text layer (reportlab, render mode 3)."""
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    out = io.BytesIO()
    c = canvas.Canvas(out, pageCompression=1, invariant=1)
    c.setAuthor("")
    c.setTitle("")
    c.setCreator("Datacool")
    c.setProducer("Datacool")
    for page in pages:
        c.setPageSize((page.width_pt, page.height_pt))
        buf = io.BytesIO()
        page.image.save(buf, "JPEG", quality=85)
        buf.seek(0)
        c.drawImage(ImageReader(buf), 0, 0, width=page.width_pt, height=page.height_pt)
        text = c.beginText(18, page.height_pt - 18)
        text.setTextRenderMode(3)  # invisible: selectable and readable, not drawn
        text.setFont("Helvetica", 8)
        for block in page.text:
            for line in block.splitlines() or [""]:
                text.textLine(line)
        c.drawText(text)
        c.showPage()
    c.save()
    return out.getvalue()


def visual_text(images: list[Image.Image], languages: tuple[str, ...]) -> str | None:
    """What a reader can still see in the produced pixels, or None without OCR."""
    engine = get_engine()
    if engine is None:
        return None
    return "\n".join(line.text for image in images for line in engine.recognize(image, languages))
