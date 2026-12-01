#!/usr/bin/env bash
# Datacool.svg → Datacool.icns (icône de l'application et du volume de l'image disque).
# QuickLook rend le SVG (moteur WebKit) sur fond blanc ; le masque du carré arrondi
# rend les coins transparents. Nécessite ImageMagick (brew install imagemagick).
set -euo pipefail
cd "$(dirname "$0")"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
qlmanage -t -s 1024 -o "$TMP" Datacool.svg >/dev/null 2>&1
# Carré de 824 px centré, rayon 22/100 du côté (comme le SVG de la marque).
magick -size 1024x1024 xc:black -fill white -draw "roundrectangle 100,100 923,923 181,181" "$TMP/mask.png"
magick "$TMP/Datacool.svg.png" "$TMP/mask.png" -alpha off -compose CopyOpacity -composite "$TMP/icon-1024.png"
SET="$TMP/Datacool.iconset"
mkdir "$SET"
for size in 16 32 128 256 512; do
  magick "$TMP/icon-1024.png" -resize "${size}x${size}" "$SET/icon_${size}x${size}.png"
  magick "$TMP/icon-1024.png" -resize "$((size * 2))x$((size * 2))" "$SET/icon_${size}x${size}@2x.png"
done
iconutil -c icns "$SET" -o Datacool.icns
cp "$TMP/icon-1024.png" Datacool-1024.png
echo "Datacool.icns"
