from datacool.extraction import csv_connector, docx_connector, image, json_connector, pdf, text, xlsx_connector
from datacool.ingestion.interfaces import NormalisedDocument

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
STRUCTURED = {"text/csv", "application/json", XLSX}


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
    if mime_type == "text/csv":
        return csv_connector.extract(data)
    if mime_type == XLSX:
        return xlsx_connector.extract(data)
    if mime_type == "application/json":
        return json_connector.extract(data)
    raise FormatNotSupportedYet(mime_type)
