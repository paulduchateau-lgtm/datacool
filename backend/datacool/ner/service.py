"""Which NER engine a project needs, and whether it is available.

No silent fallback: if the policy needs the model and it cannot be loaded,
callers get NerUnavailable and must put the work in degraded mode (documents
in exception, exports refused), never continue with weaker detection.
"""

from datacool.config import Settings
from datacool.ner.engine import NerUnavailable, get_model
from datacool.policies.templates import DEFAULT_NER
from datacool.recognizers.gliner import GlinerRecognizer
from datacool.recognizers.interfaces import EntityRecognizer

__all__ = ["NerUnavailable", "config_of", "engine_label", "recognizer_for", "required"]


def config_of(ner: dict | None) -> dict:
    return {**DEFAULT_NER, **(ner or {})}


def required(rules: dict, ner: dict | None) -> bool:
    """True if a category detected by the model must be protected."""
    categories = set(config_of(ner)["labels"].values())
    return any(rules.get(c, {}).get("detect") and rules.get(c, {}).get("transformation") != "keep"
               for c in categories)


def recognizer_for(settings: Settings, ner: dict | None) -> EntityRecognizer:
    cfg = config_of(ner)
    model = get_model(settings.model_root, cfg["model"])
    return GlinerRecognizer(model, cfg["model"], cfg["labels"], float(cfg["threshold"]))


def engine_label(ner: dict | None) -> str:
    return config_of(ner)["model"]


def load_or_none(settings: Settings, rules: dict, ner: dict | None) -> tuple[EntityRecognizer | None, str | None]:
    """(recognizer, None) when available; (None, reason code) in degraded mode;
    (None, None) when the policy needs no NER at all."""
    if not required(rules, ner):
        return None, None
    try:
        return recognizer_for(settings, ner), None
    except NerUnavailable as exc:
        return None, exc.code
