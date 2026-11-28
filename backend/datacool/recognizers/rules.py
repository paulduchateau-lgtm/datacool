"""Level 1: deterministic detection (patterns + checksum validators).

A pattern match whose checksum fails is not discarded: it is kept with a
lower confidence, because a typo in an IBAN is still an IBAN.
"""

import re
from collections.abc import Callable

from datacool.recognizers import validators as v
from datacool.recognizers.interfaces import Span

_MONTHS = "janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre"
_NUMBER_WORDS = (r"(?:un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|"
                 r"vingts?|trente|quarante|cinquante|soixante|cents?|mille|millions?|milliards?|et)")

# (category, detector, pattern, validator or None, flags)
RULES: list[tuple[str, str, re.Pattern[str], Callable[[str], bool] | None, bool]] = [
    ("MAIL", "rules.email", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), None, False),
    ("REF", "rules.iban", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b"), v.iban, False),
    ("REF", "rules.vat", re.compile(r"\bFR ?\d{2} ?\d{3} ?\d{3} ?\d{3}\b"), v.vat_fr, False),
    ("REF", "rules.nir", re.compile(r"\b[12] ?\d{2} ?\d{2} ?(?:\d{2}|2A|2B) ?\d{3} ?\d{3} ?\d{2}\b"), v.nir, False),
    ("REF", "rules.siret", re.compile(r"\b\d{3} ?\d{3} ?\d{3} ?\d{5}\b"), v.siret, False),
    ("REF", "rules.siren", re.compile(r"\b\d{3} ?\d{3} ?\d{3}\b"), v.siren, False),
    ("REF", "rules.bic", re.compile(r"(?<=BIC)\s*:?\s*([A-Z]{4}[A-Z]{2}[A-Z0-9]{2}(?:[A-Z0-9]{3})?)\b"), None, False),
    ("TEL", "rules.phone_fr", re.compile(r"(?<![\d+])(?:\+33 ?|0033 ?|0)[1-9](?:[ .-]?\d{2}){4}\b"), None, False),
    ("TEL", "rules.phone_intl", re.compile(r"(?<![\w+])\+(?!33)\d{1,3}(?:[ .-]?\d{1,4}){3,5}\b"), None, False),
    ("REF", "rules.ip", re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), v.ipv4, False),
    ("REF", "rules.url", re.compile(r"\bhttps?://[^\s<>\"')\]]+"), None, False),
    ("REF", "rules.api_key", re.compile(
        r"\b(?:sk|pk|rk)[-_](?:live|test)?[-_]?[A-Za-z0-9]{16,}\b|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}\b"
        r"|\bxox[abpr]-[A-Za-z0-9-]{10,}\b|\bAIza[0-9A-Za-z_-]{35}\b"), None, True),
    ("REF", "rules.secret_assignment", re.compile(
        r"(?i)(?:api[_ -]?key|secret|token|password|mot de passe|passwd)\s*[:=]\s*[\"']?([^\s\"',;]{8,})"), None, True),
    ("REF", "rules.reference", re.compile(r"\b[A-Z]{2,5}-(?:\d{4}-)?\d{3,6}\b"), None, False),
    ("MNT", "rules.amount", re.compile(
        r"(?<![\w,.])\d{1,3}(?:[  .]\d{3})*(?:,\d+)?\s?(?:k€|M€|Md€|€|EUR|euros?|K€)(?:\s?HT|\s?TTC)?"
        r"|(?<![\w,.])\d+(?:,\d+)?\s?(?:k€|M€|Md€|€|EUR|euros?)"), None, False),
    ("MNT", "rules.amount_words", re.compile(
        rf"(?i)\b{_NUMBER_WORDS}(?:[ -]{_NUMBER_WORDS})*\s+(?:d')?euros\b"), None, False),
    ("DATE", "rules.date", re.compile(
        rf"(?i)\b\d{{1,2}}(?:er)?\s+(?:{_MONTHS})\s+\d{{4}}\b|\b\d{{1,2}}/\d{{1,2}}/\d{{2,4}}\b|\b\d{{4}}-\d{{2}}-\d{{2}}\b"
        rf"|\b(?:{_MONTHS})\s+\d{{4}}\b|\b\d{{1,2}}(?:er)?\s+(?:{_MONTHS})\b"), None, False),
]


class RuleRecognizer:
    name = "rules"

    def analyze(self, text: str, language: str) -> list[Span]:
        spans = []
        for category, detector, pattern, validator, secret in RULES:
            for m in pattern.finditer(text):
                group = 1 if m.groups() and m.group(1) else 0
                start, end = m.span(group)
                value = m.group(group)
                if validator is None:
                    confidence = 0.95 if secret or category in ("MAIL", "TEL") else 0.85
                elif validator(value):
                    confidence = 0.99
                elif detector in ("rules.iban",):
                    confidence = 0.7  # IBAN-shaped with a bad checksum: still flagged
                else:
                    continue  # 9 random digits are not a SIREN
                spans.append(Span(start, end, category, confidence, detector, secret))
        return spans
