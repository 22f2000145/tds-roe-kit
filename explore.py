import sys, json, time
from maze import act, go
WALK = set(".+?*$%!O J^_D") - {" "}
def known(l):
    m = l["map"]; ox, oy = m["origin"]; t = {}
    for y, r in enumerate(m["rows"]):
        for x, c in enumerate(r): t[(ox + x, oy + y)] = c
    return t
def explore_to(gx, gy, maxhops=25):
    for hop in range(maxhops):
        l = act({"t": "look"}); me = (l["you"]["x"], l["you"]["y"])
        if abs(me[0] - gx) + abs(me[1] - gy) <= 1: return l
        t = known(l)
        if (gx, gy) in t and t[(gx, gy)] in WALK:
            r = go(gx, gy)
            if r: return r
        # frontier tiles: walkable and next to unknown
        def unk(p): return t.get(p, " ") == " "
        cands = [p for p, c in t.items() if c in WALK and p != me and any(unk((p[0]+dx, p[1]+dy)) for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)))]
        if not cands: cands = [p for p, c in t.items() if c in WALK and p != me]
        best = min(cands, key=lambda p: abs(p[0]-gx) + abs(p[1]-gy) + 0.3*(abs(p[0]-me[0]) + abs(p[1]-me[1])))
        r = act({"t": "travel", "x": best[0], "y": best[1]})
        if "arrives_at" not in r:
            t[best] = "#"; continue
        while act({"t": "look"})["you"]["moving"]: time.sleep(1)
    return act({"t": "look"})
if __name__ == "__main__":
    l = explore_to(int(sys.argv[1]), int(sys.argv[2]))
    print(l["you"]["x"], l["you"]["y"], l["region"] and l["region"]["name"])
    for s in l["known_spots"]: print("SPOT", s["id"], s["x"], s["y"], s.get("marks"), s.get("status"))
