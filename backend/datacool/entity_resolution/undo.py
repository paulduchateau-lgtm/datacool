"""Undoing routine decisions ("Annuler" after the fact, no confirmation
before). Every undo is itself recorded in the audit log.

- merge → unmerge: the merge alias is removed and the source's suggestions
  reopen; both pseudonyms stay restorable (mappings are never deleted).
- rejected suggestion → reopened.
- split (homonyms) → merge the new entity back into the original
  (``split_from`` is returned by the split).
- keep / mention decision: already reversible by setting them back.
"""

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.entity_resolution.models import Entity, EntityAlias, EntitySuggestion
from datacool.vault.service import ProjectKeys


class UndoError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def unmerge(session: Session, keys: ProjectKeys, entity_id: str) -> None:
    entity = session.get(Entity, entity_id)
    if entity is None or entity.project_id != keys.project_id:
        raise LookupError(entity_id)
    if entity.merged_into_id is None:
        raise UndoError("nothing_to_undo")
    target_id = entity.merged_into_id
    session.execute(delete(EntityAlias).where(EntityAlias.entity_id == target_id,
                                              EntityAlias.alias_lookup_digest == entity.canonical_lookup_digest))
    session.execute(update(EntitySuggestion).where(EntitySuggestion.entity_id == entity.id).values(status="open"))
    entity.merged_into_id, entity.review_status = None, "auto"
    audit.record(session, "entity.unmerged", project_id=keys.project_id, object_type="entity", object_id=entity.id,
                 target=target_id)
    session.commit()


def reopen_suggestion(session: Session, project_id: str, suggestion_id: str) -> None:
    suggestion = session.get(EntitySuggestion, suggestion_id)
    if suggestion is None or suggestion.project_id != project_id:
        raise LookupError(suggestion_id)
    if suggestion.status != "rejected":
        raise UndoError("nothing_to_undo")
    source = session.get(Entity, suggestion.entity_id)
    if source is not None and source.merged_into_id:
        raise UndoError("nothing_to_undo")  # undo the merge instead
    suggestion.status = "open"
    audit.record(session, "entity.suggestion_reopened", project_id=project_id, object_type="suggestion",
                 object_id=suggestion.id)
    session.commit()


def merged_sources(session: Session, entity_id: str) -> list[str]:
    return list(session.scalars(select(Entity.id).where(Entity.merged_into_id == entity_id)))
