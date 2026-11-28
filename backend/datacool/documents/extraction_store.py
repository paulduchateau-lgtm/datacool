"""Encrypted storage of a document's normalised representation."""

from sqlalchemy.orm import Session

from datacool.context import AppContext
from datacool.documents.models import Document
from datacool.ingestion.interfaces import NormalisedDocument
from datacool.vault.service import ProjectKeys

EXTRACTION = "extraction"


def save(session: Session, ctx: AppContext, keys: ProjectKeys, doc: Document, nd: NormalisedDocument) -> None:
    old = doc.extraction_ref
    doc.extraction_ref = ctx.blobs.put(keys, nd.to_json(), kind=EXTRACTION)
    doc.extraction_version = (doc.extraction_version or 0) + 1
    session.flush()
    if old:
        ctx.blobs.delete(doc.project_id, old)


def load(ctx: AppContext, keys: ProjectKeys, doc: Document) -> NormalisedDocument:
    if not doc.extraction_ref:
        raise LookupError("no_extraction")
    return NormalisedDocument.from_json(ctx.blobs.get(keys, doc.extraction_ref, kind=EXTRACTION))


class ExtractionCache:
    """Per-job cache, so each extraction is decrypted once."""

    def __init__(self, ctx: AppContext, keys: ProjectKeys) -> None:
        self.ctx, self.keys, self._docs = ctx, keys, {}

    def get(self, doc: Document) -> NormalisedDocument:
        if doc.id not in self._docs:
            self._docs[doc.id] = load(self.ctx, self.keys, doc)
        return self._docs[doc.id]
