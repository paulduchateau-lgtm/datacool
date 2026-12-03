"""Rewrite a DOCX in its own format: same layout and formatting, values
replaced where they were detected.

The original package is edited, so everything that was not analysed must go:
the rule is "analysed or emptied".

- Paragraphs, table cells and headers/footers read by ``docx_connector`` are
  rewritten at the exact positions of the detected values, inside the runs
  that held them (formatting kept).
- Any other text node is emptied: text boxes, content controls, nested
  tables, fields, tracked insertions, footnotes, endnotes, comments, glossary.
- Removed: tracked changes and their authors, comment anchors, images and
  embedded objects (and their parts), external links, document properties.

``check_package`` then reads every XML part of the result: a protected value
found anywhere (text or attribute) keeps the file from leaving.
"""

import io
import re
import zipfile
from collections.abc import Iterable

import docx
from docx.oxml.ns import qn
from docx.text.hyperlink import Hyperlink
from docx.text.run import Run
from lxml import etree

from datacool.ingestion.interfaces import Fragment

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
TEXT_TAGS = (qn("w:t"), qn("w:delText"), qn("w:instrText"))
# Elements removed with their content: unanalysed, or carrying an author.
REMOVED = ("w:ins", "w:del", "w:moveFrom", "w:moveTo", "w:rPrChange", "w:pPrChange", "w:sectPrChange",
           "w:tblPrChange", "w:trPrChange", "w:tcPrChange", "w:numberingChange",
           "w:commentRangeStart", "w:commentRangeEnd", "w:commentReference",
           "w:drawing", "w:pict", "w:object")
DROPPED_RELS = ("/image", "/oleObject", "/package", "/comments", "/commentsExtended", "/commentsIds",
                "/commentsExtensible", "/people", "/customXml", "/attachedTemplate", "/glossaryDocument",
                "/hyperlink", "/video", "/audio", "/media")


class _Mapping:
    """Characters of a paragraph (or cell) as python-docx reads them, each tied
    to the ``w:t`` node and index it comes from (None for tabs, breaks and
    paragraph separators, which are never edited)."""

    def __init__(self) -> None:
        self.text: list[str] = []
        self.where: list[tuple[etree._Element, int] | None] = []
        self.nodes: list[etree._Element] = []

    def add_paragraph(self, paragraph) -> bool:  # type: ignore[no-untyped-def]
        for item in paragraph.iter_inner_content():
            runs = item.runs if isinstance(item, Hyperlink) else [item]
            for run in runs:
                if not self._add_run(run):
                    return False
        return True

    def _add_run(self, run: Run) -> bool:
        produced = []
        for child in run._r.iterchildren():
            if child.tag == qn("w:t"):
                self.nodes.append(child)
                for i, ch in enumerate(child.text or ""):
                    produced.append(ch)
                    self.where.append((child, i))
            else:
                ch = _special(child)
                produced += list(ch)
                self.where += [None] * len(ch)
        self.text += produced
        return "".join(produced) == run.text  # unknown run content: caller falls back

    def separator(self) -> None:
        self.text.append("\n")
        self.where.append(None)


def _special(el: etree._Element) -> str:
    tag = etree.QName(el).localname
    if tag in ("tab", "ptab"):
        return "\t"
    if tag == "br":
        return "\n" if el.get(qn("w:type")) in (None, "textWrapping") else ""
    if tag == "cr":
        return "\n"
    if tag == "noBreakHyphen":
        return "-"
    return ""


def _apply(mapping: _Mapping, spans: list[tuple[int, int, str]], offset: int) -> bool:
    """Writes the replacements into the w:t nodes. False if a span touches a
    character that is not plain text (the caller then rewrites the whole block)."""
    edits = {node: list(node.text or "") for node in mapping.nodes}
    for start, end, replacement in sorted(spans, reverse=True):
        positions = mapping.where[start + offset:end + offset]
        if not positions or any(p is None for p in positions):
            return False
        for node, i in positions[1:]:
            edits[node][i] = ""
        node, i = positions[0]
        edits[node][i] = replacement
    for node, chars in edits.items():
        _set_text(node, "".join(chars))
    return True


def _set_text(node: etree._Element, text: str) -> None:
    node.text = text
    node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def _rewrite_block(paragraphs: list, fragment: Fragment, rendered: str, spans: list[tuple[int, int, str]],  # type: ignore[type-arg]
                   done: set) -> None:  # type: ignore[type-arg]
    mapping, ok = _Mapping(), True
    for n, paragraph in enumerate(paragraphs):
        if n:
            mapping.separator()
        ok = mapping.add_paragraph(paragraph) and ok
    full = "".join(mapping.text)
    offset = len(full) - len(full.lstrip())
    if ok and full.strip() == fragment.text and _apply(mapping, spans, offset):
        done.update(mapping.nodes)
        return
    # Fallback: the protected text goes into the first text node, formatting of
    # the first run kept; every other node of the block is emptied.
    nodes = mapping.nodes or [n for p in paragraphs for n in p._p.iter(qn("w:t"))]
    for i, node in enumerate(nodes):
        _set_text(node, rendered if i == 0 else "")
        done.add(node)


def _remove(root: etree._Element) -> None:
    for name in REMOVED:
        for el in list(root.iter(qn(name))):
            el.getparent().remove(el)


def _unwrap_fields(root: etree._Element) -> None:
    for el in list(root.iter(qn("w:fldSimple"))):
        parent, index = el.getparent(), el.getparent().index(el)
        for child in list(el):
            parent.insert(index, child)
            index += 1
        parent.remove(el)
    for el in root.iter(qn("w:hyperlink")):
        for attr in [a for a in el.attrib if a.endswith("}id") or a.endswith("anchor") or a.endswith("tooltip")]:
            del el.attrib[attr]


def _empty_others(root: etree._Element, done: set) -> None:  # type: ignore[type-arg]
    for tag in TEXT_TAGS:
        for node in root.iter(tag):
            if node not in done:  # the set holds the elements: lxml proxies stay the same
                _set_text(node, "")


def _drop_rels(part) -> None:  # type: ignore[no-untyped-def]
    for r_id, rel in list(part.rels.items()):
        if rel.is_external or any(rel.reltype.endswith(s) for s in DROPPED_RELS):
            part.rels.pop(r_id)


def _clean_properties(document) -> None:  # type: ignore[no-untyped-def]
    props = document.core_properties
    for name in ("author", "category", "comments", "content_status", "identifier", "keywords", "language",
                 "last_modified_by", "subject", "title", "version"):
        setattr(props, name, "")
    props.revision = 1


def build(original: bytes, fragments: list[Fragment], texts: list[str],
          spans: list[list[tuple[int, int, str]]]) -> bytes:
    document = docx.Document(io.BytesIO(original))
    index = 0
    done: set = set()  # type: ignore[type-arg]

    def take(kind: str) -> tuple[Fragment, str, list] | None:  # type: ignore[type-arg]
        nonlocal index
        if index < len(fragments) and fragments[index].kind in kind:
            item = (fragments[index], texts[index], spans[index])
            index += 1
            return item
        return None

    body = document.element.body
    for child in list(body.iterchildren()):
        if child.tag == qn("w:p"):
            paragraph = docx.text.paragraph.Paragraph(child, document)
            if paragraph.text.strip():
                item = take(("title", "paragraph"))
                if item:
                    _rewrite_block([paragraph], *item, done)
        elif child.tag == qn("w:tbl"):
            table = docx.table.Table(child, document)
            for row in table.rows:
                seen = set()
                for cell in row.cells:
                    if id(cell._tc) in seen:
                        continue
                    seen.add(id(cell._tc))
                    for nested in list(cell._tc.iter(qn("w:tbl"))):
                        nested.getparent().remove(nested)  # never read by the extractor
                    item = take(("table_cell",))
                    if item:
                        _rewrite_block(list(cell.paragraphs), *item, done)
        elif child.tag != qn("w:sectPr"):
            body.remove(child)  # content controls and other blocks the extractor skips

    headers = {f.text: (t, s) for f, t, s in zip(fragments[index:], texts[index:], spans[index:], strict=True)
               if f.kind == "header_footer"}
    for part in _header_footer_parts(document):
        for p_el in part.element.iterchildren(qn("w:p")):
            paragraph = docx.text.paragraph.Paragraph(p_el, part)
            key = paragraph.text.strip()
            if key in headers:
                text, sp = headers[key]
                _rewrite_block([paragraph], Fragment(text=key), text, sp, done)

    for part in _xml_parts(document):
        root = part.element
        _remove(root)
        _unwrap_fields(root)
        _empty_others(root, done)
        _drop_rels(part)
    _drop_rels(document.part)
    _clean_properties(document)
    out = io.BytesIO()
    document.save(out)
    return _clean_package(out.getvalue())


def _header_footer_parts(document) -> list:  # type: ignore[no-untyped-def, type-arg]
    parts, seen = [], set()
    for rel in document.part.rels.values():
        if rel.reltype.endswith(("/header", "/footer")) and id(rel.target_part) not in seen:
            seen.add(id(rel.target_part))
            parts.append(rel.target_part)
    return parts


def _xml_parts(document) -> Iterable:  # type: ignore[no-untyped-def, type-arg]
    """Every part of the package that has an XML element (document, headers,
    footers, footnotes, endnotes, comments...)."""
    for part in document.part.package.iter_parts():
        if hasattr(part, "element") and part.partname.endswith(".xml") and "/docProps/" not in part.partname:
            yield part


def _clean_package(data: bytes) -> bytes:
    """Last pass on the zip: footnotes, endnotes and any other WordprocessingML
    part that python-docx keeps as raw bytes get their text emptied; extended
    and custom properties lose their free-text values."""
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            blob = src.read(info.filename)
            if info.filename.endswith(".xml") and info.filename not in ("[Content_Types].xml",):
                blob = _clean_xml(info.filename, blob)
            dst.writestr(info, blob)
    return out.getvalue()


_APP_FREE_TEXT = ("Company", "Manager", "HyperlinkBase", "Template")


def _clean_xml(name: str, blob: bytes) -> bytes:
    if name == "docProps/custom.xml":
        return blob[: blob.find(b">", blob.find(b"<Properties")) + 1] + b"</Properties>" if b"<Properties" in blob else blob
    if name == "docProps/app.xml":
        for tag in _APP_FREE_TEXT:
            blob = re.sub(rb"<%s>[^<]*</%s>" % (tag.encode(), tag.encode()), b"<%s></%s>" % (tag.encode(), tag.encode()), blob)
        return blob
    if name.startswith("word/") and not name.startswith(("word/document", "word/header", "word/footer")) \
            and W_NS.encode() in blob:
        root = etree.fromstring(blob)
        changed = False
        for tag in TEXT_TAGS:
            for node in root.iter(tag):
                if node.text:
                    node.text, changed = "", True
        if changed:
            return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    return blob


def package_text(data: bytes) -> str:
    """All text and attribute values of every XML part, for the control."""
    chunks = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in zf.namelist():
            if not name.endswith((".xml", ".rels")):
                continue
            try:
                root = etree.fromstring(zf.read(name))
            except etree.XMLSyntaxError:
                chunks.append(zf.read(name).decode("utf-8", "replace"))
                continue
            for el in root.iter():
                if el.text and el.text.strip():
                    chunks.append(el.text)
                chunks += [v for v in el.attrib.values() if len(v) > 2]
    return "\n".join(chunks)
