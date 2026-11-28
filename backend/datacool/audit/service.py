"""Activity log with a strict metadata allow-list.

Metadata accept only technical values: ids, counts, booleans and short
enumerated codes. Anything that could carry document content (free text,
filenames, entity values) is refused, so a careless caller cannot leak data
into the log.
"""

import hashlib
import json
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.accounts.actor import current as current_actor
from datacool.audit.models import AuditEvent

GENESIS = "0" * 64
_CODE = re.compile(r"^[a-z0-9_.:-]{1,48}$")
_ID = re.compile(r"^[0-9a-f]{32}$")


class UnsafeAuditMetadata(ValueError):
    pass


def _check(meta: dict) -> dict:
    clean = {}
    for key, value in meta.items():
        if not _CODE.match(key):
            raise UnsafeAuditMetadata(f"Clé refusée : {key!r}")
        if isinstance(value, bool | int | float) or value is None:
            clean[key] = value
        elif isinstance(value, str) and (_ID.match(value) or _CODE.match(value)):
            clean[key] = value
        else:
            raise UnsafeAuditMetadata(f"Valeur refusée pour {key!r} : seuls ids, nombres et codes.")
    return clean


def _hash(prev: str, payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256((prev + canonical).encode()).hexdigest()


def record(
    session: Session,
    action: str,
    *,
    project_id: str | None = None,
    object_type: str | None = None,
    object_id: str | None = None,
    user_id: str | None = None,
    **meta: object,
) -> AuditEvent:
    clean = _check(meta)
    if user_id is None:
        actor = current_actor.get()
        user_id = actor.id if actor else None
    last = session.scalars(select(AuditEvent).order_by(AuditEvent.seq.desc()).limit(1)).first()
    prev = last.hash if last else GENESIS
    event = AuditEvent(
        project_id=project_id,
        action=action,
        object_type=object_type,
        object_id=object_id,
        user_id=user_id,
        sanitized_metadata=clean,
        prev_hash=prev,
    )
    event.hash = _hash(prev, _payload(event))
    session.add(event)
    return event


def _payload(e: AuditEvent) -> dict:
    return {
        "project_id": e.project_id,
        "action": e.action,
        "object_type": e.object_type,
        "object_id": e.object_id,
        "user_id": e.user_id,
        "meta": e.sanitized_metadata,
    }


def verify_chain(session: Session) -> tuple[bool, int]:
    """Returns (intact, number_of_events_checked)."""
    prev, count = GENESIS, 0
    for event in session.scalars(select(AuditEvent).order_by(AuditEvent.seq)):
        if event.prev_hash != prev or event.hash != _hash(prev, _payload(event)):
            return False, count
        prev, count = event.hash, count + 1
    return True, count
