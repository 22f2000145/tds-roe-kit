#!/usr/bin/env python3
"""API desk (stream lab) client. Usage:
  python3 stream_client.py TICKET test     # free: runs rules.py on sandbox samples, shows mismatches
  python3 stream_client.py TICKET start    # starts the ONE 15-minute attempt and answers live
  python3 stream_client.py TICKET resume   # reconnect to a running attempt (after a crash)
  python3 stream_client.py TICKET finish   # stop and bank marks
rules.py is reloaded automatically whenever you save it, so edit it live when a notice arrives."""
import sys, json, time, importlib, os, urllib.request, traceback
B = "https://tds-network-games.sanand.workers.dev/maze/api/lab/stream/"
TICKET, MODE = sys.argv[1], sys.argv[2]
def api(action, body=None):
    r = urllib.request.Request(B + action, data=json.dumps(body or {}).encode(),
        headers={"User-Agent": "Mozilla/5.0 solver", "Content-Type": "application/json", "Authorization": "Bearer " + TICKET})
    return json.loads(urllib.request.urlopen(r, timeout=10).read())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rules
mtime = os.path.getmtime(rules.__file__)
def reload_rules(history, state):
    global mtime
    m = os.path.getmtime(rules.__file__)
    if m != mtime:
        mtime = m
        try:
            importlib.reload(rules); state.clear()
            for seq, body in history:            # rebuild state like the web page does
                try: rules.handle(body, seq, state)
                except Exception: pass
            print(f"[rules reloaded, replayed {len(history)}]", flush=True)
        except Exception: traceback.print_exc()
def run(body, seq, state):
    try: return rules.handle(body, seq, state)
    except Exception as e: print("HANDLER ERROR", seq, body, e, flush=True); return None

if MODE == "test":
    t = api("task"); print("RULES:", t["rules"]); sb = t["sandbox"]; st = {}; ok = n = 0
    for i, (m, e) in enumerate(zip(sb["messages"], sb["expected"])):
        if "notice" in m: print("NOTICE:", m)
        out = run(m, i + 1, st)
        if not e: continue
        n += 1
        if out and all(str(out.get(k)) == str(v) for k, v in e.items()): ok += 1
        else: print("MISMATCH", m, "want", e, "got", out)
    print(f"{ok}/{n} sample replies right"); print("attempt:", t.get("attempt") and {k: v for k, v in t["attempt"].items() if k != "messages"})
    sys.exit()
if MODE == "finish": print(api("finish")); sys.exit()
if MODE == "start": print(api("start")); time.sleep(2)
after, pending, history, state = 0, {}, [], {}
log = open("stream_log.jsonl", "a")
while True:
    reload_rules(history, state)
    try:
        r = api("sync", {"after": after, "responses": [{"seq": s, "reply": v} for s, v in pending.items()], "deploy": {"version": 1}})
    except Exception as e:
        print("sync error", e, flush=True); time.sleep(1); continue
    for x in r.get("results", []):
        pending.pop(x["seq"], None)
        if x.get("ok") is False: print("WRONG", json.dumps(x), flush=True)
    for m in r.get("messages", []):
        if m["seq"] <= after: continue
        after = m["seq"]; body = m["body"]; history.append((m["seq"], body))
        log.write(json.dumps(m) + "\n"); log.flush()
        if "notice" in body: print("\n=== NOTICE (seq %s) ===\n%s\n" % (m["seq"], json.dumps(body)), flush=True)
        reply = run(body, m["seq"], state)
        if m.get("deadline") is not None and reply is not None: pending[m["seq"]] = reply
    s = r.get("score", {})
    print(f"after={after} earned={s.get('earned')} rel={s.get('multiplier')} ok={s.get('correct')} wrong={s.get('wrong')} missed={s.get('missed')}", flush=True)
    if r.get("finished"): print("FINISHED", s); break
    time.sleep(0.7)
