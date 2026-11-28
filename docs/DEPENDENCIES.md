# Dépendances et licences

Relevé le 28 nov. 2026 depuis les métadonnées des paquets installés (`uv.lock`).

## Exécution

| Paquet | Version | Licence |
|---|---|---|
| fastapi | 0.165.0 | MIT |
| starlette | 1.10.0 | BSD-3-Clause |
| uvicorn | 0.55.0 | BSD-3-Clause |
| pydantic / pydantic-core / pydantic-settings | 2.14.4 / 2.50.5 / 2.16.3 | MIT |
| SQLAlchemy | 2.1.9 | MIT |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause |
| keyring | 25.7.0 | MIT |
| python-multipart | 0.0.34 | Apache-2.0 |
| opentelemetry-api (tiré par FastAPI, désactivé) | 1.45.2 | Apache-2.0 |
| certifi (dépendance transitive) | 2026.11.20 | MPL-2.0 |

## Démonstration et tests

| Paquet | Licence |
|---|---|
| reportlab | BSD |
| python-docx | MIT |
| openpyxl | MIT |
| pillow | MIT-CMU |
| lxml | BSD-3-Clause |
| pytest, httpx | MIT, BSD-3-Clause |

## Image Docker

`python:3.12-slim` (Debian), `caddy:2.8` (Apache-2.0), `uv` (Apache-2.0 / MIT).

## À évaluer en phase 3

| Paquet | Point d'attention |
|---|---|
| PyMuPDF | AGPL-3.0 ou licence commerciale : exclu par défaut si le produit est redistribué |
| Docling | MIT, mais poids des modèles et dépendances (torch) |
| RapidOCR / Tesseract | Apache-2.0 ; modèles à embarquer pour le hors ligne |
| Presidio | MIT |
| GLiNER (code) | Apache-2.0 ; licence de chaque modèle à vérifier séparément |
| spaCy et modèles | MIT ; licences des modèles à vérifier |
