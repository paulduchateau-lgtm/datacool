"""Identify an uploaded file from its bytes, never from its extension or the
client-supplied MIME type. Documents are untrusted data.

Office files (DOCX, XLSX) are ZIP archives: their table of contents is
inspected without extracting anything, to reject archive bombs and files
that only pretend to be Office documents.
"""

import io
import json
import zipfile
from dataclasses import dataclass

MAX_ZIP_ENTRIES = 5_000
MAX_ZIP_UNCOMPRESSED = 1_000_000_000  # 1 GB
MAX_ZIP_RATIO = 200


@dataclass(frozen=True)
class Sniffed:
    mime_type: str | None
    rejection: str | None = None  # stable code, safe for logs


def sniff(data: bytes, filename: str) -> Sniffed:
    if not data:
        return Sniffed(None, "empty_file")
    head = data[:16]
    if head.startswith(b"%PDF-"):
        return Sniffed("application/pdf")
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return Sniffed("image/png")
    if head.startswith(b"\xff\xd8\xff"):
        return Sniffed("image/jpeg")
    if head.startswith((b"II*\x00", b"MM\x00*")):
        return Sniffed("image/tiff")
    if head.startswith(b"PK\x03\x04"):
        return _office(data)
    return _text(data, filename.lower())


def _office(data: bytes) -> Sniffed:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
    except zipfile.BadZipFile:
        return Sniffed(None, "corrupt_archive")
    if len(infos) > MAX_ZIP_ENTRIES:
        return Sniffed(None, "archive_too_many_entries")
    total = sum(i.file_size for i in infos)
    packed = max(1, sum(i.compress_size for i in infos))
    if total > MAX_ZIP_UNCOMPRESSED or total / packed > MAX_ZIP_RATIO:
        return Sniffed(None, "archive_bomb_suspected")
    names = {i.filename for i in infos}
    if "[Content_Types].xml" not in names:
        return Sniffed(None, "unsupported_archive")
    if any(n.startswith("word/") for n in names):
        return Sniffed("application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    if any(n.startswith("xl/") for n in names):
        return Sniffed("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    return Sniffed(None, "unsupported_office_format")


def _text(data: bytes, name: str) -> Sniffed:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return Sniffed(None, "unsupported_format")
    if "\x00" in text:
        return Sniffed(None, "unsupported_format")
    if name.endswith(".json"):
        try:
            json.loads(text)
        except json.JSONDecodeError:
            return Sniffed(None, "invalid_json")
        return Sniffed("application/json")
    if name.endswith(".csv"):
        return Sniffed("text/csv")
    if name.endswith((".md", ".markdown")):
        return Sniffed("text/markdown")
    return Sniffed("text/plain")
