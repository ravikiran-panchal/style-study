#!/bin/bash
# style-study: update yt-dlp (run this when downloads that used to work start failing).
HERE="$(cd "$(dirname "$0")" && pwd)"
Y="$HERE/tools/bin/yt-dlp"; [ -x "$Y" ] || Y="$(command -v yt-dlp)"
if [ -z "$Y" ]; then echo "yt-dlp not found: double-click 1 - Get and analyse first."; else "$Y" -U || brew upgrade yt-dlp; fi
read -p "Press Enter to close."
