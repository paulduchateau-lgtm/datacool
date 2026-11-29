"""Text transmission: the entry point for client applications (e.g. before
sending a prompt to an external LLM).

Fail closed: if the policy needs the NER engine and it is unavailable, or if
the second analysis still finds a protected value, the call fails and no
text is returned. There is no option to get the original text back instead.
The texts are not stored; entities and mappings are (they make restoration
and cross-conversation consistency possible).
"""

import re
from collections import Counter
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.accounts.actor import current as current_actor
from datacool.audit import service as audit
from datacool.context import AppContext
from datacool.entity_resolution.models import Entity
from datacool.entity_resolution.service import Resolver, canonical, known_terms, suggest, token_categories
from datacool.exports import control
from datacool.ner import service as ner_service
from datacool.policies.models import Policy
from datacool.processing.detection import dictionary_recognizer
from datacool.processing.pipeline import project_ner, project_rules
from datacool.projects.service import get_project
from datacool.recognizers.consolidate import detect
from datacool.recognizers.dictionary import TermRecognizer
from datacool.transformations.apply import render
from datacool.transformations.dates import offset_days
from datacool.transmissions.models import Transmission
from datacool.vault import mappings

MAX_CHARACTERS = 200_000
_PARAGRAPH = re.compile(r"[^\n]+(?:\n(?![ \t]*\n)[^\n]*)*")


class TransmissionRefused(Exception):
    def __init__(self, code: str, transmission_id: str | None = None, details: dict | None = None) -> None:
        super().__init__(code)
        self.code, self.transmission_id, self.details = code, transmission_id, details or {}


@dataclass
class Result:
    transmission: Transmission
    text: str
    entities: list[dict] = field(default_factory=list)
    checks: list[dict] = field(default_factory=list)


def transmit(session: Session, app: AppContext, project_id: str, text: str, *, language: str | None = None,
             context: dict | None = None) -> Result:
    project = get_project(session, project_id)
    if len(text) > MAX_CHARACTERS:
        raise TransmissionRefused("text_too_large")
    keys = app.vault.project_keys(session, project_id)
    rules, ner_config = project_rules(session, project), project_ner(session, project)
    policy = session.get(Policy, project.default_policy_id)
    lang = language or project.language
    record = Transmission(project_id=project_id, policy_version=policy.version if policy else 0, engines="",
                          context=context or {}, actor_id=_actor_id(),
                          date_shift=rules.get("DATE", {}).get("transformation") == "shift")
    ner, missing = ner_service.load_or_none(app.settings, rules, ner_config)
    record.engines = ",".join(["rules", "heuristics", "dictionary", *([ner_service.engine_label(ner_config)] if ner else [])])
    if missing:
        _close(session, record, "engine_unavailable", {"reason": missing}, len(text))
        raise TransmissionRefused("privacy_engine_unavailable", record.id, {"reason": missing})

    try:
        spans = _detect(session, keys, text, lang, ner, rules)
    except ner_service.NerUnavailable as exc:  # NER process died during this detection
        _close(session, record, "engine_unavailable", {"reason": exc.code}, len(text))
        raise TransmissionRefused("privacy_engine_unavailable", record.id, {"reason": exc.code}) from None
    resolver, categories, shift = Resolver(session, keys), token_categories(rules), offset_days(keys.lookup)
    parts, cursor, used, strategies, protected, kept = [], 0, {}, Counter(), set(), set()
    for span in spans:
        value = text[span.start:span.end]
        transformation = rules.get(span.category, {}).get("transformation", "token")
        entity = resolver.entity_for(span.category, value, span.confidence) \
            if span.category in categories and not span.secret else None
        if entity is not None and entity.review_status == "keep":
            transformation = "keep"
        pseudonym = mappings.pseudonym_for(session, entity) if entity is not None else None
        rep = render(span.category, value, transformation, pseudonym=pseudonym, secret=span.secret, shift_days=shift)
        strategies[rep.strategy] += 1
        (kept.add(value) if rep.strategy == "keep" else protected.add((span.category, value)))
        if rep.strategy == "token" and pseudonym:
            used[pseudonym] = (span.category, entity.id)
        parts += [text[cursor:span.start], rep.text]
        cursor = span.end
    parts.append(text[cursor:])
    output = "".join(parts)
    suggest(session, keys)

    known = {(e.entity_type, canonical(keys, e)) for e in session.scalars(
        select(Entity).where(Entity.project_id == project_id, Entity.review_status != "keep"))}
    issues = control.check(output, protected | known, kept, rules, set())
    checks = [{"code": c, "severity": s, **d} for c, s, d in issues]
    if any(c["severity"] == "blocking" for c in checks):
        _close(session, record, "blocked", {"checks": checks, "strategies": dict(strategies)}, len(text))
        raise TransmissionRefused("transmission_blocked", record.id, {"checks": checks})
    record.mapping_version = mappings.freeze(session, project_id)
    _close(session, record, "passed", {"checks": checks, "strategies": dict(strategies)}, len(text))
    entities = [{"pseudonym": p, "category": c, "external_refs": _visible_refs(session, keys, entity_id)}
                for p, (c, entity_id) in used.items()]
    return Result(record, output, entities, checks)


def _detect(session: Session, keys, text: str, language: str, ner, rules: dict) -> list:  # type: ignore[no-untyped-def]
    """Paragraph by paragraph (NER windows stay small), offsets mapped back
    to the whole text. Values already known in the project are searched too."""
    known = TermRecognizer(known_terms(session, keys, token_categories(rules)), name="known_value",
                           confidence=0.9, min_length=3, capitalised_single_words=True)
    extra = (dictionary_recognizer(session, keys), known)
    paragraphs = [(m.start(), m.group()) for m in _PARAGRAPH.finditer(text)]
    model = ner.analyze_batch([p for _, p in paragraphs], language) if ner else [[] for _ in paragraphs]
    out = []
    for (offset, paragraph), model_spans in zip(paragraphs, model, strict=True):
        for span in detect(paragraph, language, extra=extra, precomputed=model_spans):
            if span.secret or rules.get(span.category, {}).get("detect"):
                out.append(type(span)(span.start + offset, span.end + offset, span.category, span.confidence,
                                      span.detector, span.secret))
    return out


def _close(session: Session, record: Transmission, status: str, report: dict, characters: int) -> None:
    record.status, record.report = status, {**report, "characters": characters}
    session.add(record)
    session.flush()
    audit.record(session, "transmission." + status, project_id=record.project_id, object_type="transmission",
                 object_id=record.id, characters=characters,
                 tokens=int(report.get("strategies", {}).get("token", 0)), mapping_version=record.mapping_version)
    session.commit()


def _visible_refs(session: Session, keys, entity_id: str) -> list[dict]:  # type: ignore[no-untyped-def]
    """A client sees its own identifiers (source = its account name); all of
    them only with registry:read. An id can itself be revealing."""
    from datacool.entity_resolution.views import external_refs

    actor = current_actor.get()
    if actor is None or actor.allows("registry:read"):
        return external_refs(session, keys, [entity_id]).get(entity_id, [])
    return external_refs(session, keys, [entity_id], only_source=actor.name).get(entity_id, [])


def _actor_id() -> str | None:
    actor = current_actor.get()
    return actor.id if actor else None
