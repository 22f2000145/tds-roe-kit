#!/usr/bin/env python3
"""Explore the map (v2). Remembers every tile seen in map_cache.json, so it gets smarter as you play.
  python3 explore.py X Y        -> walk toward (X,Y) through the seen frontier and stop next to it
  python3 explore.py sweep [N]  -> visit the N (default 6) nearest unexplored edges to discover new spots
  python3 explore.py room NAME  -> walk into a room by name (needs regions_full.json from wslog.mjs)
Map: # wall, . floor, + door, L locked (needs key), C co-op door (needs another student), ? task, * solved, $ gift."""
import sys, json, time, os
from maze import act, go, look, MAPF, WORLD, KEY
from common import KIT

BLOCK = set("#LC !")         # not walkable for us (L needs a key, C needs a partner, ! is a trap)
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def tiles():
    look()                                                  # refresh cache
    c = json.load(open(MAPF)).get(KEY, {}) if os.path.exists(MAPF) else {}
    return {tuple(map(int, k.split(","))): v for k, v in c.items()}


def frontier(t):
    return [p for p, ch in t.items() if ch not in BLOCK and any((p[0] + dx, p[1] + dy) not in t for dx, dy in N4)]


def me():
    y = look().get("you") or {}; return (y.get("x"), y.get("y"))


def forget(p, radius=0):
    """Paths can change (doors close, walls move): drop cached tiles around p so they are re-seen, not trusted."""
    try:
        c = json.load(open(MAPF)); cw = c.get(KEY, {})
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1): cw.pop(f"{p[0] + dx},{p[1] + dy}", None)
        json.dump(c, open(MAPF + ".tmp", "w")); os.replace(MAPF + ".tmp", MAPF)
    except Exception: pass


def _bad_add(bad, p):
    if isinstance(bad, dict): bad[p] = time.time()
    else: bad.add(p)


def step_to(p, bad):
    """Travel toward p. On no_route / blocked / no progress: mark p bad AND forget the stale tiles around it (re-explored later)."""
    start = me()
    r = act({"t": "travel", "x": p[0], "y": p[1]})
    if "arrives_at" not in r:
        _bad_add(bad, p)
        if any(w in json.dumps(r).lower() for w in ("no_route", "unexplored", "blocked", "wall")): forget(p, 1)
        return False
    t0 = time.time()
    while time.time() - t0 < 60:
        time.sleep(0.9)
        l = look(); you = l.get("you") or {}
        if not you.get("moving"): break
        if _obs_pending(l):                       # passing through the Observatory: stop right here
            act({"t": "travel", "x": you.get("x"), "y": you.get("y")}); time.sleep(0.5); break
    if me() == start: _bad_add(bad, p); forget(p, 1); return False      # did not move: path changed under us
    return True


def wander(bad=None):
    """No frontier left (or all unreachable): walk to a far known floor tile. Moving refreshes the map around us, which
    reveals changed paths/new doors. Never just stop."""
    import random
    t = tiles(); m = me(); bad = bad if bad is not None else set()
    c = [p for p, ch in t.items() if ch in ".+?*$" and p not in bad and abs(p[0] - m[0]) + abs(p[1] - m[1]) > 15]
    if not c: return False
    return step_to(random.choice(sorted(c, key=lambda p: -(abs(p[0] - m[0]) + abs(p[1] - m[1])))[:20]), bad)


def _obs_pending(l):
    if os.environ.get("ROE_NO_OBS_GUARD"): return False
    ans = os.path.join(KIT, "obs_answers.json")
    if os.path.exists(ans) and json.load(open(ans)).get("key") == KEY: return False
    return any(s.get("type") == "observe" for s in l.get("known_spots", [])) or (l.get("region") or {}).get("type") == "observatory"


def one_way_guard():
    """Observatory = one-way room. The moment its console is visible, capture it BEFORE anything else moves us out."""
    if os.environ.get("ROE_NO_OBS_GUARD"): return False
    if _obs_pending(look()):
        print("\n!!! OBSERVATORY FOUND (one-way room): capturing the console now (obs.py auto) !!!")
        import obs
        obs.auto_flow()
        return True
    return False


def explore_to(gx, gy, maxhops=40):
    import maze as _m
    old, _m._explore_fallback = _m._explore_fallback, False      # go() inside must not call back into explore_to
    try: return _explore_to(gx, gy, maxhops)
    finally: _m._explore_fallback = old


def _explore_to(gx, gy, maxhops=40):
    bad = set(); before = {s.get("id") for s in look().get("known_spots", [])}
    for _ in range(maxhops):
        if one_way_guard(): break
        m = me(); t = tiles()
        if abs(m[0] - gx) + abs(m[1] - gy) <= 1: break
        if (gx, gy) in t and t[(gx, gy)] not in BLOCK and (gx, gy) not in bad:
            if go(gx, gy): break
            bad.add((gx, gy)); forget((gx, gy), 1)          # cached path is stale (map changed): re-see it
        c = [p for p in frontier(t) if p not in bad and p != m] or [p for p, ch in t.items() if ch not in BLOCK and p not in bad and p != m]
        if not c:
            print("no frontier left: wandering to refresh the map"); bad.clear() if isinstance(bad, set) else None
            if not wander(): break
            continue
        best = min(c, key=lambda p: abs(p[0] - gx) + abs(p[1] - gy) + 0.3 * (abs(p[0] - m[0]) + abs(p[1] - m[1])))
        step_to(best, bad)
    report(before)


def sweep(n=6):
    bad = set(); before = {s.get("id") for s in look().get("known_spots", [])}
    for _ in range(n):
        if one_way_guard(): break
        m = me(); c = [p for p in frontier(tiles()) if p not in bad and p != m]
        if not c:
            print("no reachable frontier: wandering to refresh the map (paths may have changed)")
            if not wander(bad): print("nothing left to try"); break
            continue
        t = tiles()
        def score(p):                    # prefer edges facing lots of unknown space, 6-25 steps away
            d = abs(p[0] - m[0]) + abs(p[1] - m[1])
            unk = sum((p[0] + dx, p[1] + dy) not in t for dx in range(-4, 5) for dy in range(-4, 5))
            return -unk + 0.6 * abs(d - 12)
        best = min(c, key=score)
        step_to(best, bad)
    report(before)


def report(before):
    l = look(); you = l.get("you") or {}
    print("at", you.get("x"), you.get("y"), (l.get("region") or {}).get("name", "corridor"))
    for s in l.get("known_spots", []):
        print("NEW " if s.get("id") not in before else "    ", "SPOT", s.get("id"), s.get("x"), s.get("y"), s.get("kind", ""), s.get("status", ""), s.get("marks", ""))


def room(name):
    f = os.path.join(KIT, "regions_full.json")
    if not os.path.exists(f): sys.exit("regions_full.json missing: is `node wslog.mjs` running?")
    d = json.load(open(f)); found = []
    def walk(o):
        if isinstance(o, dict):
            if "name" in o and "w" in o and name.lower() in str(o["name"]).lower(): found.append(o)
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(d)
    if not found: sys.exit("no room matches " + name)
    r = found[0]; print("room", r)
    explore_to(r["x"] + r["w"] // 2, r["y"] + r["h"] // 2)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__)
    elif a[0] == "sweep": sweep(int(a[1]) if len(a) > 1 else 6)
    elif a[0] == "room": room(" ".join(a[1:]))
    else: explore_to(int(a[0]), int(a[1]))
