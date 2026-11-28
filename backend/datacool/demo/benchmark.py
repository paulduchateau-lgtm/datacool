"""Detection benchmark on the annotated Nova corpus.

Runs the real pipeline (extraction, OCR, detection, propagation) in a
throw-away data folder with a throw-away key, then compares occurrences with
the hand annotations. Every policy detects every category for the
measurement (LOC and DATE included). Prints measured numbers only.
"""

import tempfile
import time
from collections import Counter
from pathlib import Path

from sqlalchemy import select

from datacool.config import KeySource, Settings
from datacool.context import set_context
from datacool.demo.annotations import ANNOTATIONS
from datacool.demo.holdout import HOLDOUT
from datacool.documents import extraction_store
from datacool.documents.models import Document
from datacool.documents.service import import_document
from datacool.entity_resolution.models import EntityOccurrence
from datacool.jobs.models import TERMINAL, Job, JobStatus
from datacool.jobs.runner import JobRunner
from datacool.ocr import get_engine
from datacool.policies.models import Policy
from datacool.projects.service import create_project
from datacool.recognizers.fold import key
from datacool.security import crypto


def _match(expected: str, found: str) -> bool:
    a, b = key(expected), key(found)
    return a == b or (a in b and len(a) >= 0.6 * len(b)) or (b in a and len(b) >= 0.6 * len(a))


def _texts(prefix: str, items: list[tuple[str, list[tuple[str, str]]]]) -> dict:
    return {f"{prefix}_{i:02d}.txt": (text.encode(), expected) for i, (text, expected) in enumerate(items)}


def run(corpus: Path, model: str | None = None, models_dir: Path | None = None) -> dict:
    """``model``: GLiNER model name, or None for rules and heuristics only."""
    from datacool.demo.holdout_c import HOLDOUT_C
    from datacool.demo.holdout_en import HOLDOUT_EN

    sets = {
        "nova": {name: ((corpus / name).read_bytes(), expected) for name, expected in ANNOTATIONS.items()},
        "holdout_b_fr": _texts("b", HOLDOUT),
        "holdout_c_fr": _texts("c", HOLDOUT_C),
        "holdout_d_en": _texts("d", HOLDOUT_EN),
    }
    load_seconds = None
    if model:
        from datacool.ner.engine import get_model

        started = time.monotonic()
        get_model(models_dir, model)
        load_seconds = round(time.monotonic() - started, 1)
    out = {name: _run(items, model, models_dir) for name, items in sets.items()}
    import resource
    import sys

    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {"model": model or "aucun (règles et heuristiques)", "model_load_seconds": load_seconds,
            "peak_rss_mb": round(rss / (1e6 if sys.platform == "darwin" else 1e3)), "sets": out}


def _run(items: dict[str, tuple[bytes, list[tuple[str, str]]]], model: str | None, models_dir: Path | None) -> dict:
    from datacool.db import session_factory
    from datacool.main import build_context
    from datacool.processing import pipeline  # noqa: F401  registers the job

    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=Path(tmp), key_source=KeySource.ENV, allow_env_key=True,
                            master_key_hex=crypto.new_key().hex(), job_workers=1, models_dir=models_dir)
        ctx = build_context(settings)
        set_context(ctx)
        with session_factory()() as s:
            project = create_project(s, ctx, name="Benchmark", description=None, language="fr",
                                     policy_slug="juridique-standard", retention_days=None)
            policy = s.get(Policy, project.default_policy_id)
            policy.rules = {c: {**r, "detect": True} for c, r in policy.rules.items()}
            if model:
                policy.ner = {**policy.ner, "model": model}
            else:  # explicit measurement without NER: the policy keeps no NER category
                policy.ner = {**policy.ner, "labels": {}}
            s.commit()
            names = {}
            for name, (data, _) in items.items():
                names[import_document(s, ctx, project.id, name, data).id] = name
        runner = JobRunner(ctx, 1)
        started = time.monotonic()
        job_id = runner.submit("project.process", project_id=project.id, payload={"project_id": project.id})
        while True:
            with session_factory()() as s:
                status = s.get(Job, job_id).status
            if status in TERMINAL:
                break
            time.sleep(0.1)
        runner.shutdown()
        if status != JobStatus.SUCCEEDED:
            raise RuntimeError(f"processing {status}")
        elapsed = time.monotonic() - started
        with session_factory()() as s:
            keys = ctx.vault.project_keys(s, project.id)
            found: dict[str, list[tuple[str, str]]] = {}
            for doc in s.scalars(select(Document).where(Document.project_id == project.id)):
                nd = extraction_store.load(ctx, keys, doc)
                found[names[doc.id]] = [
                    (o.category, nd.fragments[o.fragment_index].text[o.text_start:o.text_end])
                    for o in s.scalars(select(EntityOccurrence).where(EntityOccurrence.document_id == doc.id))
                ]
    truth = {name: expected for name, (_, expected) in items.items()}
    return {"metrics": _score(found, truth), "coverage": _covered(found, truth), "seconds": round(elapsed, 1),
            "ocr_engine": getattr(get_engine(), "name", None), "errors": _errors(found, truth)}


def _covered(found: dict[str, list[tuple[str, str]]], truth: dict[str, list[tuple[str, str]]]) -> dict:
    """Confidentiality view: an annotated mention is protected if any
    detection, whatever its category or boundaries, contains it."""
    protected, total, missed = Counter(), Counter(), []
    for name, expected in truth.items():
        values = [key(v) for _, v in found.get(name, [])]
        for category, value in expected:
            total[category] += 1
            if any(key(value) in v for v in values):
                protected[category] += 1
            else:
                missed.append(f"{category} {value!r}")
    return {"by_category": {c: f"{protected[c]}/{total[c]}" for c in sorted(total)},
            "protected": sum(protected.values()), "total": sum(total.values()), "unprotected": missed}


def _score(found: dict[str, list[tuple[str, str]]], truth: dict[str, list[tuple[str, str]]]) -> dict:
    tp, fn, fp = Counter(), Counter(), Counter()
    for name, expected in truth.items():
        pool = list(found.get(name, []))
        for category, value in expected:
            hit = next((f for f in pool if f[0] == category and _match(value, f[1])), None)
            if hit:
                pool.remove(hit)
                tp[category] += 1
            else:
                fn[category] += 1
        for category, _ in pool:
            fp[category] += 1
    out = {}
    for category in sorted(set(tp) | set(fn) | set(fp)):
        p = tp[category] / (tp[category] + fp[category]) if tp[category] + fp[category] else 0.0
        r = tp[category] / (tp[category] + fn[category]) if tp[category] + fn[category] else 0.0
        out[category] = {"expected": tp[category] + fn[category], "found": tp[category], "false_positives": fp[category],
                         "precision": round(p, 3), "recall": round(r, 3),
                         "f1": round(2 * p * r / (p + r), 3) if p + r else 0.0}
    return out


def _errors(found: dict[str, list[tuple[str, str]]], truth: dict[str, list[tuple[str, str]]]) -> dict:
    """Missed and spurious detections (fictional values only: safe to print)."""
    missed, spurious = [], []
    for name, detections in found.items():
        expected = list(truth[name])
        for category, value in detections:
            hit = next((e for e in expected if e[0] == category and _match(e[1], value)), None)
            if hit:
                expected.remove(hit)
            else:
                spurious.append(f"{category} {value!r}")
        missed += [f"{category} {value!r}" for category, value in expected]
    return {"missed": missed, "spurious": spurious}
