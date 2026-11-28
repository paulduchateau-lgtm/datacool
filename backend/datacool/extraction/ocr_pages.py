"""Turn an image (scanned page, picture file) into OCR fragments."""

from PIL import Image

from datacool.ingestion.interfaces import Fragment, NormalisedDocument, Unprocessed
from datacool.ocr import get_engine

# Below this confidence a line is reported as an illegible zone: its content
# could hide sensitive data that detection never saw.
LOW_CONFIDENCE = 0.5
# Refuse decompression bombs (default Pillow limit is 89 Mpx).
Image.MAX_IMAGE_PIXELS = 60_000_000


def ocr_image(out: NormalisedDocument, image: Image.Image, page: int | None, languages: tuple[str, ...]) -> None:
    engine = get_engine()
    if engine is None:
        out.unprocessed.append(Unprocessed("page_not_processed", page=page))
        return
    out.ocr_engine = engine.name
    try:
        lines = engine.recognize(image, languages)
    except RuntimeError:
        out.unprocessed.append(Unprocessed("page_not_processed", page=page))
        return
    low = 0
    for line in lines:
        if line.confidence < LOW_CONFIDENCE:
            low += 1
            continue  # never exported: the zone is reported instead
        out.fragments.append(Fragment(text=line.text, page=page, kind="ocr_line", bbox=line.bbox,
                                      ocr_confidence=round(line.confidence, 3)))
    if low:
        out.unprocessed.append(Unprocessed("ocr_low_confidence", page=page, count=low))
    if not lines:
        out.unprocessed.append(Unprocessed("ocr_no_text", page=page))
