"""Decisions taken by a person on the registry. All are recorded in the
audit log (identifiers only) and all are reversible except none: merging
keeps both pseudonyms restorable."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.db import new_id
from datacool.entity_resolution.models import Entity, EntityAlias, EntityOccurrence, EntitySuggestion
from datacool.entity_resolution.service import canonical, create_entity
from datacool.vault.service import ProjectKeys, Vault


class DecisionError(ValueError):
    pass


def _entity(session: Session, project_id: str, entity_id: str) -> Entity:
    entity = session.get(Entity, entity_id)
    if entity is None or entity.project_id != project_id:
        raise LookupError(entity_id)
    return entity


def merge(session: Session, keys: ProjectKeys, source_id: str, target_id: str) -> None:
    """Attach ``source`` to ``target``: new exports use the target's pseudonym.
    A validated alias makes the decision survive re-processing."""
    source = _entity(session, keys.project_id, source_id)
    target = _entity(session, keys.project_id, target_id)
    if source.id == target.id or source.entity_type != target.entity_type:
        raise DecisionError("same_entity_or_type_mismatch")
    if target.merged_into_id == source.id:
        raise DecisionError("merge_cycle")
    source.merged_into_id = target.id
    source.review_status = "confirmed"
    alias = EntityAlias(id=new_id(), entity_id=target.id, encrypted_alias_value=b"",
                        alias_lookup_digest=source.canonical_lookup_digest, validation_status="validated")
    alias.encrypted_alias_value = Vault.seal(keys, canonical(keys, source), kind="alias", object_id=alias.id, field="value")
    session.add(alias)
    session.execute(update(EntitySuggestion).where(EntitySuggestion.entity_id == source.id)
                    .values(status="rejected"))
    session.execute(update(EntitySuggestion).where(EntitySuggestion.entity_id == source.id,
                                                   EntitySuggestion.candidate_id == target.id)
                    .values(status="accepted"))
    audit.record(session, "entity.merged", project_id=keys.project_id, object_type="entity",
                 object_id=source.id, target=target.id)
    session.commit()


def reject_suggestion(session: Session, project_id: str, suggestion_id: str) -> None:
    s = session.get(EntitySuggestion, suggestion_id)
    if s is None or s.project_id != project_id:
        raise LookupError(suggestion_id)
    s.status = "rejected"
    audit.record(session, "entity.suggestion_rejected", project_id=project_id, object_type="suggestion",
                 object_id=s.id)
    session.commit()


def set_entity_kept(session: Session, project_id: str, entity_id: str, kept: bool) -> None:
    """'Peut rester en clair' at project scope (or back to the policy)."""
    entity = _entity(session, project_id, entity_id)
    entity.review_status = "keep" if kept else "confirmed"
    audit.record(session, "entity.kept" if kept else "entity.transformed", project_id=project_id,
                 object_type="entity", object_id=entity.id)
    session.commit()


def set_occurrence_decision(session: Session, project_id: str, occurrence_id: str, decision: str | None) -> None:
    """Mention scope: keep | transform | None (policy)."""
    if decision not in (None, "keep", "transform"):
        raise DecisionError("invalid_decision")
    occ = session.get(EntityOccurrence, occurrence_id)
    if occ is None or occ.project_id != project_id:
        raise LookupError(occurrence_id)
    occ.decision = decision
    audit.record(session, "occurrence.decided", project_id=project_id, object_type="occurrence",
                 object_id=occ.id, decision=decision or "policy")
    session.commit()


def split_occurrence(session: Session, keys: ProjectKeys, occurrence_id: str) -> tuple[str, str]:
    """Homonyms: this mention is someone else. It gets its own entity and
    pseudonym; its digest is made unique so automatic resolution never
    re-merges it."""
    occ = session.get(EntityOccurrence, occurrence_id)
    if occ is None or occ.project_id != keys.project_id or occ.entity_id is None:
        raise LookupError(occurrence_id)
    original = _entity(session, keys.project_id, occ.entity_id)
    new_entity_id = new_id()
    entity = create_entity(session, keys, original.entity_type, canonical(keys, original),
                           Vault.digest(keys, f"homonym:{new_entity_id}"), original.confidence)
    entity.review_status = "confirmed"
    occ.entity_id = entity.id
    audit.record(session, "entity.split", project_id=keys.project_id, object_type="entity",
                 object_id=entity.id, source=original.id)
    session.commit()
    return entity.id, original.id  # undo: merge entity.id back into original.id


def occurrences_of(session: Session, entity_id: str) -> list[EntityOccurrence]:
    return list(session.scalars(select(EntityOccurrence).where(EntityOccurrence.entity_id == entity_id)))
