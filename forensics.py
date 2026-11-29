#!/usr/bin/env python3
"""Summarise wslog.jsonl for forensics desks: every room entry (IST time, room, sign, sensor),
every non-movement event (announcements etc.), and the distinct-room count.
  python3 forensics.py            -> full timeline
  python3 forensics.py grep WORD  -> raw messages containing WORD (e.g. keychain, lift, chai, temp)
  python3 forensics.py room NAME  -> where a room is (x,y,w,h) from regions.json"""
import json, sys
import os
W = os.environ.get("MAZE_WORLD")
rows = []
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wslog.jsonl")):
    try: r = json.loads(l)
    except Exception: continue                      # half-written last line
    if W and r.get("world", W) != W: continue        # ignore logs from other worlds
    rows.append(r)
def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
if len(sys.argv) > 2 and sys.argv[1] == "grep":
    for r in rows:
        if sys.argv[2].lower() in r["data"].lower(): print(r["ist"], r["data"][:600])
elif len(sys.argv) > 2 and sys.argv[1] == "room":
    reg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regions_full.json")))
    for o in walk(reg):
        if "name" in o and "w" in o and sys.argv[2].lower() in o["name"].lower(): print(o)
else:
    seen = []
    for r in rows:
        try: d = json.loads(r["data"])
        except Exception: continue
        for o in walk(d):
            t = o.get("text")
            if isinstance(t, str) and t.startswith("You enter"):
                room = (o.get("region") or {}).get("name", t)
                if room not in seen: seen.append(room)
                print(r["ist"], "ENTER", room, "| sign:", o.get("sign"), "| sensor:", o.get("sensor"))
            elif o.get("t") not in (None, "batch", "others", "me", "ledger") and "regions" not in o:
                print(r["ist"], "EVENT", json.dumps(o)[:400])
    print("\nDistinct rooms entered (in order):", len(seen)); print(seen)
