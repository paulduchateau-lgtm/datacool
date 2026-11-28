#!/usr/bin/env bash
# Installation locale sur macOS (Apple Silicon recommandé).
# Nécessite une connexion Internet pour télécharger Python 3.12 et les dépendances.
# Ensuite, Datacool fonctionne hors ligne.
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
uv sync --frozen --group demo --extra ner

# Modèle de reconnaissance des noms (environ 1,2 Go), téléchargé une fois ici,
# jamais pendant un traitement.
uv run --frozen datacool models download gliner_multi-v2.1

# Interface web : construite une fois, servie ensuite par l'API sur le même port.
if command -v npm >/dev/null 2>&1; then
  (cd ../frontend && npm ci --ignore-scripts && npm run build)
else
  echo "Avertissement : npm absent (brew install node), l'interface web ne sera pas construite." >&2
fi

echo
echo "Installation terminée."
echo "La clé maîtresse sera créée dans le trousseau macOS au premier démarrage"
echo "(service « fr.datacool.app »). Ne la supprimez pas : sans elle, les projets sont illisibles."
echo
echo "Démarrer : scripts/start-mac.sh"
echo "Interface : http://127.0.0.1:8765"
echo "Détection des noms : GLiNER (gliner_multi-v2.1), mesures dans docs/BENCHMARK.md."
