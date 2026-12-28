#!/bin/sh
# Open a URL in the user's logged-in Safari (new tab) and confirm Safari is frontmost.
# Feeds no keys and leaves the clipboard alone. Usage: safari.sh "https://example.com"
N="${NERU:-$HOME/go/bin/neru}"
URL="$1"
case "$URL" in
  http://*|https://*) ;;
  *) echo "usage: safari.sh <http(s) url>"; exit 2 ;;
esac

open -a Safari "$URL" || { echo "ABORT: could not open Safari"; exit 3; }
sleep 3
APP="$("$N" query app 2>&1 | head -1)"
case "$APP" in
  *Safari*) ;;
  *) echo "ABORT: Safari not frontmost ($APP)"; exit 3 ;;
esac
echo "url: $("$N" query hints --json 2>&1 | jq -r '.hints[]|select(.role=="ax:AXTextField")|.value//.title' | head -1)"
