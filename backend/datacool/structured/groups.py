"""Groups of columns that share values across files (joins).

Two columns of different documents are related when most of the distinct
values of the smaller one also appear in the other (compared through keyed
digests, never in clear). A related pair whose category or transformation
differ would break the join after export: it is flagged ``consistent=False``.
Creating a group gives every member the same category and transformation.
"""

from itertools import combinations

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.context import AppContext
from datacool.documents import extraction_store
from datacool.documents.models import Document
from datacool.extraction.registry import STRUCTURED
from datacool.processing.pipeline import project_rules
from datacool.projects.service import get_project
from datacool.recognizers.fold import key as fold_key
from datacool.structured.models import ColumnGroup, ColumnRule
from datacool.structured.rules import effective_rules
from datacool.vault.service import Vault

MIN_SHARED = 2
MIN_OVERLAP = 0.5


def suggestions(session: Session, app: AppContext, project_id: str) -> list[dict]:
    keys = app.vault.project_keys(session, project_id)
    policy = project_rules(session, get_project(session, project_id))
    cols = []
    for doc in session.scalars(select(Document).where(Document.project_id == project_id,
                                                      Document.mime_type.in_(STRUCTURED),
                                                      Document.extraction_ref.is_not(None))):
        nd = extraction_store.load(app, keys, doc)
        name = Vault.open(keys, doc.filename_enc, kind="document", object_id=doc.id, field="filename")
        for e in effective_rules(session, keys, doc, nd, policy, persist=False):
            values = {Vault.digest(keys, "cell:" + fold_key(nd.fragments[i].text)) for i in e.profile.cells
                      if nd.fragments[i].text.strip()}
            if len(values) >= MIN_SHARED:
                cols.append(({"document_id": doc.id, "filename": name, "column_id": e.column_id,
                              "header": e.profile.column_key, "category": e.rule.category,
                              "transformation": e.rule.transformation, "group_id": e.rule.group_id}, values))
    parent = list(range(len(cols)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    shared: dict[tuple[int, int], int] = {}
    for (i, (a, va)), (j, (b, vb)) in combinations(enumerate(cols), 2):
        common = len(va & vb)
        if a["document_id"] != b["document_id"] and common >= MIN_SHARED \
                and common >= MIN_OVERLAP * min(len(va), len(vb)):
            parent[find(i)] = find(j)
            shared[(i, j)] = common
    clusters: dict[int, list[int]] = {}
    for i in range(len(cols)):
        clusters.setdefault(find(i), []).append(i)
    out = []
    for members in clusters.values():
        if len(members) < 2:
            continue
        info = [cols[i][0] for i in members]
        out.append({"members": info,
                    "shared_values": max(c for (i, j), c in shared.items() if i in members and j in members),
                    "consistent": _consistent(info)})
    return out


def _consistent(members: list[dict]) -> bool:
    """Same transformation everywhere, and the same category among columns
    that have one (a "detect" column tokenises each mention by its own
    category, which resolves to the same entity)."""
    transformations = {m["transformation"] for m in members}
    categories = {m["category"] for m in members if m["category"]}
    return len(transformations) == 1 and len(categories) <= 1


def create(session: Session, app: AppContext, project_id: str, members: list[dict], category: str,
           transformation: str) -> tuple[str, int]:
    from datacool.structured.service import set_rule, structured_doc

    group = ColumnGroup(project_id=project_id, category=category, transformation=transformation)
    session.add(group)
    session.flush()
    affected = 0
    for m in members:
        doc = structured_doc(session, project_id, m["document_id"])
        affected += set_rule(session, app, doc, m["column_id"], category=category, role=None,
                             transformation=transformation, params={}, scope="column")
        rule = session.scalars(select(ColumnRule).where(ColumnRule.document_id == doc.id,
                                                        ColumnRule.sheet_digest == m["column_id"],
                                                        ColumnRule.origin == "user")).first()
        rule.group_id = group.id
    audit.record(session, "column.group_created", project_id=project_id, object_type="column_group",
                 object_id=group.id, members=len(members), transformation=transformation)
    session.commit()
    return group.id, affected
