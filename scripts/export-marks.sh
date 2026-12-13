#!/usr/bin/env bash
# Re-export the brand PNGs from their sources. The SVGs are the only source for the
# marks; the share card is typeset from scripts/share-card.html. Never edit a PNG by hand.
#
#   assets/icon-1024.png   GitHub avatar: the 128 canvas at 6x, centred on a #F6F0EA ground
#   assets/icon-256.png    favicon and touch icon on the site, full mark, transparent
#   assets/icon-128.png    32pt and below, the simplified mark (assets/lens-mark-small.svg)
#   assets/share.png       1200x630 share card (GitHub social preview, the site's og:image)
#   site/public/assets/    copies of the mark, icon-256, icon-128, and share.png
#
# Needs rsvg-convert (librsvg), python3, and Google Chrome for the share card
# (set CHROME=/path/to/chrome elsewhere). Run from anywhere:
#   bash scripts/export-marks.sh
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
assets="$here/../assets"
chrome="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"

command -v rsvg-convert >/dev/null || { echo "export-marks: rsvg-convert (librsvg) is required" >&2; exit 1; }
[ -x "$chrome" ] || { echo "export-marks: Chrome not found; set CHROME=/path/to/chrome" >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

rsvg-convert -w 256 -h 256 "$assets/lens-mark.svg" -o "$assets/icon-256.png"
rsvg-convert -w 128 -h 128 "$assets/lens-mark-small.svg" -o "$assets/icon-128.png"

# The avatar carries a ground: on its own the mark's tile would lose its corners to
# GitHub's circular crop. Lift the mark's body into a 1024 canvas at 6x, offset 128.
python3 -I - "$assets/lens-mark.svg" "$tmp/avatar.svg" <<'PY'
import re
import sys

src, out = sys.argv[1], sys.argv[2]
text = open(src, encoding="utf-8").read()
match = re.search(r"<svg\b[^>]*>(.*)</svg>", text, re.S)
if match is None:
    sys.exit(f"export-marks: no <svg> root found in {src}")
open(out, "w", encoding="utf-8").write(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">'
    '<rect width="1024" height="1024" fill="#F6F0EA"/>'
    '<g transform="translate(128 128) scale(6)" fill="none">' + match.group(1).strip() + "</g></svg>\n"
)
PY
rsvg-convert -w 1024 -h 1024 "$tmp/avatar.svg" -o "$assets/icon-1024.png"

# The share card is plain HTML and CSS, so any browser at that viewport gives the same
# picture; this uses headless Google Chrome.
mkdir -p "$tmp/chrome-profile"
"$chrome" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
  --window-size=1200,630 --virtual-time-budget=3000 --user-data-dir="$tmp/chrome-profile" \
  --screenshot="$assets/share.png" "file://$here/share-card.html" >/dev/null 2>&1

# The site serves its own copies of the brand files; refresh them with the exports so the
# two surfaces cannot drift. The band chart on the site is not a brand file.
site_assets="$here/../site/public/assets"
if [ -d "$site_assets" ]; then
  cp "$assets/lens-mark.svg" "$assets/icon-256.png" "$assets/icon-128.png" "$assets/share.png" \
    "$site_assets/"
fi

sips -g pixelWidth -g pixelHeight \
  "$assets/icon-1024.png" "$assets/icon-256.png" "$assets/icon-128.png" "$assets/share.png"
