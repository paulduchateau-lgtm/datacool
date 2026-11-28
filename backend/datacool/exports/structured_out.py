"""Rebuild CSV, XLSX and JSON from transformed cells.

- CSV: same delimiter, UTF-8, header kept; cells a spreadsheet would run as
  formulas are prefixed with an apostrophe (formula injection).
- XLSX: a new, clean workbook: visible data only, values only, no comments,
  macros, hidden sheets, links, images or properties; text written as text
  (never as formulas).
- JSON: same structure, keys and order; numbers stay numbers when the
  transformation kept them numeric.
"""

import csv
import io
import json
from collections import defaultdict
from datetime import date

import openpyxl

from datacool.extraction.json_connector import walk
from datacool.extraction.text import decode
from datacool.ingestion.interfaces import Fragment, NormalisedDocument
from datacool.structured.values import looks_like_formula
from datacool.transformations import numbers

EXTENSIONS = {"csv": "csv", "xlsx": "xlsx", "json": "json"}
NUMERIC_KEPT = {"keep", "round", "scale", "shift"}


def build(nd: NormalisedDocument, texts: list[str], original: bytes) -> tuple[bytes, int]:
    """(file bytes, number of formula-like cells neutralised)."""
    kind = (nd.structure or {}).get("kind")
    if kind == "csv":
        return _csv(nd, texts)
    if kind == "xlsx":
        return _xlsx(nd, texts)
    return _json(nd, texts, original), 0


def _grid(nd: NormalisedDocument, texts: list[str], table: int | None) -> dict[int, dict[int, str]]:
    rows: dict[int, dict[int, str]] = defaultdict(dict)
    for f, t in zip(nd.fragments, texts, strict=True):
        if f.kind in ("header", "table_cell") and f.table == table:
            rows[f.row or 0][f.column or 0] = t
    return rows


def _csv(nd: NormalisedDocument, texts: list[str]) -> tuple[bytes, int]:
    rows, neutralised = _grid(nd, texts, 0), 0
    width = max((max(r) + 1 for r in rows.values() if r), default=0)
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=nd.structure.get("delimiter", ","), lineterminator="\n")
    for r in sorted(rows):
        line = []
        for c in range(width):
            value = rows[r].get(c, "")
            if looks_like_formula(value):
                value, neutralised = "'" + value, neutralised + 1
            line.append(value)
        writer.writerow(line)
    return buf.getvalue().encode("utf-8"), neutralised


def _xlsx(nd: NormalisedDocument, texts: list[str]) -> tuple[bytes, int]:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    wb.properties.creator, wb.properties.lastModifiedBy = "Datacool", None
    by_table: dict[int, list[tuple[Fragment, str]]] = defaultdict(list)
    for f, t in zip(nd.fragments, texts, strict=True):
        if f.kind in ("header", "table_cell"):
            by_table[f.table or 0].append((f, t))
    neutralised = 0
    for index, cells in sorted(by_table.items()):
        ws = wb.create_sheet(title=(cells[0][0].sheet or f"Feuille{index + 1}")[:31])
        for f, t in cells:
            cell = ws.cell(row=(f.row or 0) + 1, column=(f.column or 0) + 1)
            cell.value = _typed(f, t)
            if isinstance(cell.value, str):
                cell.data_type = "s"  # never a formula, whatever the text starts with
                neutralised += looks_like_formula(t)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue(), neutralised


def _json(nd: NormalisedDocument, texts: list[str], original: bytes) -> bytes:
    leaves = iter([(f, t) for f, t in zip(nd.fragments, texts, strict=True) if f.kind == "json_value"])

    def rebuild(node):  # type: ignore[no-untyped-def]
        if isinstance(node, dict):
            return {k: rebuild(v) for k, v in node.items()}
        if isinstance(node, list):
            return [rebuild(v) for v in node]
        f, t = next(leaves)
        return _typed(f, t)

    doc = json.loads(decode(original))
    list(walk(doc))  # same traversal limits as the extraction
    return json.dumps(rebuild(doc), ensure_ascii=False, indent=nd.structure.get("indent", 2)).encode() + b"\n"


def _typed(f: Fragment, text: str) -> object:
    """Back to the original type when the transformed text still fits it."""
    if f.value_type == "null" and text == "":
        return None
    if f.value_type == "bool" and text in ("true", "false"):
        return text == "true"
    if f.value_type == "number":
        value = numbers.parse(text)
        if value is not None and text.strip() and text.strip()[0] in "-0123456789":
            return int(value) if value == value.to_integral_value() and "." not in text and "," not in text else float(value)
    if f.value_type == "date" and f.kind == "table_cell":
        try:
            return date.fromisoformat(text)
        except ValueError:
            return text
    return text
