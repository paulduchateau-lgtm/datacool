"""Export in the document's own format ("original"): a Word file stays a Word
file, a text file stays a text file. Formats without a rewriter yet fall back
to Markdown (the caller decides).

Every output comes with the text the control reads: the text content of the
produced file, and for packages (DOCX) every text and attribute value of
every XML part, so a value left anywhere in the file is caught.
"""

from dataclasses import dataclass

from datacool.exports import docx_out, raster_out
from datacool.extraction import docx_connector
from datacool.extraction.text import decode
from datacool.ingestion.interfaces import NormalisedDocument

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TEXT = {"text/plain": "txt", "text/markdown": "md"}


@dataclass
class Output:
    data: bytes
    extension: str
    text: str  # what the identifier rules and the known-value check read
    raw: str | None = None  # whole-package content, known-value check only
    visual: str | None = None  # text OCR still reads in the produced pixels
    redrawn: bool = False  # pages redrawn as images (PDF, scans, pictures)


def supported(mime: str | None) -> bool:
    return mime in TEXT or mime == DOCX or raster_out.supported(mime)


def build(mime: str | None, original: bytes, nd: NormalisedDocument, texts: list[str],
          spans: list[list[tuple[int, int, str]]], languages: tuple[str, ...] = ("fr",)) -> Output | None:
    if mime in TEXT:
        return _text(original, nd, texts, TEXT[mime])
    if mime == DOCX:
        data = docx_out.build(original, nd.fragments, texts, spans)
        produced = docx_connector.extract(data)
        return Output(data, "docx", "\n\n".join(f.text for f in produced.fragments), docx_out.package_text(data))
    if raster_out.supported(mime):
        data, extension, images = raster_out.build(mime, original, nd.fragments, texts, spans, languages)
        return Output(data, extension, "\n\n".join(texts), visual=raster_out.visual_text(images, languages),
                      redrawn=True)
    return None


def _text(original: bytes, nd: NormalisedDocument, texts: list[str], extension: str) -> Output:
    """The original text with each paragraph replaced in place: blank lines,
    indentation and Markdown syntax are kept."""
    content = decode(original).replace("\r\n", "\n").replace("\r", "\n")
    out, cursor = [], 0
    for fragment, text in zip(nd.fragments, texts, strict=True):
        at = content.find(fragment.text, cursor)
        if at < 0:  # cannot place it: never keep the original around it
            return Output("\n\n".join(texts).encode(), extension, "\n\n".join(texts))
        out += [content[cursor:at], text]
        cursor = at + len(fragment.text)
    out.append(content[cursor:])
    result = "".join(out)
    return Output(result.encode(), extension, result)
