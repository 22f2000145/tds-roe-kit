#!/usr/bin/env python3
"""Puzzle table (jigsaw) solver.  python3 maze.py link jigsaw  ->  python3 jigsaw.py  ->  python3 maze.py token jigsaw "$(cat jigsaw_code.txt)"
(stand on the puzzle table for the token step). Needs Pillow + numpy: pip install --user --break-system-packages pillow numpy
- The round's `preview` image is a DECOY line sketch: ignore it.
- Pieces are box x box PNG/WebP with the cell at [margin, margin+cell]; outer borders are flat (flat_borders).
- Slot = row*cols+col, rot = quarter turns. Wrong checks back off 1,2,4..32 s, so we try at most MAX_CHECKS boards.
Worked: level 1 (3x4, no rotation) on the 2nd check. Level 2 (4x4 + rotation) did NOT solve in 12 checks (29 Nov):
every inner side has one tab AND one hole; matching on colours alone is too weak. Give up after MAX_CHECKS: it is 2-3 marks."""
import json, base64, io, time, sys, os
import numpy as np
from PIL import Image
from common import BASE, http, ticket
MAX_CHECKS = int(os.environ.get("JIG_MAX", "4"))
T = ticket("t_jigsaw")
def api(p, body): return http(f"{BASE}/maze/api/jigsaw/{p}", body, bearer=T, timeout=30)
r = api("round", {})
if "pieces" not in r: sys.exit(f"no round: {r}")
R, C, cell, m = r["rows"], r["cols"], r["cell"], r["margin"]
print(f"level {r.get('level')}: {R}x{C}, rotate={r['rotate']}, extra={r.get('extra_pieces')}")
P = [np.asarray(Image.open(io.BytesIO(base64.b64decode(p["src"].split(",", 1)[1]))).convert("RGBA"), float) for p in r["pieces"]]
n = len(P)
def flat(a, s):
    A = a[:, :, 3]; e = slice(m + 10, m + cell - 10)
    out = {"N": A[m-20:m-6, e], "S": A[m+cell+6:m+cell+20, e], "W": A[e, m-20:m-6].T, "E": A[e, m+cell+6:m+cell+20].T}[s]
    inn = {"N": A[m+6:m+20, e], "S": A[m+cell-20:m+cell-6, e], "W": A[e, m+6:m+20].T, "E": A[e, m+cell-20:m+cell-6].T}[s]
    return (out > 128).mean() <= 0.05 and (inn < 128).mean() <= 0.05
def prof(a, s):
    A = a[:, :, 3]; e = slice(m, m + cell)
    if s == "E": return (A[e, m+cell+6:m+cell+20] > 128).any(1), (A[e, m+cell-20:m+cell-6] < 128).any(1)
    if s == "W": return (A[e, m-20:m-6] > 128).any(1), (A[e, m+6:m+20] < 128).any(1)
    if s == "S": return (A[m+cell+6:m+cell+20, e] > 128).any(0), (A[m+cell-20:m+cell-6, e] < 128).any(0)
    return (A[m-20:m-6, e] > 128).any(0), (A[m+6:m+20, e] < 128).any(0)
def cost(a, b, horiz):
    ta, ha = prof(a, "E" if horiz else "S"); tb, hb = prof(b, "W" if horiz else "N")
    shape = float((ta != hb).sum() + (ha != tb).sum())
    x, y = (a[m:m+cell, m+cell-9], b[m:m+cell, m+8]) if horiz else (a[m+cell-9, m:m+cell], b[m+8, m:m+cell])
    w = (x[:, 3] > 250) & (y[:, 3] > 250)
    col = float(((x[w, :3] - y[w, :3]) ** 2).mean()) if w.sum() > 10 else 3000.0
    return shape * 100 + col / 100
ROTS = range(4) if r["rotate"] else [0]
RP = [[np.ascontiguousarray(np.rot90(a, k=-k)) for k in range(4)] for a in P]
FL = [[{s: flat(RP[i][k], s) for s in "NESW"} for k in range(4)] for i in range(n)]
def need(slot): rr, cc = divmod(slot, C); return {"N": rr == 0, "S": rr == R - 1, "W": cc == 0, "E": cc == C - 1}
opts = {s: [(i, k) for i in range(n) for k in ROTS if FL[i][k] == need(s)] for s in range(R * C)}
beam = [(0.0, [])]
for slot in range(R * C):
    rr, cc = divmod(slot, C); nb = []
    for c0, asg in beam:
        used = {i for i, _ in asg}
        for i, k in opts[slot]:
            if i in used: continue
            c = c0
            if cc: j, kj = asg[slot - 1]; c += cost(RP[j][kj], RP[i][k], True)
            if rr: j, kj = asg[slot - C]; c += cost(RP[j][kj], RP[i][k], False)
            nb.append((c, asg + [(i, k)]))
    nb.sort(key=lambda x: x[0]); beam = nb[:3000]
print("best costs", [round(b[0]) for b in beam[:5]])
for c0, asg in beam[:MAX_CHECKS]:
    pl = [{"id": r["pieces"][i]["id"], "slot": s, "rot": k} for s, (i, k) in enumerate(asg)]
    res = api("check", {"round": r["round"], "placements": pl}); print(round(c0), {k: v for k, v in res.items() if k != "code"})
    if res.get("solved"):
        open("jigsaw_code.txt", "w").write(str(res["code"]))
        print('SOLVED -> stand on the table: python3 maze.py token jigsaw "$(cat jigsaw_code.txt)"'); break
    time.sleep((res.get("wait_ms") or res.get("retry_after_ms") or 1000) / 1000 + 0.3)
else:
    print("not solved: skip the Puzzle table (2-3 marks) and move on")
