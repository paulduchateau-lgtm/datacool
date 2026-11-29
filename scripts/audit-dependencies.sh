#!/usr/bin/env bash
# Vulnérabilités connues des dépendances (Python et interface). Demande Internet :
# seuls les noms et versions des paquets sont envoyés aux bases de vulnérabilités.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
(cd backend && uv export --frozen --all-groups --extra ner --no-hashes --no-emit-project > "$tmp")
uvx pip-audit -r "$tmp" --no-deps --disable-pip --progress-spinner off
(cd frontend && npm audit)
