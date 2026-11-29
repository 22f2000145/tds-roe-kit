#!/usr/bin/env python3
"""Offline tests: no network, no token. Run: python3 tests/test_offline.py  (doctor.sh runs it too)."""
import os, sys, json, subprocess, shutil, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
os.environ.setdefault("MAZE_TOKEN", "offline-test")
from maze import solve
import rules

fails = 0
def eq(name, got, want):
    global fails
    ok = str(got) == str(want); fails += not ok
    print(("ok  " if ok else "FAIL"), name, "got", repr(got), "" if ok else f"want {want!r}")

# --- quick task solvers (real prompts from the practice mazes)
eq("sales", solve("Level 1. Here are 8 sales rows as CSV:\nregion,qty,price\nSouth,9,58\nEast,5,95\nNorth,5,69\nWest,4,20\nSouth,8,41\nEast,8,34\nEast,8,63\nSouth,7,92\nWhat is the total revenue (qty × price) for East? Type a number."), 5*95+8*34+8*63)
eq("router", solve("A router has 4 routes: 10.0.0.0/8 goes to eth0. 10.174.0.0/16 goes to eth1. 10.174.225.0/24 goes to eth2. Everything else goes to eth3. A packet goes to 10.175.225.175. Which interface does the router use? Type eth0, eth1, eth2 or eth3."), "eth0")
eq("even", solve("Level 1. How many of these numbers are even: 82, 73, 21, 96, 41, 76, 32, 24, 11? Type a number."), 5)
eq("change", solve("Level 3. You buy 7 snacks. They cost ₹61, 158, 241, 130, 119, 209, 255. You pay ₹1200. How much change do you get, in ₹? Type a number."), 27)
eq("hexip", solve("Level 1. The label says 0xb4c2c8e7. Write it as an IPv4 address with dots, for example 10.1.2.3."), "180.194.200.231")
eq("cidr", solve("Level 2. The firewall allows 10.103.204.0/22. How many of these addresses does it allow? 10.103.205.159, 10.103.207.132, 10.103.205.39, 10.103.209.57, 10.103.209.6, 10.103.205.184, 10.103.207.37, 10.103.204.150. Type a number."), 6)
eq("logs", solve("Level 1. Each line is: path, status code, response time in ms.\n/health 404 654\n/health 200 129\n/api/login 500 486\n/api/login 503 172\n/health 500 352\nWhat is the total response time (ms) of the requests with status 500 or 503? Type a number."), 486+172+352)
eq("printer", solve("Level 1. Your team printed jobs of 11, 14, 35, 59, 29, 7 pages. The first 100 pages in total cost ₹6 each. Each page after that costs ₹4. What is the total cost, in ₹? Type a number."), 100*6+55*4)
eq("primes", solve("Level 1. How many of these numbers are prime: 20, 2, 52, 164, 121, 130, 149, 107, 193, 81, 101, 110? Type a number."), 5)
eq("median", solve("Level 1. Here are 9 invoice amounts: 644, 121, 786, 745, 976, 508, 512, 947, 805. What is the median (the middle value after you sort them)? Type a number."), 745)
eq("sha", solve("What are the first 8 characters of the SHA-256 hash (in hex) of this exact text: parser-vector-cache-lambda-960"), __import__("hashlib").sha256(b"parser-vector-cache-lambda-960").hexdigest()[:8])
eq("caesar", solve('The whiteboard says "dwwdfn dw gdzq". The letters moved 3 places forward. What did it say before?'), "attack at dawn")
eq("unknown -> None", solve("Something brand new nobody has seen"), None)

# --- Observatory decoding (format from maze.js: base64(JSON))
import obs, base64 as _b
enc = lambda v: _b.b64encode(json.dumps(v).encode()).decode()
eq("obs decode list", obs.decode(enc([1001, 1033.5, 998])), [1001, 1033.5, 998])
eq("obs decode text", obs.decode(enc("ORION-42")), "ORION-42")
eq("obs family", [obs.family(x) for x in ("obs-peak", "obs-trace-2", "obsolete", "logs")], ["peak", "trace", None, None])
eq("obs fmt", (obs.fmt(1013.0), obs.fmt(7.5)), ("1013", "7.5"))

# --- API desk rules: replay the practice stream, must never crash
st = {}; n = err = 0
for l in open(os.path.join(ROOT, "samples/stream_practice.jsonl")):
    m = json.loads(l)
    try: rules.handle(m["body"], m["seq"], st); n += 1
    except Exception as e: err += 1; print("rules crash", m["seq"], e)
eq(f"rules replay ({n} msgs)", err, 0)
eq("rules duplicate", rules.handle({"id": "x1", "price": 100, "quantity": 2}, 1, {}), {"id": "x1", "total": 200})
s2 = {}; rules.handle({"id": "a", "price": 100, "quantity": 1}, 1, s2)
eq("rules refund too large", rules.handle({"id": "r", "type": "refund", "order_id": "a", "amount": 999}, 2, s2).get("error"), "REFUND_TOO_LARGE")
s3 = {}; rules.handle({"notice": 'Loyalty points: every purchase reply now also has "points": one point for every full ₹50 of the final total (total in paise ÷ 5000, rounded down).', "effective_from": 5}, 4, s3)
eq("rules points", rules.handle({"id": "p", "price": 9999, "quantity": 1}, 6, s3).get("points"), 1)
s4 = {}; rules.handle({"notice": "Merch lines get 12% tax: line total × 112 / 100, before the coupon."}, 1, s4)
eq("rules merch tax", rules.handle({"id": "m", "items": [{"unit_price": 100, "qty": 1, "category": "merch"}]}, 2, s4)["total"], 112)
eq("rules invalid", rules.handle({"id": "b", "price": 100, "quantity": 0}, 3, s2).get("error"), "INVALID")

# --- Food stall model on the saved practice level
tmp = tempfile.mkdtemp(); d = os.path.join(tmp, "fc"); shutil.copytree(os.path.join(ROOT, "samples"), d)
r = subprocess.run([sys.executable, os.path.join(ROOT, "fc_model.py"), d], capture_output=True, text=True, timeout=120)
ok = r.returncode == 0 and os.path.exists(os.path.join(d, "plan.csv"))
import csv
rows = list(csv.DictReader(open(os.path.join(d, "plan.csv")))) if ok else []
up = list(csv.DictReader(open(os.path.join(d, "upcoming.csv"))))
eq("fc_model plan rows == upcoming rows", len(rows), len(up))
eq("fc_model quantities >= 0", all(int(x["quantity"]) >= 0 for x in rows) if rows else False, True)
if not ok: print(r.stderr[-800:])
shutil.rmtree(tmp)

print(f"{'ALL PASS' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
