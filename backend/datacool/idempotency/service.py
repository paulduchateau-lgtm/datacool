"""``Idempotency-Key`` for API v1 writes.

Same key + same request (method, path, body) from the same client → the
first response is replayed (header ``Idempotent-Replayed: true``). Same key
with another body → 422 ``idempotency_conflict``. Still running → 409.

Responses are kept 24 h, encrypted under the master key. Server errors and
authentication failures are not kept, so the client can retry. Restoration
routes ignore the key: they change nothing, and keeping restored original
values on the server would only add exposure.
"""

import base64
import hashlib
import json
import re
from datetime import timedelta

from fastapi import Request
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from starlette.responses import Response

from datacool.api import errors
from datacool.context import AppContext
from datacool.db import new_id, session_factory, utcnow
from datacool.idempotency.models import IdempotencyRecord

HEADER = "idempotency-key"
TTL = timedelta(hours=24)
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
_KEY = re.compile(r"^[A-Za-z0-9_-]{8,128}$")
_KEPT_HEADERS = ("content-type", "content-disposition", "x-datacool-replaced", "x-datacool-issues")
_NOT_KEPT = {401, 403, 409, 429}


def applies(request: Request) -> bool:
    path = request.url.path
    return (request.method in WRITE_METHODS and HEADER in request.headers and path.startswith("/api/v1/")
            and not path.endswith(("/restore", "/restore/file")))


def _client(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    return hashlib.sha256(auth.encode()).hexdigest() if auth else "local"


async def handle(request: Request, call_next, app: AppContext) -> Response:  # type: ignore[no-untyped-def]
    key = request.headers[HEADER]
    if not _KEY.match(key):
        return errors.response("invalid_idempotency_key")
    body = await request.body()
    scope = hashlib.sha256("\n".join((_client(request), request.method, request.url.path, key)).encode()).hexdigest()
    fingerprint = _fingerprint(request.headers.get("content-type", ""), body)
    with session_factory()() as s:
        s.execute(delete(IdempotencyRecord).where(IdempotencyRecord.created_at < utcnow() - TTL))
        record = s.scalars(select(IdempotencyRecord).where(IdempotencyRecord.scope_hash == scope)).first()
        if record is not None:
            if record.request_hash != fingerprint:
                return errors.response("idempotency_conflict")
            if record.status != "done" or record.encrypted_response is None:
                return errors.response("idempotency_in_progress")
            return _replay(app, record)
        record = IdempotencyRecord(id=new_id(), scope_hash=scope, request_hash=fingerprint)
        s.add(record)
        try:
            s.commit()
        except IntegrityError:  # a concurrent request with the same key won the race
            return errors.response("idempotency_in_progress")
        record_id = record.id
    response = await call_next(request)
    content = b"".join([chunk async for chunk in response.body_iterator])  # type: ignore[attr-defined]
    with session_factory()() as s:
        record = s.get(IdempotencyRecord, record_id)
        if response.status_code >= 500 or response.status_code in _NOT_KEPT:
            s.delete(record)
        else:
            headers = {k: v for k, v in response.headers.items() if k.lower() in _KEPT_HEADERS}
            payload = json.dumps({"headers": headers, "body": base64.b64encode(content).decode()}).encode()
            record.encrypted_response = app.vault.seal_internal(payload, kind="idempotency", object_id=record_id)
            record.response_status, record.status = response.status_code, "done"
        s.commit()
    return Response(content, status_code=response.status_code, headers=dict(response.headers))


def _fingerprint(content_type: str, body: bytes) -> str:
    """Multipart boundaries are random per request: replace them so a
    replayed upload of the same file has the same fingerprint."""
    match = re.search(r"boundary=\"?([^\";]+)", content_type)
    if match:
        boundary = match.group(1)
        content_type = content_type.replace(boundary, "B")
        body = body.replace(boundary.encode(), b"B")
    return hashlib.sha256(content_type.encode() + b"\n" + body).hexdigest()


def _replay(app: AppContext, record: IdempotencyRecord) -> Response:
    payload = json.loads(app.vault.open_internal(record.encrypted_response or b"", kind="idempotency",
                                                 object_id=record.id))
    headers = {**payload["headers"], "Idempotent-Replayed": "true"}
    return Response(base64.b64decode(payload["body"]), status_code=record.response_status or 200, headers=headers)
