"""Rebuild a clean text file from transformed fragments. Nothing of the
original container (metadata, comments, macros, images) is carried over."""

from datacool.ingestion.interfaces import Fragment


def assemble(fragments: list[Fragment], texts: list[str], fmt: str) -> str:
    blocks: list[str] = []
    page: int | None = None
    i = 0
    while i < len(fragments):
        f = fragments[i]
        if f.page is not None and page is not None and f.page != page:
            blocks.append("---" if fmt == "md" else "")
        page = f.page if f.page is not None else page
        if f.kind == "table_cell":
            j = i
            while j < len(fragments) and fragments[j].kind == "table_cell" and fragments[j].table == f.table:
                j += 1
            blocks.append(_table(fragments[i:j], texts[i:j], fmt))
            i = j
            continue
        if f.kind == "ocr_line":
            j = i
            while j < len(fragments) and fragments[j].kind == "ocr_line" and fragments[j].page == f.page:
                j += 1
            blocks.append("\n".join(texts[i:j]))
            i = j
            continue
        text = texts[i]
        if f.kind == "title" and fmt == "md" and not text.lstrip().startswith("#"):
            text = "## " + text
        blocks.append(text)
        i += 1
    return "\n\n".join(b for b in blocks if b is not None).strip() + "\n"


def _table(cells: list[Fragment], texts: list[str], fmt: str) -> str:
    rows: dict[int, dict[int, str]] = {}
    for cell, text in zip(cells, texts, strict=True):
        rows.setdefault(cell.row or 0, {})[cell.column or 0] = " ".join(text.split())
    width = max((max(r) + 1 for r in rows.values()), default=0)
    lines = []
    for n, r in enumerate(sorted(rows)):
        values = [rows[r].get(c, "") for c in range(width)]
        if fmt == "md":
            lines.append("| " + " | ".join(v.replace("|", "\\|") for v in values) + " |")
            if n == 0:
                lines.append("|" + "---|" * width)
        else:
            lines.append("\t".join(values))
    return "\n".join(lines)
