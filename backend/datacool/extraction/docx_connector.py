"""DOCX: body paragraphs and tables in document order, headers and footers.

Comments, tracked changes, images, embedded objects and document properties
are reported as unprocessed and never reach the export.
"""

import io

import docx
from docx.oxml.ns import qn

from datacool.ingestion.interfaces import Fragment, NormalisedDocument, Unprocessed

_COMMENTS_RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"


def extract(data: bytes) -> NormalisedDocument:
    document = docx.Document(io.BytesIO(data))
    out = NormalisedDocument()
    body = document.element.body
    table_index = 0
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            _paragraph(out, docx.text.paragraph.Paragraph(child, document))
        elif child.tag == qn("w:tbl"):
            _table(out, docx.table.Table(child, document), table_index)
            table_index += 1
    _headers_footers(out, document)
    _report_hidden_content(out, document)
    return out


def _paragraph(out: NormalisedDocument, paragraph) -> None:  # type: ignore[no-untyped-def]
    text = paragraph.text.strip()
    if not text:
        return
    style = (paragraph.style.name or "").lower() if paragraph.style is not None else ""
    kind = "title" if style.startswith(("heading", "titre", "title")) else "paragraph"
    out.fragments.append(Fragment(text=text, kind=kind))


def _table(out: NormalisedDocument, table, index: int) -> None:  # type: ignore[no-untyped-def]
    for r, row in enumerate(table.rows):
        seen = set()
        for c, cell in enumerate(row.cells):
            if id(cell._tc) in seen:  # merged cells repeat the same element
                continue
            seen.add(id(cell._tc))
            out.fragments.append(Fragment(text=cell.text.strip(), kind="table_cell", table=index, row=r, column=c))


def _headers_footers(out: NormalisedDocument, document) -> None:  # type: ignore[no-untyped-def]
    seen: set[str] = set()
    for section in document.sections:
        for part in (section.header, section.footer):
            for p in part.paragraphs:
                text = p.text.strip()
                if text and text not in seen:
                    seen.add(text)
                    out.fragments.append(Fragment(text=text, kind="header_footer"))


def _report_hidden_content(out: NormalisedDocument, document) -> None:  # type: ignore[no-untyped-def]
    xml = document.element.xml
    images = xml.count("<w:drawing") + xml.count("<w:pict")
    if images:
        out.unprocessed.append(Unprocessed("image", count=images))
    if "<w:object" in xml:
        out.unprocessed.append(Unprocessed("embedded_object", count=xml.count("<w:object")))
    if "<w:del " in xml or "<w:ins " in xml:
        out.unprocessed.append(Unprocessed("tracked_changes"))
    comments = [r for r in document.part.rels.values() if r.reltype == _COMMENTS_RT]
    if comments:
        out.unprocessed.append(Unprocessed("comments", count=comments[0].target_part.blob.count(b"<w:comment ")))
    props = document.core_properties
    if any((props.author, props.last_modified_by, props.comments, props.title, props.subject, props.keywords)):
        out.unprocessed.append(Unprocessed("metadata"))
