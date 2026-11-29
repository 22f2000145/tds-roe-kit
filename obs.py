#!/usr/bin/env python3
"""Observatory auto-solver. The Observatory is a ONE-WAY room: its door locks once you leave it, so capture first.
How the page hides the values (read from maze.js observeView/startObserve, 29 Nov):
  console spot (type "observe", glyph ◉) fields, each base64(JSON) -> decode = JSON.parse(utf8(atob(b))):
    stream -> list of readings shown one per second   => obs-peak     = max(readings)
    display (plain text on screen)                    => obs-pressure = the hPa number
    trace  -> printed with console.info("[observatory]", ...) => obs-calib = that number
    skin   -> hidden attribute/element/HTML comment   => obs-crew     = that text
    header -> page fetches GET /maze/api/w/<world>/console => obs-trace = a value in a RESPONSE HEADER
Usage:
  python3 obs.py capture     -> walk onto the console (if seen), read + decode everything, save obs_answers.json
  python3 obs.py answer      -> walk to every obs-* debrief desk you can see and answer it from obs_answers.json
  python3 obs.py auto        -> capture, then leave into the debrief room and answer (what explore.py calls)
  python3 obs.py show        -> print the saved answers
Each debrief desk has 2 tries: if the first answer is wrong the script tries the next candidate, then stops."""
import sys, os, re, json, base64, time
from common import BASE, KIT, http, UA, dump
import maze

ANS = os.path.join(KIT, "obs_answers.json")


def decode(b):
    if b is None: return None
    if not isinstance(b, str): return b
    try: return json.loads(base64.b64decode(b + "=" * (-len(b) % 4)).decode("utf-8"))
    except Exception:
        try: return base64.b64decode(b + "=" * (-len(b) % 4)).decode("utf-8", "replace")
        except Exception: return b


def nums(x):
    return [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", json.dumps(x) if not isinstance(x, str) else x)]


def fmt(v):
    v = float(v); return str(int(v)) if v == int(v) else str(v)


def console_spot():
    l = maze.look()
    for s in l.get("known_spots", []):
        if s.get("type") == "observe" or "console" in str(s.get("label", "")).lower() and "obs" in str(s.get("id", "")):
            return s, l
    return None, l


def capture():
    s, l = console_spot()
    if not s: print("no Observatory console seen yet (look for ◉ / type observe)"); return None
    you = l.get("you") or {}
    if (you.get("x"), you.get("y")) != (s["x"], s["y"]):
        print("walking onto the console", s["id"], (s["x"], s["y"]))
        os.environ["ROE_NO_OBS_GUARD"] = "1"; maze.go(s["x"], s["y"]); os.environ.pop("ROE_NO_OBS_GUARD", None)
    e = maze.act({"t": "examine"}); sp = e.get("spot") or (maze.look().get("here") or {})
    if sp.get("type") != "observe": print("not on the console? examine gave:", json.dumps(e)[:400]); return None
    json.dump(sp, open(os.path.join(KIT, "obs_raw.json"), "w"), indent=1)
    out = {"world": maze.WORLD, "key": maze.KEY, "spot": sp.get("id"), "raw_keys": list(sp)}
    xs = decode(sp.get("stream"))
    if isinstance(xs, dict): xs = xs.get("readings") or xs.get("values") or list(xs.values())
    if xs is not None:
        vals = nums(xs); out["readings"] = vals; out["peak"] = [fmt(max(vals))] if vals else []
    disp = sp.get("display") or ""
    out["display"] = disp
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*hPa", disp) or re.search(r"(-?\d+(?:\.\d+)?)", disp)
    out["pressure"] = [fmt(m.group(1))] if m else []
    calib = decode(sp.get("trace")); out["calib_raw"] = calib
    cn = nums(calib) if calib is not None else []
    out["calib"] = [fmt(cn[0])] + ([str(calib)] if not isinstance(calib, (int, float)) else []) if cn else ([str(calib)] if calib is not None else [])
    crew = decode(sp.get("skin")); out["crew_raw"] = crew
    out["crew"] = [str(crew).strip()] if crew is not None else []
    if isinstance(crew, str):
        m2 = re.findall(r"[A-Za-z]+-\d+|[A-Z0-9]{4,}", crew)
        out["crew"] += [x for x in m2 if x != crew.strip()]
    # the trace header: fetch exactly what the page fetches and keep every non-standard header
    hdrs = {}
    try:
        import urllib.request
        req = urllib.request.Request(f"{BASE}/maze/api/w/{maze.WORLD}/console", headers={"User-Agent": UA, "Authorization": "Bearer " + maze.TOK})
        try: r = urllib.request.urlopen(req, timeout=20); hdrs = dict(r.headers); body = r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as he: hdrs = dict(he.headers); body = (he.read() or b"").decode("utf-8", "replace")
    except Exception as ex: body = f"fetch failed: {ex}"
    std = {"date", "content-type", "content-length", "connection", "server", "cf-ray", "alt-svc", "vary", "nel", "report-to",
           "access-control-allow-origin", "access-control-allow-headers", "access-control-allow-methods", "cache-control",
           "content-encoding", "transfer-encoding", "access-control-expose-headers", "cf-cache-status", "strict-transport-security"}
    extra = {k: v for k, v in hdrs.items() if k.lower() not in std}
    out["console_headers"] = extra; out["console_body"] = body[:2000]
    pref = sorted(extra.items(), key=lambda kv: (0 if "trace" in kv[0].lower() else 1 if kv[0].lower().startswith("x-") else 2))
    out["trace"] = [v for _, v in pref]
    json.dump(out, open(ANS, "w"), indent=1)
    show(out); return out


def show(out=None):
    out = out or json.load(open(ANS))
    print("OBSERVATORY ANSWERS (saved to obs_answers.json):")
    for k in ("peak", "pressure", "calib", "crew", "trace"): print(f"  obs-{k:9} -> {out.get(k)}")
    print("  display:", out.get("display")); print("  console headers:", out.get("console_headers"))


KEYMAP = {"obs-peak": "peak", "obs-pressure": "pressure", "obs-calib": "calib", "obs-crew": "crew", "obs-trace": "trace"}


def family(sid):
    for k in KEYMAP:
        if sid == k or sid.startswith(k + "-"): return KEYMAP[k]
    return None


def answer():
    if not os.path.exists(ANS): print("no obs_answers.json: run capture while inside the Observatory"); return
    out = json.load(open(ANS)); l = maze.look()
    if out.get("key", maze.KEY) != maze.KEY: print("obs_answers.json is from another world/account: run capture again inside the Observatory"); return
    desks = [s for s in l.get("known_spots", []) if family(str(s.get("id"))) and s.get("status") != "solved"]
    if not desks: print("no unsolved obs-* desks visible: explore the Debrief room next to the Observatory"); return
    for d in desks:
        key = family(d["id"]); cands = [c for c in out.get(key, []) if str(c).strip()]
        if not cands: print("no value for", d["id"], "- check obs_raw.json by hand"); continue
        maze.go(d["x"], d["y"])
        for c in cands[:2]:                       # 2 tries per desk
            r = maze.act({"t": "answer", "spot": d["id"], "answer": str(c)})
            msg = r.get("message") or r; print(d["id"], repr(c), "->", msg)
            if "Correct" in str(msg) or r.get("ok") or r.get("correct"): break


def auto_flow():
    out = capture()
    if not out:
        print("console not reachable yet: walk onto ◉ and run  python3 obs.py auto"); return False
    print("\ncaptured. Walking out to the debrief desks...")
    os.environ["ROE_NO_OBS_GUARD"] = "1"
    for _ in range(3):
        if any(family(str(s.get("id"))) for s in maze.look().get("known_spots", [])): break
        import explore; explore.sweep(2)
    answer(); return True


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "auto"
    if c == "capture": capture()
    elif c == "answer": answer()
    elif c == "show": show()
    elif c == "auto": auto_flow()
