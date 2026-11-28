"""Picture files (PNG, JPEG, TIFF): OCR only. The picture itself (faces,
logos, signatures) is never exported, which is reported."""

import io

from PIL import Image, ImageOps

from datacool.extraction.ocr_pages import ocr_image
from datacool.ingestion.interfaces import NormalisedDocument, Unprocessed


def extract(data: bytes, languages: tuple[str, ...]) -> NormalisedDocument:
    out = NormalisedDocument(page_count=1)
    with Image.open(io.BytesIO(data)) as img:
        img.load()
        has_exif = bool(img.getexif())
        image = ImageOps.exif_transpose(img)
    ocr_image(out, image, 1, languages)
    out.unprocessed.append(Unprocessed("image", page=1))
    if has_exif:
        out.unprocessed.append(Unprocessed("metadata"))
    return out
