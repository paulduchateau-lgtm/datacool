"""Restoration of files: TXT and Markdown as text, DOCX paragraph by
paragraph (formatting of a restored paragraph is reduced to its first run)."""

import io
from collections.abc import Callable

import docx

from datacool.extraction.text import decode
from datacool.restoration.service import Restored

TEXT_TYPES = {"text/plain", "text/markdown"}
CSV, JSON = "text/csv", "application/json"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def restore_file(mime: str, data: bytes, restore: Callable[[str], Restored]) -> tuple[bytes, Restored]:
    if mime in TEXT_TYPES:
        result = restore(decode(data))
        return result.text.encode(), result
    if mime == DOCX:
        return _docx(data, restore)
    if mime == CSV:
        return _csv(data, restore)
    if mime == JSON:
        return _json(data, restore)
    raise ValueError("unsupported_format")


def _merge(total: Restored, part: Restored) -> str:
    total.replaced += part.replaced
    total.issues += part.issues
    return part.text


def _csv(data: bytes, restore: Callable[[str], Restored]) -> tuple[bytes, Restored]:
    import csv
    import io

    from datacool.extraction.csv_connector import _delimiter

    content, total = decode(data), Restored(text="")
    delimiter = _delimiter(content[:8192])
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=delimiter, lineterminator="\n")
    for row in csv.reader(io.StringIO(content, newline=""), delimiter=delimiter):
        writer.writerow([_merge(total, restore(cell)) if cell else cell for cell in row])
    return buf.getvalue().encode(), total


def _json(data: bytes, restore: Callable[[str], Restored]) -> tuple[bytes, Restored]:
    import json

    total = Restored(text="")

    def walk(node):  # type: ignore[no-untyped-def]
        if isinstance(node, dict):
            return {k: walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return _merge(total, restore(node)) if isinstance(node, str) else node

    return json.dumps(walk(json.loads(decode(data))), ensure_ascii=False, indent=2).encode(), total


def _docx(data: bytes, restore: Callable[[str], Restored]) -> tuple[bytes, Restored]:
    document = docx.Document(io.BytesIO(data))
    total = Restored(text="")
    paragraphs = list(document.paragraphs)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                paragraphs += cell.paragraphs
    for section in document.sections:
        paragraphs += section.header.paragraphs + section.footer.paragraphs
    for p in paragraphs:
        if not p.runs:
            continue
        original = "".join(r.text for r in p.runs)
        result = restore(original)
        total.replaced += result.replaced
        total.issues += result.issues
        if result.text != original:
            p.runs[0].text = result.text
            for run in p.runs[1:]:
                run.text = ""
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue(), total
