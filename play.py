#!/usr/bin/env python3
"""PLAY LOOP: explore and solve together (fix for practice-v4: 12.5 min of exploring with no marks).
Every step: (1) one-way room guard, (2) solve the nearest worthwhile spot it can, (3) only if nothing is worth
doing within reach, take ONE exploration step toward the biggest unknown area, then look again.
  python3 play.py                 -> run until 1 min left (Ctrl+C to stop; safe to restart any time)
  python3 play.py --minutes 8     -> run for 8 minutes, then hand back
  setsid nohup python3 -u play.py > play.out 2>&1 &     (background; read play.out / board.txt)
What it does by itself:
  server tasks ('s')  : auto-solve with maze.solve(); unknown prompts go to todo.txt for the agent
  labs ('x')          : stand on them once, save the ticket (t_<lab>), and start background workers:
                        forecast -> fc_forever.sh (stops at mastery), stream -> stream_client (after a 100% sandbox test)
                        bugs / incident / deploy / service -> listed in todo.txt for the agent (they need thinking)
  observatory         : obs.py auto (one-way room)
  gifts, dice, team doors, group games, exam-site desks -> listed for the STUDENT in todo.txt
Skips a task family once its marks reach its mastery (the spot tells us mastery and family_marks)."""
import os, sys, json, time, re, subprocess
from common import KIT
import maze
from maze import act, look, solve, answer

DEADLINE = None
if "--minutes" in sys.argv: DEADLINE = time.time() + 60 * float(sys.argv[sys.argv.index("--minutes") + 1])
EXPLORE_EVERY = float(os.environ.get("EXPLORE_EVERY", "40"))   # seconds: forced explore step even when tasks are near
REACH = 70              # max walking distance worth detouring for a task before exploring instead
STATE = os.path.join(KIT, "play_state.json")
st = json.load(open(STATE)) if os.path.exists(STATE) else {}
if st.get("key") != maze.KEY: st = {"key": maze.KEY, "world": maze.WORLD, "done": {}, "linked": {}, "manual": {}, "skip": {}, "student": {}}
def save(): json.dump(st, open(STATE, "w"), indent=1)

STUDENT_TYPES = {"perk", "dice", "donation", "jukebox", "trap", "exit"}
AUTO_LABS = {"forecast", "stream"}
THINK_LABS = {"bugs", "incident", "deploy", "service", "jigsaw"}


def family(sid): return re.sub(r"-\d+$", "", str(sid))
def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def running(pidfile):
    p = os.path.join(KIT, pidfile)
    if not os.path.exists(p): return False
    try: os.kill(int(open(p).read().strip()), 0); return True
    except Exception: return False


def bg(cmd, out):
    subprocess.Popen(f"cd {KIT} && setsid nohup {cmd} > {out} 2>&1 &", shell=True)


def start_workers(lab):
    if lab == "forecast" and not running("fc_forever.pid"):
        log("starting Food stall loop (fc_forever.sh, stops at mastery)"); bg("bash fc_forever.sh", "fc_forever.out")
    if lab == "stream" and not st.get("stream_started"):
        t = subprocess.run(["python3", "stream_client.py", "t_stream", "test"], cwd=KIT, capture_output=True, text=True, timeout=60).stdout
        m = re.search(r"(\d+)/(\d+) sample replies right", t)
        if m and m.group(1) == m.group(2):
            log("API desk sandbox 100% -> starting the ONE live attempt in background (stream.out)")
            bg("python3 -u stream_client.py t_stream start", "stream.out"); st["stream_started"] = time.time(); save()
        else:
            log("API desk sandbox NOT 100%: fix rules.py, then start by hand (see AGENTS.md)"); st["manual"]["stream"] = "sandbox mismatch"; save()


def worth(s, here):
    """Return a priority (lower = better) or None to skip."""
    sid = str(s.get("id")); fam = family(sid); typ = s.get("type")
    if typ == "perk" and not s.get("claimed") and os.environ.get("ROE_TAKE_GIFTS") and dist((s["x"], s["y"]), here) <= 8 \
            and not (sid in st["skip"] and time.time() < st["skip"][sid]):
        return -5                                                          # student allowed gifts: take when close
    if typ in STUDENT_TYPES or s.get("kind") == "coop":
        if typ in ("perk",) and sid not in st["student"]: st["student"][sid] = f"gift at {s.get('x')},{s.get('y')}"
        return None
    if typ == "observe": return -100                                       # one-way room: always first
    if s.get("status") == "solved" and fam not in ("forecast", "bugs", "incident", "stream"): return None
    if sid in st["skip"] and time.time() < st["skip"][sid]: return None
    if fam in st["linked"] and s.get("kind") == "x": return None             # lab already linked (ticket works anywhere)
    if sid in st["manual"]: return None
    d = dist((s["x"], s["y"]), here)
    if d > REACH: return None
    bonus = -15 if s.get("kind") == "x" else 0                               # labs pay most: link them early
    return d + bonus - min(10, float(s.get("marks") or 0))


def handle(s):
    sid = str(s["id"]); fam = family(sid)
    r = maze.go(s["x"], s["y"])
    if r is None: st["skip"][sid] = time.time() + 120; save(); return
    if s.get("type") == "perk":
        r = act({"t": "take", "spot": sid}); log(f"gift {sid}: {r.get('name') or r.get('message')}")
        st["skip"][sid] = time.time() + (300 if r.get("error") else 10 ** 6); save(); return
    if s.get("type") == "observe":
        import obs; obs.auto_flow(); return
    e = act({"t": "examine"}); sp = e.get("spot") or {}
    if not sp: st["skip"][sid] = time.time() + 60; save(); return
    if sp.get("group"):
        st["student"][sid] = f"GROUP GAME at {s['x']},{s['y']} ({sp.get('marks')} marks): join the queue EARLY in the browser"; st["skip"][sid] = time.time() + 10 ** 6; save(); return
    if sp.get("mastery") is not None and float(sp.get("family_marks") or 0) >= float(sp["mastery"]):
        log(f"{sid}: family at mastery ({sp.get('family_marks')}/{sp.get('mastery')}) -> skip"); st["skip"][sid] = time.time() + 10 ** 6; save(); return
    if sp.get("status") != "open" or (sp.get("cooldown_until") or 0) / 1000 > time.time():
        st["skip"][sid] = time.time() + 45; save(); return                  # next level not open yet: come back later
    kind = sp.get("kind_code") or s.get("kind")
    if kind == "x":
        tk = maze.link(sid)
        lab = (re.search(r"/lab/([a-z0-9_-]+)", tk.get("url") or "") or re.search(r"/maze/(ext)/", tk.get("url") or ""))
        lab = lab.group(1) if lab else fam
        st["linked"][fam] = {"lab": lab, "spot": sid, "url": tk.get("url"), "at": time.strftime("%H:%M:%S")}; save()
        log(f"LINKED {sid} -> lab {lab}")
        if lab in AUTO_LABS: start_workers(lab)
        elif lab == "ext":                                                   # small external pages (terminal, jigsaw, ...)
            st["manual"][sid] = f"external task: python3 maze.py ext {sid}"; save()
        elif lab == "jigsaw": st["manual"][sid] = "Puzzle table: python3 jigsaw.py -> stand on it -> python3 maze.py token jigsaw \"$(cat jigsaw_code.txt)\""; save()
        else: st["manual"][sid] = f"lab {lab}: python3 lab.py {lab} t_{lab} task  (see AGENTS.md)"; save()
        return
    if kind == "e":
        st["student"][sid] = f"exam-site desk: python3 maze.py link {sid} -> student opens url, answers, gives code -> maze.py token {sid} CODE"; save(); return
    verbs = sp.get("verbs") or []
    if "begin" in verbs:                                                    # forensics desks: questions need the agent
        act({"t": "begin", "spot": sid}); st["manual"][sid] = "forensics: python3 maze.py ex -> answer from forensics.py / inspect"; save(); return
    if "roll" in verbs and not sp.get("variant"): act({"t": "roll", "spot": sid}); sp = (act({"t": "examine"}).get("spot") or sp)
    p = sp.get("prompt") or ""
    try: a = solve(p)
    except Exception: a = None
    if a is None:
        st["manual"][sid] = p[:300].replace("\n", " "); save(); log(f"{sid}: unknown prompt -> todo.txt"); return
    r = answer(sid, a, sp); msg = str((r or {}).get("message", ""))
    if "Correct" in msg: st["done"][sid] = st["done"].get(sid, 0) + 1
    else: st["skip"][sid] = time.time() + 90; st["manual"][sid] = f"auto answer {a!r} was wrong: {p[:200]}"
    save()


def board():
    lines = ["# TODO for the AGENT (labs/unknown prompts):"] + [f"  {k}: {v}" for k, v in st["manual"].items()]
    lines += ["# For the STUDENT:"] + [f"  {k}: {v}" for k, v in st["student"].items()]
    lines += ["# Linked labs (ticket files t_<lab>):"] + [f"  {k}: {v['lab']} at {v['at']}" for k, v in st["linked"].items()]
    open(os.path.join(KIT, "todo.txt"), "w").write("\n".join(lines) + "\n")


BAD = {}             # unreachable frontier tiles -> time marked. Paths CHANGE, so each one is retried after BAD_TTL seconds
BAD_TTL = 120


def event_targets():
    """ROE 29 Nov: most tasks were NOT on the map at the start. They appeared later as WebSocket map_event
    ("A new Deployment desk has appeared in Open Office G2", at [42,50]). The recorder logs them; head for them."""
    out = []
    try:
        for line in open(os.path.join(KIT, "wslog.jsonl")):
            if "map_event" not in line: continue
            for m in re.finditer(r'map_event\\?"[^}]*?\\?"at\\?":\[(\d+),(\d+)\][^}]*?\\?"kind\\?":\\?"(\w+)|map_event\\?"[^}]*?\\?"kind\\?":\\?"(\w+)\\?"[^}]*?\\?"at\\?":\[(\d+),(\d+)\]', line):
                g = m.groups()
                x, y, kind = (g[0], g[1], g[2]) if g[0] else (g[4], g[5], g[3])
                if kind == "spot": out.append((int(x), int(y)))
    except Exception: pass
    done = set(tuple(v) for v in st.get("event_done", []))
    return [p for p in dict.fromkeys(out) if p not in done]


def explore_step():
    import explore
    t = explore.tiles(); m = explore.me()
    ev = event_targets()
    if ev:                                                                  # a task was announced: walk toward it
        tgt = min(ev, key=lambda p: dist(p, m))
        if dist(tgt, m) <= 2: st.setdefault("event_done", []).append(list(tgt)); save()
        else:
            r = act({"t": "travel", "x": tgt[0], "y": tgt[1]})
            if "arrives_at" in r:
                log(f"-> announced task at {tgt}"); time.sleep(max(0.3, r["arrives_at"] / 1000 - time.time()) + 0.3); return True
            c = [p for p in explore.frontier(t) if p != m and p not in BAD and dist(p, m) <= 25]
            if c:
                best = min(c, key=lambda p: dist(p, tgt) + 2 * dist(p, m))
                ok = explore.step_to(best, BAD); log(f"explore toward announced task {tgt} via {best} {'ok' if ok else 'blocked'}"); return True
    now = time.time()
    for k in [k for k, v in BAD.items() if now - v > BAD_TTL]: BAD.pop(k)
    c = [p for p in explore.frontier(t) if p != m and p not in BAD]
    if not c:
        log("no reachable frontier: wandering to refresh the map (paths may have changed)")
        return explore.wander(BAD)
    def score(p):
        d = dist(p, m); unk = sum((p[0] + dx, p[1] + dy) not in t for dx in range(-4, 5) for dy in range(-4, 5))
        return -unk + 0.5 * abs(d - 24)
    best = min(c, key=score)
    ok = explore.step_to(best, BAD)
    seen = (look().get("you") or {}).get("explored")
    log(f"explore -> {best} {'ok' if ok else 'unreachable/changed (retry in 2 min)'} | explored {seen}")
    return True


if __name__ == "__main__":
    open(os.path.join(KIT, "play.pid"), "w").write(str(os.getpid()))
    log("play loop on", maze.WORLD, "| todo list -> todo.txt")
    while True:
        l = look(); left = (l.get("clock") or {}).get("left_ms")
        if left is not None and left < 60_000: log("under 1 minute left: stopping"); break
        if DEADLINE and time.time() > DEADLINE: log("time slice over"); break
        you = l.get("you") or {}; here = (you.get("x", 0), you.get("y", 0))
        cands = [(worth(s, here), s) for s in l.get("known_spots", [])]
        cands = sorted([c for c in cands if c[0] is not None], key=lambda c: c[0])
        board()
        # SIDE BY SIDE: solving never starves exploring. At least one explore step every EXPLORE_EVERY seconds,
        # even while tasks keep appearing nearby (new kinds are only found by seeing new squares).
        if cands and time.time() - st.get("last_explore", 0) > EXPLORE_EVERY:
            st["last_explore"] = time.time(); save()
            if explore_step(): continue
        if cands:
            s = cands[0][1]; log(f"-> {s['id']} ({s.get('kind', '')}) at {s['x']},{s['y']}  [total {l.get('total')}]")
            try: handle(s)
            except Exception as ex: log("handle error", s.get("id"), ex); st["skip"][str(s["id"])] = time.time() + 120; save()
        else:
            st["last_explore"] = time.time()
            if not explore_step():
                log("nothing reachable right now: clearing unreachable list, trying again (never stop)"); BAD.clear(); time.sleep(3)
    board(); log("final total", look().get("total"))
