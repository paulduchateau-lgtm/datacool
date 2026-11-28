"""CSV: header row, one fragment per cell. The delimiter and the encoding are
kept to rebuild the file. Cells a spreadsheet would run as formulas are
reported: the export neutralises them."""

import csv
import io

from datacool.extraction.text import decode
from datacool.ingestion.interfaces import Fragment, NormalisedDocument, Unprocessed
from datacool.structured.values import looks_like_formula, text_of

MAX_ROWS = 200_000
MAX_COLUMNS = 500
csv.field_size_limit(1_000_000)


def extract(data: bytes) -> NormalisedDocument:
    content = decode(data)
    delimiter = _delimiter(content[:8192])
    rows = csv.reader(io.StringIO(content, newline=""), delimiter=delimiter)
    out = NormalisedDocument(structure={"kind": "csv", "delimiter": delimiter})
    headers: list[str] = []
    formulas = truncated = 0
    for r, row in enumerate(rows):
        if r > MAX_ROWS:
            truncated += 1
            continue
        if r == 0:
            headers = [h.strip() or f"colonne_{c + 1}" for c, h in enumerate(row[:MAX_COLUMNS])]
            out.fragments += [Fragment(text=h, kind="header", table=0, row=0, column=c, column_key=h,
                                       value_type="string") for c, h in enumerate(headers)]
            continue
        for c, cell in enumerate(row[:MAX_COLUMNS]):
            text, kind = text_of(cell)
            formulas += looks_like_formula(text)
            key = headers[c] if c < len(headers) else f"colonne_{c + 1}"
            out.fragments.append(Fragment(text=text, kind="table_cell", table=0, row=r, column=c, column_key=key,
                                          value_type=kind))
    if formulas:
        out.unprocessed.append(Unprocessed("formula_injection", count=formulas))
    if truncated:
        out.unprocessed.append(Unprocessed("rows_not_processed", count=truncated))
    return out


def _delimiter(sample: str) -> str:
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        first = sample.splitlines()[0] if sample else ""
        return max(",;\t|", key=first.count)
