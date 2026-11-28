"""Normalised representation shared by every document connector.

A document becomes a list of fragments (paragraph, title, table cell, OCR
line), each with its provenance. Detection runs fragment by fragment, and the
export is rebuilt from fragments, never from the original file: metadata,
comments, macros and embedded objects cannot leak through.
"""

import json
from dataclasses import asdict, dataclass, field
from typing import Protocol


@dataclass
class Fragment:
    text: str
    page: int | None = None
    kind: str = "paragraph"  # title | paragraph | table_cell | ocr_line | header | json_value
    bbox: tuple[float, float, float, float] | None = None
    table: int | None = None
    row: int | None = None
    column: int | None = None
    sheet: str | None = None
    json_path: str | None = None
    ocr_confidence: float | None = None
    # Structured data (CSV, XLSX, JSON): column identity and original type.
    column_key: str | None = None  # header text, or JSON path with [*] for indices
    value_type: str | None = None  # string | number | date | bool | null | empty


@dataclass
class Unprocessed:
    """An element seen but not analysed. ``code`` is stable and safe to log:
    image, page_not_processed, ocr_low_confidence, metadata, comments,
    tracked_changes, header_footer, embedded_object."""

    code: str
    page: int | None = None
    count: int = 1


@dataclass
class NormalisedDocument:
    fragments: list[Fragment] = field(default_factory=list)
    unprocessed: list[Unprocessed] = field(default_factory=list)
    page_count: int | None = None
    ocr_engine: str | None = None
    # Structured files: how to rebuild them ({"kind": "csv", "delimiter": ";"}...).
    structure: dict | None = None

    def to_json(self) -> bytes:
        return json.dumps(asdict(self), ensure_ascii=False).encode()

    @classmethod
    def from_json(cls, data: bytes) -> "NormalisedDocument":
        raw = json.loads(data)
        return cls(
            fragments=[Fragment(**f) for f in raw["fragments"]],
            unprocessed=[Unprocessed(**u) for u in raw["unprocessed"]],
            page_count=raw.get("page_count"),
            ocr_engine=raw.get("ocr_engine"),
            structure=raw.get("structure"),
        )


class Connector(Protocol):
    mime_types: tuple[str, ...]

    def extract(self, data: bytes) -> NormalisedDocument: ...
