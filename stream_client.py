#!/usr/bin/env python3
"""API desk (stream lab) client. Usage:
  python3 stream_client.py TICKET test     # free: runs rules.py on sandbox samples, shows mismatches
  python3 stream_client.py TICKET start    # starts the ONE 15-minute attempt and answers live
  python3 stream_client.py TICKET resume   # reconnect to a running attempt (after a crash)
  python3 stream_client.py TICKET finish   # stop and bank marks
rules.py is reloaded automatically whenever you save it, so edit it live when a notice arrives."""
import sys, json, time, importlib, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BASE, http, ticket
if len(sys.argv) < 3: sys.exit(__doc__)
LAB = os.environ.get("STREAM_LAB", "stream")          # same client works if the API service desk uses another lab name
B = f"{BASE}/maze/api/lab/{LAB}/"
TARG, MODE = sys.argv[1], sys.argv[2]; TICKET = ticket(TARG)
def api(action, body=None):
    global TICKET
    t = ticket(TARG)                                   # `maze.py link` on another desk of the same lab issues a NEW ticket
    if t != TICKET: TICKET = t; print("[using newer ticket from file]", flush=True)   # and the old one stops scoring
    r = http(B + action, body or {}, bearer=TICKET, tries=3, timeout=10)
    if r.get("http_error") == 401: print("!! ticket rejected (401): stand on the desk and `python3 maze.py link SPOT` again", flush=True)
    return r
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
    t = api("task"); json.dump(t, open(f"task_{LAB}.json", "w"), indent=1)
    print("RULES:", t.get("rules")); sb = t.get("sandbox") or {}; st = {}; ok = n = 0
    if not sb: print("no sandbox in task; keys:", list(t)); sys.exit()
    for i, (m, e) in enumerate(zip(sb.get("messages", []), sb.get("expected", []))):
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
after, pending, history, state, sent = 0, {}, [], {}, {}
log = open(f"stream_log_{time.strftime('%m%d_%H%M')}.jsonl", "a"); errs = 0
while True:
    reload_rules(history, state)
    r = api("sync", {"after": after, "responses": [{"seq": s, "reply": v} for s, v in pending.items()], "deploy": {"version": 1}})
    if "http_error" in r or "net_error" in r:
        errs += 1; print("sync error", r, flush=True)
        if r.get("http_error") in (401, 403, 404) and errs > 5: print("giving up: ticket/attempt is gone"); break
        time.sleep(min(5, 0.5 * errs)); continue
    errs = 0
    for x in r.get("results", []):
        pending.pop(x["seq"], None)
        if x.get("ok") is False:
            print("WRONG", json.dumps(x), flush=True)
            if not x.get("dup"):
                body = next((b for q, b in history if q == x["seq"]), None)
                open("stream_wrong.txt", "a").write(json.dumps({"seq": x["seq"], "msg": body, "ours": sent.get(x["seq"])}) + "\n")
    for m in r.get("messages", []):
        if m["seq"] <= after: continue
        after = m["seq"]; body = m["body"]; history.append((m["seq"], body))
        log.write(json.dumps(m) + "\n"); log.flush()
        if "notice" in body:
            print("\n=== NOTICE (seq %s) ===\n%s\n" % (m["seq"], json.dumps(body)), flush=True)
            open("stream_notices.txt", "a").write(f"seq {m['seq']} (from {body.get('effective_from')}): {body['notice']}\n")
        reply = run(body, m["seq"], state)
        if m.get("deadline") is not None and reply is not None: pending[m["seq"]] = reply; sent[m["seq"]] = reply
    s = r.get("score", {})
    print(f"after={after} earned={s.get('earned')} rel={s.get('multiplier')} ok={s.get('correct')} wrong={s.get('wrong')} missed={s.get('missed')}", flush=True)
    if r.get("finished"): print("FINISHED", s); break
    time.sleep(0.7)
