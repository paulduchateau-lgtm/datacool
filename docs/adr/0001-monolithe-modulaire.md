# ADR 0001 — Monolithe modulaire Python/FastAPI

Statut : accepté (phase 2, 28 nov. 2026)

## Contexte

Datacool doit fonctionner sur un Mac seul et sur un serveur Linux, sans service SaaS, avec des moteurs NLP et OCR Python (Presidio, GLiNER, Docling, RapidOCR).

## Décision

- Un seul processus FastAPI (Python 3.12, uv) découpé en modules : `projects`, `documents`, `ingestion`, `ocr`, `extraction`, `recognizers`, `entity_resolution`, `policies`, `transformations`, `vault`, `validation`, `exports`, `restoration`, `audit`, `security`, `jobs`.
- Les modules communiquent par appels de fonctions et par la base, pas par le réseau.
- Les moteurs remplaçables (connecteurs documentaires, détecteurs) passent par des interfaces (`ingestion/interfaces.py`, `recognizers/interfaces.py`).

## Conséquences

- Pas de file de messages ni de microservices à exploiter.
- Les traitements longs passent par le module `jobs` (ADR 0004).
- Python 3.12 et non 3.13/3.14 : les roues de plusieurs bibliothèques NLP sont encore à vérifier sur les versions plus récentes.
