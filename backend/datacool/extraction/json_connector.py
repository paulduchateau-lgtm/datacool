"""JSON: one fragment per leaf, with its path. Keys are structure, but they
are checked too: a key that looks like a name or an identifier is reported
(it would otherwise leave in clear)."""

import json

from datacool.ingestion.interfaces import Fragment, NormalisedDocument, Unprocessed
from datacool.structured.values import text_of

MAX_DEPTH = 64
MAX_LEAVES = 500_000


class JsonTooComplex(ValueError):
    pass


def extract(data: bytes) -> NormalisedDocument:
    from datacool.extraction.text import decode
    from datacool.recognizers.consolidate import detect

    doc = json.loads(decode(data))
    out = NormalisedDocument(structure={"kind": "json", "indent": 2})
    suspicious_keys = 0
    for path, key_path, value, keys in walk(doc):
        text, kind = text_of(value, infer_numbers=False)
        out.fragments.append(Fragment(text=text, kind="json_value", json_path=path, column_key=key_path,
                                      value_type=kind))
        suspicious_keys += sum(1 for k in keys if detect(k))
    if suspicious_keys:
        out.unprocessed.append(Unprocessed("sensitive_json_keys", count=suspicious_keys))
    return out


def walk(node, path: str = "$", key_path: str = "$", depth: int = 0, seen: list | None = None):  # type: ignore[no-untyped-def]
    """Leaves in document order: (path, key path with [*], value, new keys)."""
    seen = [0] if seen is None else seen
    if depth > MAX_DEPTH:
        raise JsonTooComplex("depth")
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _child(v, f"{path}.{k}", f"{key_path}.{k}", depth, seen, [k])
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _child(v, f"{path}[{i}]", f"{key_path}[*]", depth, seen, [])
    else:
        seen[0] += 1
        if seen[0] > MAX_LEAVES:
            raise JsonTooComplex("leaves")
        yield path, key_path, node, []


def _child(value, path, key_path, depth, seen, keys):  # type: ignore[no-untyped-def]
    first = True
    for item in walk(value, path, key_path, depth + 1, seen):
        yield (*item[:3], (keys if first else []) + item[3])
        first = False
