"""Contract for document connectors (PDF, DOCX, XLSX, CSV, JSON, images).
No implementation yet (Phase 3)."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Fragment:
    """A piece of normalised content with its provenance."""

    text: str
    page: int | None = None
    kind: str = "paragraph"  # title | paragraph | table_cell | ocr_line
    bbox: tuple[float, float, float, float] | None = None
    sheet: str | None = None
    row: int | None = None
    column: int | None = None
    json_path: str | None = None
    ocr_confidence: float | None = None


@dataclass
class NormalisedDocument:
    fragments: list[Fragment] = field(default_factory=list)
    # Elements seen but not analysed: images, signatures, charts, hidden sheets...
    unprocessed: list[dict] = field(default_factory=list)


class Connector(Protocol):
    mime_types: tuple[str, ...]

    def extract(self, data: bytes) -> NormalisedDocument: ...
