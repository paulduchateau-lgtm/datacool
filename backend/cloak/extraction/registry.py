from cloak.extraction import docx_connector, image, pdf, text
from cloak.ingestion.interfaces import NormalisedDocument

# Structured formats are Phase 4: they are imported but not processed yet.
PHASE_4 = {
    "text/csv",
    "application/json",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


class FormatNotSupportedYet(Exception):
    pass


def extract(mime_type: str, data: bytes, languages: tuple[str, ...] = ("fr",)) -> NormalisedDocument:
    if mime_type in ("text/plain", "text/markdown"):
        return text.extract(data)
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return docx_connector.extract(data)
    if mime_type == "application/pdf":
        return pdf.extract(data, languages)
    if mime_type in ("image/png", "image/jpeg", "image/tiff"):
        return image.extract(data, languages)
    raise FormatNotSupportedYet(mime_type)
