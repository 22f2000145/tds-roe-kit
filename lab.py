#!/usr/bin/env python3
"""Generic client for the big labs (forecast = Food stall, bugs = Bug bounty, incident = Incident desk, stream = API desk).
Get TICKET with:  python3 maze.py raw '{"t":"link","spot":"<spot id>"}'   (stand at the spot first)
  python3 lab.py LAB TICKET task                 -> saves task_<lab>.json (+ CSV files for forecast) and prints a summary
  python3 lab.py LAB TICKET check  FILE          -> forecast: FILE=plan.csv ; bugs: FILE=tests.json
  python3 lab.py LAB TICKET submit FILE          -> FINAL for this level (moves to the next level)
  python3 lab.py incident TICKET investigate PACKAGE [OPTION]
  python3 lab.py incident TICKET submit '{"causes":["id"],"interventions":["id"]}'"""
import sys, json, urllib.request
B = "https://tds-network-games.sanand.workers.dev/maze/api/lab/"
lab, tk, action = sys.argv[1:4]; rest = sys.argv[4:]
def api(a, body=None):
    r = urllib.request.Request(B + f"{lab}/{a}", data=json.dumps(body or {}).encode(), headers={
        "User-Agent": "Mozilla/5.0 solver", "Content-Type": "application/json", "Authorization": "Bearer " + tk})
    try: return json.loads(urllib.request.urlopen(r, timeout=30).read())
    except urllib.error.HTTPError as e: return {"http_error": e.code, "body": e.read().decode()[:2000]}
if action == "task":
    t = api("task"); json.dump(t, open(f"task_{lab}.json", "w"), indent=1)
    for k, v in (t.get("files") or {}).items():           # forecast: history_csv, upcoming_csv, items_csv, starter_plan_csv, starter_py
        name = k.rsplit("_", 1)[0] + "." + k.rsplit("_", 1)[1]; open(name, "w").write(v); print("saved", name)
    print(json.dumps({k: t[k] for k in t if k not in ("files",)}, indent=1)[:6000])
elif action in ("check", "submit") and lab == "forecast":
    print(json.dumps(api(action, {"plan": open(rest[0]).read()}), indent=1)[:5000])
elif action in ("check", "submit") and lab == "bugs":
    print(json.dumps(api(action, {"tests": json.load(open(rest[0]))}), indent=1)[:5000])
elif action == "investigate":
    print(json.dumps(api("investigate", {"package": rest[0], **({"option": rest[1]} if len(rest) > 1 else {})}), indent=1)[:6000])
elif action == "submit" and lab == "incident":
    print(json.dumps(api("submit", json.loads(rest[0])), indent=1)[:5000])
else:
    print(json.dumps(api(action, json.loads(rest[0]) if rest else {}), indent=1)[:5000])
