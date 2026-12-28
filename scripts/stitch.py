#!/usr/bin/env python3
# Dedup overlapping OCR frames from crawl.sh into one ordered text blob.
# Frames are read oldest-scroll-first (f_NN high -> low) so output reads top (oldest) to bottom (newest).
# Usage: python3 -I stitch.py <dir> [min-x]
#   min-x: drop elements left of this window-relative x (e.g. 300 to cut a left sidebar/list column)
import json, sys, glob, os, re

d = sys.argv[1]
minx = int(sys.argv[2]) if len(sys.argv) > 2 else 0

seen = set()
out = []
for fp in sorted(glob.glob(os.path.join(d, "f_*.json")), reverse=True):
    try:
        j = json.load(open(fp))
    except Exception:
        continue
    hs = [h for h in j.get("hints", []) if h.get("x", 0) >= minx]
    hs.sort(key=lambda h: h.get("y", 0))
    for h in hs:
        t = (h.get("title") or h.get("value") or h.get("description") or "").strip()
        if len(t) <= 1:
            continue
        k = re.sub(r"\s+", " ", t.lower()).strip()
        if k in seen:
            continue
        seen.add(k)
        out.append(t)

print("\n".join(out))
