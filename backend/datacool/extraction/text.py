"""Plain text and Markdown: one fragment per paragraph (blank-line separated).
Markdown syntax is kept as is, since the export format is Markdown."""

import re

from datacool.ingestion.interfaces import Fragment, NormalisedDocument


def decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def extract(data: bytes) -> NormalisedDocument:
    content = decode(data).replace("\r\n", "\n").replace("\r", "\n")
    fragments = []
    for block in re.split(r"\n\s*\n", content):
        if block.strip():
            kind = "title" if block.lstrip().startswith("#") else "paragraph"
            fragments.append(Fragment(text=block.strip("\n"), kind=kind))
    return NormalisedDocument(fragments=fragments)
