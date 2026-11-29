"""Simple, robust walker (it worked in the ROE when explore.py stalled).  python3 goto.py X Y [SECONDS]
Tries a direct travel to X,Y; otherwise walks to the NEAREST unexplored edge (within 25 squares) leaning toward X,Y. Prints TASK lines
for every task it sees. Run it in the background: setsid nohup python3 -u goto.py X Y 300 > goto.out 2>&1 &   (stop: bash stop.sh goto)"""
import sys, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(os.path.dirname(os.path.abspath(__file__)))
import explore, maze
gx, gy = int(sys.argv[1]), int(sys.argv[2]); secs = float(sys.argv[3]) if len(sys.argv) > 3 else 300
open('goto.pid', 'w').write(str(os.getpid()))
bad = set(); t_end = time.time() + secs; seen_spots = set()
while time.time() < t_end:
    l = maze.look(); you = l["you"]; m = (you["x"], you["y"])
    for s in l.get("known_spots", []):
        if s.get("type") == "challenge" and s["id"] not in seen_spots and "group" not in s["id"]:
            seen_spots.add(s["id"]); print("TASK", s["id"], s["x"], s["y"], s.get("kind"), s.get("status"), s.get("marks"), flush=True)
    if abs(m[0] - gx) + abs(m[1] - gy) <= 1: print("ARRIVED", flush=True); break
    r = maze.act({"t": "travel", "x": gx, "y": gy})
    if "arrives_at" in r:
        time.sleep(max(0.5, (r["arrives_at"] / 1000 - time.time()))); continue
    t = explore.tiles()
    c = [p for p in explore.frontier(t) if p not in bad and p != m]
    if not c: print("no frontier"); break
    near = [p for p in c if abs(p[0]-m[0])+abs(p[1]-m[1]) <= 25] or c
    best = min(near, key=lambda p: abs(p[0] - gx) + abs(p[1] - gy) + 2.0 * (abs(p[0] - m[0]) + abs(p[1] - m[1])))
    r = maze.act({"t": "travel", "x": best[0], "y": best[1]})
    if "arrives_at" not in r: bad.add(best); continue
    time.sleep(max(0.3, r["arrives_at"] / 1000 - time.time()) + 0.2)
    print("at", maze.look()["you"]["x"], maze.look()["you"]["y"], flush=True)
