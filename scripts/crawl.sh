#!/bin/sh
# Crawl the FOCUSED window's scrollback: OCR current view -> scroll up -> repeat.
# Frames land as <out-dir>/f_00.json .. and stitch.py reassembles them.
# Focus the target app yourself (focus.sh) BEFORE calling this.
# Usage: crawl.sh <out-dir> [frames=8] [scroll-steps=280]
N="${NERU:-$HOME/go/bin/neru}"
OUT="$1"; FRAMES="${2:-8}"; STEP="${3:-280}"
[ -n "$OUT" ] || { echo "usage: crawl.sh <out-dir> [frames] [steps]"; exit 2; }
# only ever clear a folder that holds nothing but old frames
[ -d "$OUT" ] && [ -n "$(ls -A "$OUT" | grep -v '^f_[0-9]*\.json$')" ] && { echo "ABORT: $OUT holds other files"; exit 2; }
mkdir -p "$OUT"; rm -f "$OUT"/f_*.json

# park the cursor over the content pane (65% width, mid height of the focused window)
WIN="$("$N" query window 2>&1)"
PX=$(printf '%s\n' "$WIN" | awk -F'[ ,]+' '/Position/{print $2}')
PY=$(printf '%s\n' "$WIN" | awk -F'[ ,]+' '/Position/{print $3}')
SW=$(printf '%s\n' "$WIN" | awk -F'[ x]+' '/Size/{print $2}')
SH=$(printf '%s\n' "$WIN" | awk -F'[ x]+' '/Size/{print $3}')
[ -n "$SW" ] && "$N" action move_mouse --x $(( PX + SW * 65 / 100 )) --y $(( PY + SH / 2 )) >/dev/null 2>&1

APP0="$("$N" query app 2>&1 | head -1)"
i=0
while [ "$i" -lt "$FRAMES" ]; do
  [ "$("$N" query app 2>&1 | head -1)" = "$APP0" ] || { echo "ABORT: focus left $APP0 at frame $i"; exit 3; }
  n=$(printf '%02d' "$i")
  "$N" query hints --strategy vision --json > "$OUT/f_$n.json" 2>&1
  if [ "$i" -gt 0 ] && cmp -s "$OUT/f_$n.json" "$OUT/f_$(printf '%02d' $(( i - 1 ))).json"; then
    echo "frame repeated at $n — scroll no-op (cursor off-window?) or end of content; stopping"
    break
  fi
  "$N" action scroll_up --steps "$STEP" >/dev/null 2>&1
  sleep 0.8
  i=$(( i + 1 ))
done
echo "crawled $(ls "$OUT" | wc -l | tr -d ' ') frame(s) -> $OUT"
