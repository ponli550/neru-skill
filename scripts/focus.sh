#!/bin/sh
# Bring a macOS app to the front with `open -a`, then confirm it really is frontmost.
# Feeds no keys, so a failure can never type into the terminal or editor.
# Usage: focus.sh "WhatsApp"   ->  prints the frontmost bundle id; exit 3 if it is not the app
N="${NERU:-$HOME/go/bin/neru}"
APP="${1%.app}"
[ -n "$APP" ] || { echo "usage: focus.sh <AppName>"; exit 2; }
lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

open -a "$APP" || { echo "ABORT: no app named '$APP'"; exit 3; }
# Match on the .app file name: registered names can hide characters (WhatsApp's starts with U+200E).
i=0; HELD=0
while [ "$i" -lt 20 ]; do
  FRONT="$(lsappinfo info -only bundlepath "$(lsappinfo front)" 2>/dev/null | sed -n 's/.*path="\(.*\)\.app".*/\1/p')"
  FRONT="${FRONT##*/}"
  if [ "$(lower "$FRONT")" = "$(lower "$APP")" ]; then
    # neru can lag macOS by a moment, so wait until both name the same app
    ID="$(lsappinfo info -only bundleid "$(lsappinfo front)" 2>/dev/null | sed -n 's/.*bundleID="\([^"]*\)".*/\1/p')"
    SEEN="$("$N" query app 2>&1 | sed -n 's/^bundle_id: //p')"
    if [ -n "$ID" ] && [ "$ID" = "$SEEN" ]; then
      HELD=$((HELD + 1))
      [ "$HELD" -ge 2 ] && { echo "bundle_id: $SEEN"; exit 0; }
    else
      HELD=0
    fi
  fi
  sleep 0.3
  i=$((i + 1))
done
echo "ABORT: '$APP' not frontmost, front is '${FRONT:-unknown}'"
exit 3
