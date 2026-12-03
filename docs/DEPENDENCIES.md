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
| pypdf | 7.2.0 | BSD-3-Clause |
| pypdfium2 (inclut PDFium) | 5.15.2 | Apache-2.0 ou BSD-3-Clause |
| python-docx (et lxml) | 1.2.0 | MIT (lxml : BSD-3-Clause) |
| pillow | 13.0.0 | MIT-CMU |
| alembic (et mako) | 1.20.1 (1.4.3) | MIT |
| faker | 40.63.0 | MIT |
| defusedxml (phase 5 : XML des fichiers Office, lu par openpyxl) | 0.7.1 | PSF |
| openpyxl (exécution depuis la phase 4) | 3.1.5 | MIT |
| reportlab (exécution depuis le 2 déc. 2026 : PDF redessinés, ADR 0026) | 4.x | BSD |
| pyobjc-framework-Vision (macOS uniquement) | 13.1 | MIT |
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

## Application Mac (groupe `desktop`, construction seulement, ADR 0023)

PyInstaller 6.22.3 (GPL-2.0 avec exception : les applications construites peuvent être distribuées sous leur propre licence) et pyinstaller-hooks-contrib (Apache-2.0 / GPL-2.0). L'icône de la barre des menus utilise AppKit par pyobjc-framework-Cocoa (MIT), déjà installé avec Vision.

## Extra `onnx` (phase 5, facultatif)

Export et exécution de GLiNER au format ONNX : onnx 1.23.2 (Apache-2.0), onnxruntime 1.32.0 (MIT). Non installés par défaut.

## Image Docker

`python:3.12-slim` (Debian), `caddy:2.8` (Apache-2.0), `uv` (Apache-2.0 / MIT).

## Interface

React 19.3 (MIT), Vite 8.4 (MIT), Tailwind CSS 4.3 (MIT), polices Inter, Inconsolata et Source Serif 4 (OFL, embarquées via @fontsource). Questa n'est pas distribuée : utilisée seulement si elle est installée sur le poste.

## Image Docker (ajouts phase 3)

`tesseract-ocr`, `tesseract-ocr-fra`, `tesseract-ocr-eng` (Apache-2.0), `node:24-slim` pour la construction de l'interface uniquement.

## Écartés

| Paquet | Raison |
|---|---|
| rapidocr-onnxruntime | Essayé : espaces perdus dans le texte latin, 160 Mo de dépendances (ADR 0006) |
| PyMuPDF | AGPL-3.0 |
| Docling | torch et modèles lourds pour un gain non nécessaire au MVP |

## Moteur NER (extra `ner`)

| Élément | Version | Licence |
|---|---|---|
| gliner | 0.2.30 | Apache-2.0 |
| torch (CPU sur Linux, index pytorch.org/whl/cpu) | 2.15.0 | BSD-3-Clause |
| transformers | 5.22.2 | Apache-2.0 |
| sentencepiece, protobuf | 0.2.3, 7.36.2 | Apache-2.0, BSD-3-Clause |
| Modèle `urchade/gliner_multi-v2.1` (révision 443d26d6) | — | Apache-2.0 |
| Encodeur `microsoft/mdeberta-v3-base` (configuration et tokenizer, révision a0484667) | — | MIT |
| Modèle `urchade/gliner_multi_pii-v1` (benchmark seulement, révision 1fcf13e8) | — | Apache-2.0 |

Les modèles GLiNER v0 et v1 (CC-BY-NC-4.0) sont exclus : usage commercial interdit.

## Écartés (moteur NER)

| Paquet | Point d'attention |
|---|---|
| Presidio | MIT |
| GLiNER (code) | Apache-2.0 ; licence de chaque modèle à vérifier séparément |
| spaCy et modèles | MIT ; licences des modèles à vérifier |
