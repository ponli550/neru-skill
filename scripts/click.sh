#!/bin/sh
# Click an on-screen element by its OCR text (vision). Handles coordinate spaces internally.
# Usage: click.sh "Submit"        (substring match against OCR'd labels)
#        click.sh "Submit" axtree (use the accessibility tree instead of OCR)
N="${NERU:-$HOME/go/bin/neru}"
TXT="$1"; STRAT="${2:-vision}"
[ -n "$TXT" ] || { echo "usage: click.sh <text> [axtree|vision]"; exit 2; }
"$N" action snap --strategy "$STRAT" --text "$TXT" >/dev/null 2>&1 || { echo "snap failed: '$TXT'"; exit 1; }
"$N" action left_click >/dev/null 2>&1
echo "clicked: $TXT"
