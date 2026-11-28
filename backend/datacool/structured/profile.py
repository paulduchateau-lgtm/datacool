"""Column profiling: header hints + value shapes + types → a proposed rule.

A proposal is only a default: the person can change any column, and an
explicit rule (``ColumnRule``) always wins.
"""

import re
from collections import Counter
from dataclasses import dataclass, field

from datacool.ingestion.interfaces import Fragment, NormalisedDocument
from datacool.recognizers.fold import key as fold_key
from datacool.recognizers.rules import RuleRecognizer

# Folded header words → (category, role). Order matters: first match wins.
HINTS: list[tuple[str, str | None, str | None]] = [
    (r"api ?key|apikey|token|secret|password|mot de passe|mdp|passwd", "REF", "secret"),
    (r"prenom|first ?name|given ?name", "PER", "first_name"),
    (r"^nom$|last ?name|surname|nom de famille", "PER", "last_name"),
    (r"matricule|employee ?id|id salarie|numero salarie", "REF", "person_key"),
    (r"e ?mail|courriel|adresse mail", "MAIL", None),
    (r"tel|phone|mobile|portable|fax", "TEL", None),
    (r"iban|bic|swift|siren|siret|tva|vat|nir|secu|passeport|passport", "REF", None),
    (r"(^|[ _])(id|ref|code|numero|num|no)([ _]|$)|_id$|^id|ref$|facture|invoice|customer|client ref|vendor", "REF", None),
    (r"montant|amount|prix|price|total|salaire|salary|remuneration|ca( |_|$)|chiffre|budget|cout|loyer", "MNT", None),
    (r"date|entree|sortie|naissance|birth|created|updated|echeance|debut|fin", "DATE", None),
    (r"adresse|address|ville|city|code postal|cp$|zip|pays|country|site", "LOC", None),
    (r"societe|entreprise|company|raison sociale|fournisseur|supplier|client|organisation|employeur", "ORG", None),
    (r"responsable|manager|contact|collaborateur|interlocuteur|auteur|owner|signataire", "PER", None),
    (r"projet|project|programme|operation", "PRJ", None),
    (r"commentaire|comment|note|remarque|description|libelle|observation|motif", None, "free_text"),
]
FREE_TEXT_MIN_LENGTH = 30
_rules = RuleRecognizer()


@dataclass
class ColumnProfile:
    table: int | None
    sheet: str | None
    column_key: str
    index: int | None
    cells: list[int] = field(default_factory=list)  # fragment indices
    types: Counter = field(default_factory=Counter)
    distinct: int = 0
    empty: int = 0
    category: str | None = None
    role: str | None = None
    evidence: str = "none"  # header | values | type | none


def columns(nd: NormalisedDocument) -> list[ColumnProfile]:
    """Group cells by column (sheet + header for tables, key path for JSON)."""
    by_key: dict[tuple, ColumnProfile] = {}
    for i, f in enumerate(nd.fragments):
        if f.kind not in ("table_cell", "json_value") or f.column_key is None:
            continue
        k = (f.sheet, f.column_key)
        p = by_key.setdefault(k, ColumnProfile(f.table, f.sheet, f.column_key, f.column))
        p.cells.append(i)
        p.types[f.value_type or "string"] += 1
    for p in by_key.values():
        values = [nd.fragments[i].text.strip() for i in p.cells]
        p.empty = sum(1 for v in values if not v)
        p.distinct = len({v for v in values if v})
        _classify(p, [v for v in values if v], nd.fragments)
    return list(by_key.values())


def _classify(p: ColumnProfile, values: list[str], fragments: list[Fragment]) -> None:
    header = fold_key(p.column_key.rsplit(".", 1)[-1].replace("[*]", ""))
    for pattern, category, role in HINTS:
        if re.search(pattern, header):
            p.category, p.role, p.evidence = category, role, "header"
            break
    sample = values[:300]
    if sample and p.role != "secret":
        shapes = Counter(_whole_value_category(v) for v in sample)
        best, hits = shapes.most_common(1)[0]
        if best and hits >= 0.6 * len(sample) and (p.category is None or p.evidence != "header" or best == p.category):
            p.category, p.evidence = best, "values"
    if p.category is None and sample and p.types.get("string", 0) + p.types.get("empty", 0) >= 0.5 * len(p.cells):
        # Text without a certain category: every cell goes through full
        # detection (NER, rules, heuristics). Never left in clear by default.
        p.role = p.role or "detect"
        p.evidence = p.evidence if p.evidence != "none" else "type"


def _whole_value_category(value: str) -> str | None:
    """Category of a rule match covering (almost) the whole value."""
    for span in _rules.analyze(value, "fr"):
        if span.end - span.start >= 0.9 * len(value) and span.confidence >= 0.85:
            return span.category
    return None
