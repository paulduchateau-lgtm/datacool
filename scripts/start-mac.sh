#!/usr/bin/env bash
# Démarre Cloak en mode Mac (API et interface) : écoute uniquement sur 127.0.0.1:8765.
set -euo pipefail
cd "$(dirname "$0")/../backend"
export CLOAK_MODE=mac
export CLOAK_KEY_SOURCE=keychain
exec uv run --frozen --extra ner cloak serve
