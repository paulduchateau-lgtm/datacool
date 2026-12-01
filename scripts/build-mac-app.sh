#!/usr/bin/env bash
# Construit Datacool.app et son image disque (ADR 0023), sans signature Developer ID.
# Résultat : packaging/mac/dist/Datacool.app et packaging/mac/dist/Datacool-<version>.dmg
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
[[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]] || { echo "Mac Apple Silicon requis." >&2; exit 1; }

(cd frontend && npm ci --ignore-scripts && npm run build)

cd backend
# Environnement à part : la construction ne touche pas à backend/.venv (développement).
export UV_PROJECT_ENVIRONMENT="$ROOT/packaging/mac/.venv"
uv sync --frozen --group desktop --extra ner --no-group demo --no-group dev
VERSION="$(uv run --no-sync python -c 'import datacool; print(datacool.__version__)')"

OUT="$ROOT/packaging/mac"
rm -rf "$OUT/build" "$OUT/dist"
uv run --no-sync pyinstaller --noconfirm --clean \
  --distpath "$OUT/dist" --workpath "$OUT/build" "$OUT/Datacool.spec"

DMG="$OUT/dist/Datacool-$VERSION.dmg"
STAGE="$OUT/build/dmg"
rm -rf "$STAGE" && mkdir -p "$STAGE"
cp -R "$OUT/dist/Datacool.app" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "Datacool $VERSION" -srcfolder "$STAGE" -fs HFS+ -format ULFO -ov "$DMG" >/dev/null

du -sh "$OUT/dist/Datacool.app" "$DMG"
