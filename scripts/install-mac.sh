#!/usr/bin/env bash
# Installation locale sur macOS (Apple Silicon recommandé).
# Nécessite une connexion Internet pour télécharger Python 3.12 et les dépendances.
# Ensuite, Cloak fonctionne hors ligne.
set -euo pipefail

cd "$(dirname "$0")/../backend"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Ce script est prévu pour macOS. Pour un serveur, voir docs/INSTALL_SERVER.md." >&2
  exit 1
fi
[[ "$(uname -m)" == "arm64" ]] || echo "Avertissement : Mac Intel, non testé."

if ! command -v uv >/dev/null 2>&1; then
  echo "uv est requis : https://docs.astral.sh/uv/ (brew install uv)." >&2
  exit 1
fi

uv python install 3.12
uv sync --frozen --group demo

echo
echo "Installation terminée."
echo "La clé maîtresse sera créée dans le trousseau macOS au premier démarrage"
echo "(service « fr.cloak.app »). Ne la supprimez pas : sans elle, les projets sont illisibles."
echo
echo "Démarrer : scripts/start-mac.sh"
echo "Modèles de détection (Presidio, GLiNER) : phase 3, pas encore disponibles."
