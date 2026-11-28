#!/usr/bin/env bash
# Démarre Datacool en mode Mac (API et interface) : écoute uniquement sur 127.0.0.1:8765.
set -euo pipefail
cd "$(dirname "$0")/../backend"
export DATACOOL_MODE=mac
export DATACOOL_KEY_SOURCE=keychain
exec uv run --frozen --extra ner datacool serve
