#!/usr/bin/env bash
# Démarre l'API Cloak en mode Mac : écoute uniquement sur 127.0.0.1.
set -euo pipefail
cd "$(dirname "$0")/../backend"
export CLOAK_MODE=mac
export CLOAK_KEY_SOURCE=keychain
exec uv run --frozen cloak serve
