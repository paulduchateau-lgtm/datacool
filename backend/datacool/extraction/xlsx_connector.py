"""XLSX: visible sheets only, one fragment per visible cell, values (never
formulas). Hidden sheets, rows and columns, comments, images, charts,
external links and properties are reported and never exported."""

import io

import openpyxl
from openpyxl.utils import get_column_letter

from datacool.ingestion.interfaces import Fragment, NormalisedDocument, Unprocessed
from datacool.structured.values import looks_like_formula, text_of

MAX_CELLS = 2_000_000


def extract(data: bytes) -> NormalisedDocument:
    values = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    formulas = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
    out = NormalisedDocument(structure={"kind": "xlsx", "sheets": []})
    count = 0
    for index, ws in enumerate(values.worksheets):
        if ws.sheet_state != "visible":
            out.unprocessed.append(Unprocessed("hidden_sheet"))
            continue
        out.structure["sheets"].append(ws.title)
        fws = formulas[ws.title]
        hidden_rows = {r for r, d in ws.row_dimensions.items() if d.hidden}
        hidden_cols = {c for c, d in ws.column_dimensions.items() if d.hidden}
        headers: dict[int, str] = {}
        stats = {"formulas": 0, "uncached": 0, "comments": 0, "hidden": 0, "injection": 0}
        header_row = None
        for row in ws.iter_rows():
            for cell in row:
                if cell.comment is not None:
                    stats["comments"] += 1
                if cell.row in hidden_rows or get_column_letter(cell.column) in hidden_cols:
                    stats["hidden"] += cell.value is not None
                    continue
                if header_row is None and cell.value is not None:
                    header_row = cell.row
                if header_row is None:
                    continue
                if fws.cell(cell.row, cell.column).data_type == "f":
                    stats["formulas"] += 1
                    stats["uncached"] += cell.value is None
                text, kind = text_of(cell.value)
                if cell.row == header_row:
                    headers[cell.column] = text.strip() or get_column_letter(cell.column)
                    out.fragments.append(Fragment(text=headers[cell.column], kind="header", table=index, sheet=ws.title,
                                                  row=0, column=cell.column - 1, column_key=headers[cell.column],
                                                  value_type="string"))
                    continue
                if kind in ("null", "empty") and cell.column not in headers:
                    continue
                stats["injection"] += looks_like_formula(text)
                count += 1
                if count > MAX_CELLS:
                    out.unprocessed.append(Unprocessed("cells_not_processed"))
                    return out
                out.fragments.append(Fragment(text=text, kind="table_cell", table=index, sheet=ws.title,
                                              row=cell.row - (header_row or 0), column=cell.column - 1,
                                              column_key=headers.get(cell.column, get_column_letter(cell.column)),
                                              value_type=kind))
        _report(out, ws, stats, index)
    props = values.properties
    if any((props.creator, props.lastModifiedBy, props.title, props.subject, props.keywords, props.description)):
        out.unprocessed.append(Unprocessed("metadata"))
    if getattr(values, "_external_links", None):
        out.unprocessed.append(Unprocessed("external_links", count=len(values._external_links)))
    return out


def _report(out: NormalisedDocument, ws, stats: dict, index: int) -> None:  # type: ignore[no-untyped-def]
    page = index + 1  # sheet number, for the issue location
    for code, key in (("comments", "comments"), ("hidden_cells", "hidden"), ("formulas_as_values", "formulas"),
                      ("formula_without_value", "uncached"), ("formula_injection", "injection")):
        if stats[key]:
            out.unprocessed.append(Unprocessed(code, page=page, count=stats[key]))
    visuals = len(getattr(ws, "_images", [])) + len(getattr(ws, "_charts", []))
    if visuals:
        out.unprocessed.append(Unprocessed("image", page=page, count=visuals))
