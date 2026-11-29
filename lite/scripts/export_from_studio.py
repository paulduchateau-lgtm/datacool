"""Exporte depuis Datacool Studio ce que Datacool Lite doit reproduire à l'identique.

- ``src/generated/studio.ts`` : motifs des règles et des heuristiques, lexiques,
  catégories, bornes des tranches de montant. Studio reste la seule source de vérité :
  Lite ne recopie aucune expression à la main.
- ``conformance/vectors.json`` : résultats de Studio sur un corpus fictif (détection,
  dictionnaire, clés de résolution, validateurs, tranches, jetons altérés). Les tests
  de Lite comparent ses sorties à ces vecteurs.

Lancer depuis ``backend/`` : ``uv run python ../lite/scripts/export_from_studio.py``.
Corpus : données fictives uniquement. Ne jamais y mettre les jeux réservés B, C, D.
"""

import json
import re
from pathlib import Path

from datacool.entity_resolution.keys import resolution_key
from datacool.recognizers import heuristics as h
from datacool.recognizers import validators as v
from datacool.recognizers.consolidate import STRUCTURAL, detect
from datacool.recognizers.dictionary import TermRecognizer
from datacool.recognizers.fold import key as fold_key
from datacool.recognizers.lexicon import FIRST_NAMES, SENTENCE_WORDS
from datacool.recognizers.rules import RULES
from datacool.restoration.service import _ALTERED
from datacool.transformations.amounts import BOUNDS, to_range
from datacool.vault.mappings import CATEGORIES

LITE = Path(__file__).resolve().parents[1]

CORPUS = [
    "Bonjour, peux-tu préparer la synthèse du comité avec Hélène Marchetti et François Lebœuf de Nova Industrie ?",
    "Contact : claire.dubois@nova-industrie.fr ou 06 12 34 56 78, standard au +33 4 72 00 11 22.",
    "Merci de régler la facture sur l'IBAN FR76 3000 6000 0112 3456 7890 189, BIC : AGRIFRPP882.",
    "IBAN erroné : FR76 3000 6000 0112 3456 7890 188. SIREN 732 829 320, SIRET 732 829 320 00074.",
    "Numéro de sécurité sociale 1 84 12 75 108 042 31 et TVA FR 40 303 265 045.",
    "Le serveur 192.168.10.42 répond, voir https://intranet.nova.example/dossiers?id=12.",
    "La clé sk_live_51HxyzABCDEF1234567890 ne doit jamais circuler ; password = Tr0ub4dor&3x.",
    "Référence du dossier : NOV-2026-00412, ticket ABC-1234.",
    "Budget de 48 000 € HT pour le lot 2, puis 1,2 M€ en 2027 et douze mille euros de frais.",
    "Réunion le 14 novembre 2026, puis le 02/12/2026 et le 2027-01-15 ; bilan en mars 2027.",
    "M. Jean-Pierre Martin et Mme DURAND ont rencontré Dr Karim Benali.",
    "J. Lefèvre a validé avec Sophie Garnier et Thomas.",
    "Le fournisseur Métallerie Durand SAS a livré Aquitaine Industrie et Transports Lestrac.",
    "Le Groupe Horizon et la société Ardent Conseil travaillent sur le projet Orion.",
    "Adresse : 12 rue des Lilas, 69003 Lyon. Usine de Grenoble, site de Saint-Étienne.",
    "Paiement reçu. Contact Karim Benali, chez Banque Populaire.",
    "Rendez-vous avec Zoé Ferrandi (Ardent Conseil) le 3 décembre.",
    "Écrire à amélie.ngô@exemple.fr — appeler Jérôme au 07.88.99.00.11.",
    "Le Programme Atlas démarre ; l'opération Phénix est suspendue.",
    "Montants : 312 450 €, 15 k€, 2,5 Md€, 999 euros.",
    "Texte sans aucune donnée sensible, seulement des mots ordinaires.",
    "Appel international +44 20 7946 0958 et +1 415 555 0100.",
]

DICTIONARY_TERMS = [
    ("PER", "Hélène Marchetti"), ("PER", "Jérôme Castaño"), ("PER", "Zoé"),
    ("ORG", "Nova Industrie"), ("ORG", "Nova Industrie SAS"), ("ORG", "Ardent Conseil"),
    ("PRJ", "Orion"), ("ORG", "Horizon"),
]
DICTIONARY_TEXTS = [
    "hélène marchetti a vu NOVA   INDUSTRIE SAS hier, puis Nova Industrie.",
    "Le projet Orion avance ; l'horizon est clair mais Horizon signe.",
    "Zoé et zoé ne sont pas la même chose ; Jérôme Castaño confirme.",
    "Rien à signaler ici.",
]

KEY_SAMPLES = [
    ("MAIL", "  Claire.Dubois@Nova.FR "), ("TEL", "+33 6 12 34 56 78"), ("TEL", "0033612345678"),
    ("TEL", "06.12.34.56.78"), ("REF", "nov-2026-00412"), ("PER", "Mme Hélène  MARCHETTI"),
    ("PER", "Dr. Karim Benali"), ("ORG", "Métallerie Durand SAS"), ("ORG", "Nova Industrie"),
    ("PRJ", "Projet Orion"), ("LOC", "Saint-Étienne"), ("ORG", "L'Œuvre & Cie"),
]

VALIDATOR_SAMPLES = {
    "iban": ["FR76 3000 6000 0112 3456 7890 189", "FR76 3000 6000 0112 3456 7890 188", "DE89370400440532013000"],
    "siren": ["732 829 320", "732 829 321"],
    "siret": ["73282932000074", "73282932000075"],
    "nir": ["1 84 12 75 108 042 31", "1 84 12 75 108 042 36", "2 69 05 2A 004 015 63"],
    "vat_fr": ["FR 40 303 265 045", "FR 41 303 265 045"],
    "ipv4": ["192.168.10.42", "999.1.1.1", "10.0.0.256"],
    "luhn": ["4539578763621486", "4539578763621487"],
}

RANGE_SAMPLES = ["48 000 €", "1,2 M€", "15 k€", "2,5 Md€", "999 euros", "312 450 €", "abc", "12000000000 €"]

ALTERED_SAMPLES = [
    "Voir [[PER_7F2A91]] et [[ORG_00A1B2]].",
    "Altérés : [PER_7F2A91], [[per_7f2a91]], PER 7F2A91, [[ PER-7F2A91 ]].",
    "Pas un jeton : [[XYZ_7F2A91]] ni [[PER_7F2A9]].",
]


def with_flags(p: re.Pattern[str]) -> str:
    """Pattern source with its compile-time IGNORECASE flag made inline (Lite reads only the source)."""
    if p.flags & re.IGNORECASE and not p.pattern.startswith("(?i)"):
        return "(?i)" + p.pattern
    return p.pattern


def span_dict(text: str, s) -> dict:
    return {"start": s.start, "end": s.end, "text": text[s.start:s.end], "category": s.category,
            "confidence": s.confidence, "detector": s.detector, "secret": s.secret}


def main() -> None:
    studio = {
        "source": "datacool-studio",
        "categories": CATEGORIES.split("|"),
        "rules": [{"category": c, "detector": d, "pattern": with_flags(p), "validator": f.__name__ if f else None,
                   "secret": s} for c, d, p, f, s in RULES],
        "structural": sorted(STRUCTURAL),
        "heuristics": {name: with_flags(getattr(h, name)) for name in (
            "_CIVILITY", "_INITIAL", "_FIRST_LAST", "_LEGAL", "_ORG_AFTER", "_ORG_BEFORE", "_ORG_PREFIX",
            "_PROJECT", "_ADDRESS", "_POSTCODE_CITY", "_SITE")},
        "first_names": sorted(FIRST_NAMES),
        "sentence_words": sorted(SENTENCE_WORDS),
        "amount_bounds": BOUNDS,
        "altered_token": with_flags(_ALTERED),
    }
    vectors = {
        "detect": [{"text": t, "spans": [span_dict(t, s) for s in detect(t)]} for t in CORPUS],
        "dictionary": {
            "terms": DICTIONARY_TERMS,
            "cases": [{"text": t, "spans": [span_dict(t, s) for s in TermRecognizer(
                DICTIONARY_TERMS, name="dictionary", confidence=0.95).analyze(t, "fr")]} for t in DICTIONARY_TEXTS],
            "capitalised": [{"text": t, "spans": [span_dict(t, s) for s in TermRecognizer(
                DICTIONARY_TERMS, name="known_value", confidence=0.9, min_length=3,
                capitalised_single_words=True).analyze(t, "fr")]} for t in DICTIONARY_TEXTS],
        },
        "resolution_keys": [{"category": c, "value": x, "key": resolution_key(c, x)} for c, x in KEY_SAMPLES],
        "fold_keys": [{"value": x, "key": fold_key(x)} for _, x in KEY_SAMPLES],
        "validators": {name: [{"value": x, "valid": getattr(v, name)(x)} for x in xs]
                       for name, xs in VALIDATOR_SAMPLES.items()},
        "ranges": [{"value": x, "range": to_range(x)} for x in RANGE_SAMPLES],
        "altered": [{"text": t, "matches": [{"match": m.group(), "category": m.group(1).upper(),
                                              "hex": m.group(2).upper(), "start": m.start()}
                                             for m in _ALTERED.finditer(t)]} for t in ALTERED_SAMPLES],
    }
    (LITE / "src/generated").mkdir(parents=True, exist_ok=True)
    (LITE / "conformance").mkdir(exist_ok=True)
    (LITE / "src/generated/studio.ts").write_text(
        "// Généré par scripts/export_from_studio.py depuis Datacool Studio. Ne pas modifier à la main.\n"
        "export const STUDIO = " + json.dumps(studio, ensure_ascii=False, indent=1) + " as const;\n")
    (LITE / "conformance/vectors.json").write_text(json.dumps(vectors, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(RULES)} règles, {len(studio['heuristics'])} heuristiques, {len(CORPUS)} textes exportés")


if __name__ == "__main__":
    main()
