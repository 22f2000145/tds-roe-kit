#!/usr/bin/env python3
"""Deployment desk (lab `deploy`, GitHub Pages) and API service desk (lab `service`, your live web service).
Both: task -> level, code, asks, files; verify {url} -> checks, gained, next level. Checks are FREE, one per 10 s.
!! The URL is LOCKED after level 1: use ONE site / ONE service base URL for the whole exam.
  python3 desk.py deploy  t_deploy  task              -> prints asks (+ saves given files into site/ for Pages)
  python3 desk.py deploy  t_deploy  verify URL        -> one check (waits if <10 s since the last one)
  python3 desk.py deploy  t_deploy  watch  URL [N]    -> check every 12 s up to N times (default 10) until a level passes
  python3 desk.py service t_service task | verify URL | watch URL [N]
Deploy loop:  task -> edit site/ files -> bash pages.sh push -> desk.py deploy t_deploy watch URL
Service loop: task -> edit service.py (hot reload) -> desk.py service t_service watch "$(cat tunnel_url.txt)"
"""
import sys, os, json, time, re
from common import BASE, http, ticket, KIT

if len(sys.argv) < 4: sys.exit(__doc__)
lab, tk, action = sys.argv[1], ticket(sys.argv[2]), sys.argv[3]; rest = sys.argv[4:]
STAMP = os.path.join(KIT, f".last_verify_{lab}")


def api(a, body=None): return http(f"{BASE}/maze/api/lab/{lab}/{a}", body or {}, bearer=tk, timeout=60)


def show_task(t):
    json.dump(t, open(os.path.join(KIT, f"task_{lab}.json"), "w"), indent=1)
    if "http_error" in t or "net_error" in t: print(t); return
    task = t.get("task") or {}
    print(f"LEVEL {t.get('level')}{' of ' + str(t.get('levels')) if t.get('levels') else ''}: {task.get('title')}   done={t.get('done')}")
    print("code:", task.get("code"), "| key:", task.get("key"), "| locked url:", t.get("site") or t.get("base"))
    for i, a in enumerate(task.get("asks") or [], 1): print(f"  {i}. {a}")
    files = task.get("files") or {}
    if files and lab == "deploy":
        d = os.path.join(KIT, "site"); os.makedirs(d, exist_ok=True)
        for n, v in files.items():
            p = os.path.join(d, n); os.makedirs(os.path.dirname(p), exist_ok=True)
            if os.path.exists(p) and open(p).read() != v: p += ".given"          # never overwrite your own edits
            open(p, "w").write(v); print("  file ->", os.path.relpath(p, KIT))
    elif files:
        for n, v in files.items(): print(f"--- {n}\n{v[:1500]}")
    # auto-apply the common Pages ask: a <meta ...> tag in <head> of index.html
    if lab == "deploy":
        idx = os.path.join(KIT, "site", "index.html")
        for a in task.get("asks") or []:
            for tag in re.findall(r"<meta [^>]+>", a):
                if os.path.exists(idx) and tag not in open(idx).read():
                    h = open(idx).read(); h = re.sub(r'<meta name="tds-maze"[^>]*>\n?', "", h)
                    open(idx, "w").write(h.replace("</head>", tag + "\n</head>", 1)); print("  added to site/index.html:", tag)
    if t.get("best"): print("best:", t["best"])
    if t.get("last"): print("last:", json.dumps(t["last"])[:800])
    if t.get("ends_at"): print("lab ends in", round((t["ends_at"] - t.get("now", time.time() * 1000)) / 60000, 1), "min")


def verify(url):
    if os.path.exists(STAMP):
        wait = 10.5 - (time.time() - os.path.getmtime(STAMP))
        if wait > 0: time.sleep(wait)
    open(STAMP, "w").write(url)
    r = api("verify", {"url": url})
    if "http_error" in r or "net_error" in r: print("verify error:", r); return r
    print(f"{time.strftime('%H:%M:%S')} {r.get('message')} | gained={r.get('gained')} ready={r.get('ready')} level={r.get('level')} done={r.get('done')}")
    for c in r.get("checks") or []:
        print(("   ok  " if c.get("ok") else "   BAD ") + f"L{c.get('level')} {c.get('id')}" + ("" if c.get("ok") else f" - {c.get('message')}"))
    if r.get("gained") and r.get("task"): print("\nNEXT LEVEL:"); show_task({**r, "task": r["task"]})
    return r


if action == "task": show_task(api("task"))
elif action == "verify": verify(rest[0])
elif action == "watch":
    url, n = rest[0], int(rest[1]) if len(rest) > 1 else 10
    lvl0 = None
    for i in range(n):
        r = verify(url)
        if r.get("http_error") in (401, 403): break
        if lvl0 is None: lvl0 = r.get("level")
        if r.get("gained") or r.get("done") or (r.get("level") and lvl0 and r.get("level") != lvl0): break
        if r.get("ready") and not r.get("gained"):     # live, but checks fail: waiting won't help
            print("live but checks fail: fix the BAD lines above, push/save, then watch again"); break
        time.sleep(1.5)
else: print(json.dumps(api(action, json.loads(rest[0]) if rest else {}), indent=1)[:6000])
