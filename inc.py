#!/usr/bin/env python3
"""Incident desk helper: python3 inc.py show | bd DIM [FROM_HOUR] | pkg NAME [OPTION]  (full output, no truncation)"""
import sys, json
from common import BASE, http, ticket
t = ticket("t_incident"); a = sys.argv[1:]
def api(x, b=None): return http(f"{BASE}/maze/api/lab/incident/{x}", b or {}, bearer=t)
if a[0] == "show":
    d = api("task"); T = d["task"]; json.dump(d, open("task_incident.json", "w"))
    print("LEVEL", d.get("level"), T.get("title"), "| max actions", T.get("max_interventions"), "| checks", d.get("checks"))
    print(T.get("story"))
    for e in T["timeline"]: print("  TL", e["time"], e["event"])
    keys = [k for k in T["dashboard"][0] if k != "hour"]; print("  hour  " + " ".join(f"{k[:10]:>10}" for k in keys))
    for r in T["dashboard"][-10:]: print("  " + r["hour"][:5] + " " + " ".join(f"{str(r[k]):>10}" for k in keys))
    print("CAUSES", [c["id"] for c in T["causes"]])
    print("ACTIONS", [(i["id"], i["cost"]) for i in T["interventions"]])
    print("PACKAGES", [(p["id"], p.get("options")) for p in T["packages"]])
elif a[0] == "bd":
    d = api("investigate", {"package": "breakdown", "option": a[1]}); print("cost", d.get("cost"), d.get("message") or "")
    rows = d.get("result", {}).get("rows", []); fr = a[2] if len(a) > 2 else "10:00"
    for r in rows:
        if r["hour"] >= fr: print(" ".join(f"{k}={v}" for k, v in r.items()))
elif a[0] == "pkg":
    d = api("investigate", {"package": a[1], **({"option": a[2]} if len(a) > 2 else {})}); print(json.dumps(d, indent=1)[:12000])
