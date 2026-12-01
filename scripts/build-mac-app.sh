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
RW="$OUT/build/Datacool-rw.dmg"
VOLUME="Datacool $VERSION"
rm -rf "$STAGE" "$RW" && mkdir -p "$STAGE"
cp -R "$OUT/dist/Datacool.app" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
cp "$OUT/icon/Datacool.icns" "$STAGE/.VolumeIcon.icns"
# Image modifiable le temps de marquer l'icône du volume, puis compressée.
hdiutil create -volname "$VOLUME" -srcfolder "$STAGE" -fs HFS+ -format UDRW -ov "$RW" >/dev/null
MOUNT="$(hdiutil attach -readwrite -noverify -noautoopen "$RW" | awk -F '\t' '/\/Volumes\//{print $NF}')"
SetFile -a C "$MOUNT"
rm -rf "$MOUNT/.fseventsd"
hdiutil detach "$MOUNT" -quiet
hdiutil convert "$RW" -format ULFO -ov -o "$DMG" >/dev/null
rm -f "$RW"

du -sh "$OUT/dist/Datacool.app" "$DMG"
