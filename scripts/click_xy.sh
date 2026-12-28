#!/bin/sh
# Coordinate click at screen x,y. The reliable fallback when `snap --text` misses on OCR garble.
# On a 1:1 display a vision hint's .x/.y are these coords directly; if the app window isn't at the
# screen top-left, add the window Position first. On Retina, pass coords already divided by the scale.
# Usage: click_xy.sh <x> <y>
N="${NERU:-$HOME/go/bin/neru}"
[ -n "$2" ] || { echo "usage: click_xy.sh <x> <y>"; exit 2; }
"$N" action move_mouse --x "$1" --y "$2" >/dev/null 2>&1
"$N" action left_click >/dev/null 2>&1
echo "clicked ($1,$2)"
