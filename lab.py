#!/usr/bin/env python3
"""Generic client for every lab (v2): forecast = Food stall, bugs = Bug bounty, incident = Incident desk,
stream = API desk, and any NEW lab (deployment desk, API service desk, ...): same API shape /maze/api/lab/<LAB>/<action>.
TICKET can be the ticket itself or a file holding it (t_forecast, t_<spot>; `maze.py link SPOT` writes them).
  python3 lab.py LAB TICKET task                 -> saves task_<LAB>.json (+ any files) and prints a summary
  python3 lab.py LAB TICKET probe                -> for an unknown lab: task + every field name + guessed actions
  python3 lab.py LAB TICKET check  FILE          -> forecast: plan.csv ; bugs: tests.json ; other labs: JSON file body
  python3 lab.py LAB TICKET submit FILE          -> FINAL for this level (moves to the next level)
  python3 lab.py incident TICKET investigate PACKAGE [OPTION]
  python3 lab.py incident TICKET submit '{"causes":["id"],"interventions":["id"]}'
  python3 lab.py LAB TICKET ACTION '{json}'      -> any other action with any body (e.g. deploy {"url": ...})
  python3 lab.py LAB TICKET get PATH             -> GET /maze/api/lab/LAB/PATH (for labs that use GET)"""
import sys, json, os, re
from common import BASE, http, ticket, dump

if len(sys.argv) < 4: sys.exit(__doc__)
lab, tk, action = sys.argv[1], ticket(sys.argv[2]), sys.argv[3]; rest = sys.argv[4:]
B = f"{BASE}/maze/api/lab/{lab}/"


def api(a, body=None): return http(B + a, body if body is not None else {}, bearer=tk, timeout=40)


def body_from(arg):
    if os.path.isfile(arg):
        txt = open(arg).read()
        try: return json.loads(txt)
        except Exception: return txt
    try: return json.loads(arg)
    except Exception: return arg


def save_task(t):
    json.dump(t, open(f"task_{lab}.json", "w"), indent=1)
    files = t.get("files") if isinstance(t, dict) else None
    for k, v in (files or {}).items():
        if not isinstance(v, str): continue
        name = k if "." in k else (k.rsplit("_", 1)[0] + "." + k.rsplit("_", 1)[1] if "_" in k else k + ".txt")
        name = re.sub(r"[^\w.-]", "_", name); open(name, "w").write(v); print("saved", name)


def keys(o, pre="", out=None, depth=0):
    out = [] if out is None else out
    if isinstance(o, dict) and depth < 4:
        for k, v in o.items():
            out.append(f"{pre}{k}: {type(v).__name__}{'' if isinstance(v, (dict, list)) else ' = ' + str(v)[:80]}")
            keys(v, pre + "  ", out, depth + 1)
    elif isinstance(o, list) and o and depth < 4:
        out.append(f"{pre}[{len(o)} items], first:"); keys(o[0], pre + "  ", out, depth + 1)
    return out


def mastery_guard():
    """Past mastery a level pays ~10%: refuse to work a capped lab unless --force (the practice report: 20 marks of unpaid Bug bounty work)."""
    if "--force" in sys.argv or not os.environ.get("MAZE_TOKEN"): return
    try:
        import maze
        fam = {"stream": "stream", "forecast": "forecast"}.get(lab, lab)
        got = sum((x.get("marks") or 0) for x in maze.look().get("ledger", []) if maze.family_of(x.get("id")) == fam)
        cap = maze.MASTERY.get(fam)
        if cap and got >= cap - 0.5:
            sys.exit(f"STOP: {lab} is at mastery ({got:.2f}/{cap}). More levels pay ~10%. Switch to a kind under its cap "
                     f"(python3 maze.py kinds). Add --force to do it anyway.")
    except SystemExit: raise
    except Exception: pass


if "--force" in rest: rest.remove("--force")
if action in ("task", "check", "submit"): mastery_guard()
if action == "task":
    t = api("task"); save_task(t); dump({k: v for k, v in t.items() if k != "files"} if isinstance(t, dict) else t)
elif action == "probe":
    t = api("task"); save_task(t)
    print("\n".join(keys(t)[:300]))
    txt = json.dumps(t)
    guess = sorted(set(re.findall(r"/lab/%s/([a-z_]+)" % re.escape(lab), txt)) | {w for w in ("check", "submit", "start", "sync", "finish", "deploy", "verify", "investigate", "status") if f'"{w}' in txt or f" {w}" in txt})
    print("\nactions mentioned in the task:", guess or "none found; try check/submit with a small body")
elif action in ("check", "submit") and lab == "forecast":
    dump(api(action, {"plan": open(rest[0]).read()}), 5000)
elif action in ("check", "submit") and lab == "bugs":
    dump(api(action, {"tests": json.load(open(rest[0]))}), 5000)
elif action == "investigate":
    dump(api("investigate", {"package": rest[0], **({"option": rest[1]} if len(rest) > 1 else {})}))
elif action == "submit" and lab == "incident":
    dump(api("submit", body_from(rest[0])), 5000)
elif action == "get":
    dump(http(B + (rest[0] if rest else ""), bearer=tk))
else:
    b = body_from(rest[0]) if rest else {}
    dump(api(action, b if isinstance(b, dict) else {"data": b}), 6000)
