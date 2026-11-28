"""Restoration of files: TXT and Markdown as text, DOCX paragraph by
paragraph (formatting of a restored paragraph is reduced to its first run)."""

import io
from collections.abc import Callable

import docx

from cloak.extraction.text import decode
from cloak.restoration.service import Restored

TEXT_TYPES = {"text/plain", "text/markdown"}
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def restore_file(mime: str, data: bytes, restore: Callable[[str], Restored]) -> tuple[bytes, Restored]:
    if mime in TEXT_TYPES:
        result = restore(decode(data))
        return result.text.encode(), result
    if mime == DOCX:
        return _docx(data, restore)
    raise ValueError("unsupported_format")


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
