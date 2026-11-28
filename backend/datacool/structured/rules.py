"""Effective rule of each column.

Precedence: a person's rule for this column of this sheet, then for this
header in this document, then for this header in the whole project, then the
profiler's proposal. Proposals are stored too (``origin="auto"``) so every
structured occurrence points at the rule that transformed it.
"""

from dataclasses import dataclass

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from datacool.documents.models import Document
from datacool.ingestion.interfaces import NormalisedDocument
from datacool.recognizers.fold import key as fold_key
from datacool.structured.models import ColumnRule
from datacool.structured.profile import ColumnProfile, columns
from datacool.vault.service import ProjectKeys, Vault

TRANSFORMATIONS = ("keep", "token", "fake", "range", "round", "scale", "shift", "generalize", "delete")
NUMERIC = {"range", "round", "scale", "generalize"}


@dataclass
class Effective:
    profile: ColumnProfile
    rule: ColumnRule
    column_id: str


def column_id(keys: ProjectKeys, profile: ColumnProfile) -> str:
    """Stable, opaque id of a column (keyed digest: reveals nothing about the header)."""
    return Vault.digest(keys, f"column:{profile.sheet or ''}\x1f{profile.column_key}")[:32]


def header_digest(keys: ProjectKeys, column_key: str) -> str:
    return Vault.digest(keys, f"header:{fold_key(column_key.rsplit('.', 1)[-1].replace('[*]', ''))}")


def effective_rules(session: Session, keys: ProjectKeys, doc: Document, nd: NormalisedDocument,
                    policy_rules: dict, persist: bool = True) -> list[Effective]:
    """``persist=False``: read-only (API views): existing proposals are read, none is written."""
    profiles = columns(nd)
    if persist:
        session.execute(delete(ColumnRule).where(ColumnRule.document_id == doc.id, ColumnRule.origin == "auto"))
    auto = {} if persist else {r.sheet_digest: r for r in session.scalars(select(ColumnRule).where(
        ColumnRule.document_id == doc.id, ColumnRule.origin == "auto"))}
    stored = list(session.scalars(select(ColumnRule).where(
        ColumnRule.project_id == doc.project_id, ColumnRule.origin != "auto",
        or_(ColumnRule.document_id == doc.id, ColumnRule.document_id.is_(None)))))
    out = []
    for p in profiles:
        cid, hd = column_id(keys, p), header_digest(keys, p.column_key)
        rule = (next((r for r in stored if r.document_id == doc.id and r.sheet_digest == cid), None)
                or next((r for r in stored if r.document_id == doc.id and r.sheet_digest is None
                         and r.header_digest == hd), None)
                or next((r for r in stored if r.document_id is None and r.header_digest == hd), None))
        if rule is None:
            rule = auto.get(cid) or _proposal(keys, doc, p, cid, hd, policy_rules)
            if persist:
                session.add(rule)
        out.append(Effective(p, rule, cid))
    if persist:
        session.flush()
    return out


def scope_of(rule: ColumnRule) -> str:
    if rule.origin == "auto":
        return "proposal"
    if rule.document_id is None:
        return "project"
    return "column" if rule.sheet_digest else "document"


def _proposal(keys: ProjectKeys, doc: Document, p: ColumnProfile, cid: str, hd: str, policy: dict) -> ColumnRule:
    if p.role == "secret":
        transformation = "delete"
    elif p.category:
        rule = policy.get(p.category, {})
        transformation = rule.get("transformation", "token") if rule.get("detect", True) else "keep"
    elif p.role in ("detect", "free_text"):
        transformation = "token"  # per mention, by category, inside the cell
    else:
        transformation = "keep"
    r = ColumnRule(project_id=doc.project_id, document_id=doc.id, sheet_digest=cid, header_digest=hd,
                   encrypted_header=b"", category=p.category, role=p.role, transformation=transformation,
                   params={}, origin="auto")
    r.encrypted_header = seal_header(keys, r, p.column_key)
    return r


def seal_header(keys: ProjectKeys, rule: ColumnRule, column_key: str) -> bytes:
    from datacool.db import new_id

    rule.id = rule.id or new_id()
    return Vault.seal(keys, column_key, kind="column_rule", object_id=rule.id, field="header")



def reversible_categories(session: Session, project_id: str) -> set[str]:
    """Column rules can make a category reversible (token, fake) even when the
    project policy keeps it (e.g. a LOC column turned into fake addresses)."""
    return set(session.scalars(select(ColumnRule.category).where(
        ColumnRule.project_id == project_id, ColumnRule.transformation.in_(("token", "fake")),
        ColumnRule.category.is_not(None))))
