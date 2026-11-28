"""Registry views for the API (decrypted values; served locally, no-store)."""

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.entity_resolution.models import Entity, EntityExternalRef, EntityOccurrence, EntitySuggestion
from datacool.entity_resolution.service import canonical
from datacool.vault import mappings
from datacool.vault.service import ProjectKeys, Vault


def external_refs(session: Session, keys: ProjectKeys, entity_ids: list[str],
                  only_source: str | None = None) -> dict[str, list[dict]]:
    refs: dict[str, list[dict]] = defaultdict(list)
    query = select(EntityExternalRef).where(EntityExternalRef.entity_id.in_(entity_ids))
    if only_source:
        query = query.where(EntityExternalRef.source == only_source)
    for r in session.scalars(query):
        refs[r.entity_id].append({"source": r.source, "id": Vault.open(keys, r.encrypted_external_id,
                                                                     kind="external_ref", object_id=r.id, field="id")})
    return refs


def list_entities(session: Session, keys: ProjectKeys, category: str | None = None,
                  external_source: str | None = None) -> list[dict]:
    query = select(Entity).where(Entity.project_id == keys.project_id)
    if category:
        query = query.where(Entity.entity_type == category)
    entities = list(session.scalars(query))
    values = {e.id: canonical(keys, e) for e in entities}  # all, so suggestion candidates keep their value
    refs = external_refs(session, keys, [e.id for e in entities], external_source)
    if external_source:
        entities = [e for e in entities if refs.get(e.id)]
    occurrences: dict[str, list[str]] = defaultdict(list)
    for entity_id, document_id in session.execute(select(EntityOccurrence.entity_id, EntityOccurrence.document_id)
                                                  .where(EntityOccurrence.project_id == keys.project_id)):
        if entity_id:
            occurrences[entity_id].append(document_id)
    suggestions: dict[str, list[dict]] = defaultdict(list)
    for s in session.scalars(select(EntitySuggestion).where(EntitySuggestion.project_id == keys.project_id,
                                                            EntitySuggestion.status == "open")):
        suggestions[s.entity_id].append({"id": s.id, "candidate_id": s.candidate_id, "reason": s.reason,
                                         "candidate_value": values.get(s.candidate_id)})
    return [
        {
            "id": e.id, "category": e.entity_type, "value": values[e.id],
            "pseudonym": session.scalar(select(mappings.Mapping.pseudonym).where(
                mappings.Mapping.entity_id == e.id).limit(1)),
            "used_pseudonym": mappings.pseudonym_for(session, e),
            "occurrences": len(occurrences[e.id]), "documents": len(set(occurrences[e.id])),
            "status": e.review_status, "partial": e.partial, "merged_into_id": e.merged_into_id,
            "suggestions": suggestions[e.id],
            "external_refs": refs.get(e.id, []),
        }
        for e in sorted(entities, key=lambda e: (e.entity_type, values[e.id].casefold()))
    ]
