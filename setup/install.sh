#!/bin/bash
# style-study setup for macOS (used by the Claude plugin, safe to run by hand).
# Copies the kit into ~/style-study (or $STYLESTUDY_HOME) and downloads the tools and speech model there, once.
# Re-running updates the kit's files and keeps the tools, the model and nothing else is touched.
set -euo pipefail
SRC="${1:-$(cd "$(dirname "$0")/.." && pwd)}"
DEST="${STYLESTUDY_HOME:-$HOME/style-study}"
mkdir -p "$DEST"
echo "style-study: installing to $DEST"
rsync -a --delete \
  --exclude ".git/" --exclude "dist/" --exclude "_build/" --exclude "_tests/" \
  --exclude "mac/tools/" --exclude "windows/tools/" --exclude "models/*.bin" --exclude ".last_study" \
  "$SRC/" "$DEST/"
chmod +x "$DEST/mac/"*.command "$DEST/mac/install_tools.sh" 2>/dev/null || true
bash "$DEST/mac/install_tools.sh"
echo "style-study: ready in $DEST"
