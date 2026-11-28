"""Built-in policy templates, matching the taxonomy of the mockups.

Categories: PER ORG PRJ MAIL TEL REF MNT LOC DATE.
Transformations: token (reversible through the vault), range (not restorable),
delete (no trace), keep (left in clear, listed in the batch summary).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.policies.models import Policy

CATEGORIES = ("PER", "ORG", "PRJ", "MAIL", "TEL", "REF", "MNT", "LOC", "DATE")
TRANSFORMATIONS = ("token", "range", "delete", "keep", "shift")
# Transformations whose original value can be restored from the vault.
RESTORABLE = {"token", "shift"}


def _rules(**overrides: str) -> dict:
    base = {c: "token" for c in CATEGORIES} | {"MNT": "range", "LOC": "keep", "DATE": "keep"}
    base |= overrides
    return {
        c: {"detect": t != "keep", "transformation": t, "if_uncertain": "distinct_token"}
        for c, t in base.items()
    }


TEMPLATES: dict[str, dict] = {
    "juridique-standard": {"name": "Juridique standard", "review": False, "rules": _rules()},
    "ressources-humaines": {
        "name": "Ressources humaines",
        "review": True,
        "rules": _rules(LOC="token", DATE="shift"),
    },
    "sante-renforcee": {
        "name": "Santé renforcée",
        "review": True,
        "rules": _rules(LOC="token", DATE="shift", MNT="delete"),
    },
    "collectivite": {"name": "Collectivité", "review": False, "rules": _rules(LOC="token")},
    "personnalisee": {"name": "Personnalisée", "review": False, "rules": _rules()},
}


DEFAULT_NER = {"model": "gliner_multi-v2.1", "threshold": 0.5,
               "labels": {"person": "PER", "organization": "ORG", "project": "PRJ"}}


def seed_templates(session: Session) -> None:
    existing = set(session.scalars(select(Policy.slug).where(Policy.project_id.is_(None))))
    for slug, t in TEMPLATES.items():
        if slug not in existing:
            session.add(
                Policy(slug=slug, name=t["name"], human_review_required=t["review"], rules=t["rules"],
                       ner=dict(DEFAULT_NER))
            )
    session.commit()
