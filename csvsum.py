#!/usr/bin/env python3
"""Quick facts from a sales-style CSV (Deployment desk 'Publish data', Sales ledger, service desk tests).
  python3 csvsum.py site/sales.csv                  -> orders, revenue (qty x price), top item/region by revenue, per-group totals
  python3 csvsum.py site/sales.csv --json CODE OUT  -> writes {"code","orders","revenue","top_item"} to OUT (e.g. site/maze/data.json)
Check the ask's exact keys/definitions before publishing: edit the JSON if the ask differs (e.g. top_region, units)."""
import csv, sys, json, os
from collections import defaultdict
f = sys.argv[1]; rows = list(csv.DictReader(open(f)))
num = lambda v: float(v) if "." in str(v) else int(v)
def rev(r): return num(r.get("qty", 1)) * num(r.get("price", 0))
total = sum(rev(r) for r in rows)
orders = len({r.get("order") for r in rows}) if "order" in rows[0] else len(rows)
print(f"rows {len(rows)} | orders {orders} | revenue {total} | units {sum(num(r.get('qty', 0)) for r in rows)}")
tops = {}
for col in [c for c in rows[0] if c not in ("order", "qty", "price")]:
    g = defaultdict(float)
    for r in rows: g[r[col]] += rev(r)
    srt = sorted(g.items(), key=lambda kv: -kv[1]); tops[col] = srt[0][0]
    print(f"by {col}: " + ", ".join(f"{k}={v:g}" for k, v in srt) + (f"   (TIE at top!)" if len(srt) > 1 and srt[0][1] == srt[1][1] else ""))
if "--json" in sys.argv:
    i = sys.argv.index("--json"); code, out = sys.argv[i + 1], sys.argv[i + 2]
    total = int(total) if total == int(total) else round(total, 2)
    d = {"code": code, "orders": orders, "revenue": total, "top_item": tops.get("item")}
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True); json.dump(d, open(out, "w")); print("wrote", out, d)
