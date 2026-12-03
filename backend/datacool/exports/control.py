"""Second analysis of the rebuilt content, before anything leaves Datacool.

Blocking: a known original value is still present, or a validated
identifier (IBAN, SIREN, e-mail, phone, secret...) was missed. Warnings: a
possible name or reference remains. Passing these checks is not a proof of
anonymisation.
"""

import re

from datacool.recognizers.dictionary import TermRecognizer
from datacool.recognizers.heuristics import HeuristicRecognizer
from datacool.recognizers.rules import RuleRecognizer
from datacool.transformations.amounts import RANGE_RE
from datacool.transformations.apply import DELETED
from datacool.vault.mappings import TOKEN_RE

_STRICT = {"MAIL", "TEL"}
_rules, _heuristics = RuleRecognizer(), HeuristicRecognizer()


def _mask(text: str, generated: set[str] = frozenset()) -> str:  # type: ignore[assignment]
    """Blank out pseudonyms, markers and the fictitious values this export
    produced (exact strings only), keeping offsets."""
    patterns = [TOKEN_RE, RANGE_RE, re.compile(re.escape(DELETED))]
    if generated:
        patterns.append(re.compile("|".join(re.escape(g) for g in sorted(generated, key=len, reverse=True))))
    for pattern in patterns:
        text = pattern.sub(lambda m: " " * len(m.group()), text)
    return text


def known_values(text: str, protected: set[tuple[str, str]], kept: set[str],
                 generated: set[str] = frozenset()) -> list[tuple[str, str, dict]]:  # type: ignore[assignment]
    """Only the "known value still present" check, for raw content where the
    identifier rules would misfire (XML attributes, namespaces, style names)."""
    masked = _mask(text, generated)
    terms = [(cat, v) for cat, v in protected if len(v.strip()) >= 3 and v not in kept]
    found = TermRecognizer(terms, name="control", confidence=1.0, capitalised_single_words=True).analyze(masked, "fr")
    return [("known_value_in_output", "blocking",
             {"category": c, "count": sum(1 for s in found if s.category == c)}) for c in sorted({s.category for s in found})]


def check(output: str, protected: set[tuple[str, str]], kept: set[str], rules: dict,
          accepted: set[str], generated: set[str] = frozenset()) -> list[tuple[str, str, dict]]:  # type: ignore[assignment]
    text = _mask(output, generated)
    issues: list[tuple[str, str, dict]] = []
    terms = [(cat, v) for cat, v in protected if len(v.strip()) >= 3 and v not in kept]
    found = TermRecognizer(terms, name="control", confidence=1.0, capitalised_single_words=True).analyze(text, "fr")
    for category in sorted({s.category for s in found}):
        issues.append(("known_value_in_output", "blocking",
                       {"category": category, "count": sum(1 for s in found if s.category == category)}))
    kept_folded = {k.casefold() for k in kept}
    for span in _rules.analyze(text, "fr"):
        value = text[span.start:span.end]
        if value.casefold() in kept_folded or rules.get(span.category, {}).get("transformation") == "keep":
            if not span.secret:
                continue
        strict = span.secret or span.confidence >= 0.99 or span.category in _STRICT
        if strict and "residual_identifier" not in accepted:
            issues.append(("residual_identifier", "blocking", {"category": span.category}))
        elif span.category in ("REF",):
            issues.append(("residual_possible_identifier", "warning", {"category": span.category}))
    for span in _heuristics.analyze(text, "fr"):
        value = text[span.start:span.end]
        if value.casefold() not in kept_folded and rules.get(span.category, {}).get("transformation") == "token":
            issues.append(("residual_possible_name", "warning", {"category": span.category}))
    return _merge(issues)


def _merge(issues: list[tuple[str, str, dict]]) -> list[tuple[str, str, dict]]:
    merged: dict[tuple[str, str, str], dict] = {}
    for code, severity, details in issues:
        key = (code, severity, details.get("category", ""))
        entry = merged.setdefault(key, {"category": details.get("category"), "count": 0})
        entry["count"] += details.get("count", 1)
    return [(code, severity, details) for (code, severity, _), details in merged.items()]
