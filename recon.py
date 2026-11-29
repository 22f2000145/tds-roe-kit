#!/usr/bin/env python3
"""Recon of the maze's own front-end code (public, no token). Run at minute 0 of the exam, and whenever something is unclear:
  python3 recon.py           -> spot types/glyphs, lab desks that exist, hidden-data tricks, one-way / warning texts
Saves the code to recon/ so an agent can grep it:  grep -n "observe" recon/maze.js
Why: in practice the Observatory was one-way and its values were hidden in page data. maze.js showed exactly where."""
import os, re, urllib.request
from common import BASE, UA, KIT
D = os.path.join(KIT, "recon"); os.makedirs(D, exist_ok=True)
def get(p):
    try:
        r = urllib.request.urlopen(urllib.request.Request(BASE + p, headers={"User-Agent": UA}), timeout=20)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, ""
    except Exception: return 0, ""
st, js = get("/maze/maze.js"); open(os.path.join(D, "maze.js"), "w").write(js)
print("maze.js", st, len(js), "chars")
g = re.search(r"const GLYPH = \{([^}]*)\}", js); print("\nSPOT TYPES (glyph):", g.group(1) if g else "?")
types = sorted(set(re.findall(r's\.type === "([a-z_-]+)"', js))); print("types handled by the page:", types)
print("\nHIDDEN-DATA tricks in the page (things not shown on screen):")
for pat in (r"console\.(?:info|log|warn)\([^)]{0,120}\)", r"createComment\([^)]{0,120}\)", r"hidden[^>]{0,80}>", r"dataset\.\w+ = [^;]{0,80}", r"fetch\(`[^`]{0,120}`"):
    for m in sorted(set(re.findall(pat, js))): print("  ", m[:160])
print("\nWARNINGS / one-way / irreversible texts:")
for m in sorted(set(re.findall(r'[^"`]{0,80}(?:cannot go back|one-way|closed behind|only once|cannot undo|locks|irreversible|no way back)[^"`]{0,80}', js, re.I))): print("  ", m.strip()[:200])
print("\nLAB DESKS (lab pages that exist):")
names = sorted(set(re.findall(r"/maze/lab/([a-z0-9_-]+)(?:\.html)?", js)) | {"forecast", "stream", "bugs", "incident", "deploy", "service", "jigsaw", "ops", "data", "ml", "llm", "sql", "scrape", "viz"})
for n in names:
    c, html = get(f"/maze/lab/{n}.html")
    if c and c < 400 and html:
        open(os.path.join(D, f"lab_{n}.html"), "w").write(html)
        t = re.search(r'title: "([^"]+)"', html); print(f"   {n:10} {t.group(1) if t else ''}")
