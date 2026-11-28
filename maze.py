#!/usr/bin/env python3
"""Maze agent helper. Set env MAZE_TOKEN (sessionStorage maze-session) and MAZE_WORLD (from URL #world=...).
  python3 maze.py look            -> position, clock, total, ledger, known spots
  python3 maze.py go X Y          -> travel and wait until arrived (prints room + inspect text)
  python3 maze.py ex              -> examine the spot you stand on (full prompt)
  python3 maze.py ans SPOT "text" -> answer (use \\n inside text for multi-line forensics answers)
  python3 maze.py inspect         -> 'Look around the room' (forensics facts: extinguisher, wifi, asset tag)
  python3 maze.py auto SPOT       -> auto-solve known task kinds at the current level (sales/checksum/cipher/primes)
  python3 maze.py ext SPOT [ANSWER]-> external task: no answer = show prompt; with answer = check + send token back
  python3 maze.py use ITEM        -> e.g. minutes:3, hint, skip, compass, teleport
  python3 maze.py raw '{"t":"..."}'"""
import os, sys, json, time, re, hashlib, urllib.request
B = "https://tds-network-games.sanand.workers.dev"
TOK = os.environ["MAZE_TOKEN"]; WORLD = os.environ.get("MAZE_WORLD", "practice-labs")
def post(url, body, auth=True):
    h = {"User-Agent": "Mozilla/5.0 solver", "Content-Type": "application/json"}   # custom UA: Cloudflare 1010 blocks default
    if auth: h["Authorization"] = "Bearer " + TOK
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=h)
    try: return json.loads(urllib.request.urlopen(req, timeout=15).read())
    except urllib.error.HTTPError as e: return json.loads(e.read() or b"{}")
def act(o): return post(f"{B}/maze/api/w/{WORLD}/act", o)
def go(x, y):
    r = act({"t": "travel", "x": x, "y": y})
    if "arrives_at" not in r: print("travel:", r); return None
    while True:
        time.sleep(1.2); l = act({"t": "look"})
        if not l["you"]["moving"]: return l
def isprime(n): return n > 1 and all(n % i for i in range(2, int(n ** .5) + 1))
def vig_dec(c, k):
    o, i = "", 0
    for ch in c:
        if not ch.isalpha(): o += ch; continue
        o += chr((ord(ch) - 97 - (ord(k[i % len(k)]) - 97)) % 26 + 97); i += 1
    return o
def auto(spot):
    s = act({"t": "examine"})["spot"]; p = s["prompt"]; print(p)
    if "SHA-256" in p:
        a = hashlib.sha256(p.split("exact text: ")[1].strip().encode()).hexdigest()[:8]
    elif "You do not know the number" in p:
        c = re.search(r'says "([^"]+)"', p).group(1); w = re.search(r"last word is (\w+)", p).group(1)
        for n in range(26):
            a = "".join(chr((ord(ch) - 97 - n) % 26 + 97) if ch.isalpha() else ch for ch in c)
            if a.split()[-1] == w: break
    elif "places forward" in p or "places back" in p:
        c = re.search(r'says "([^"]+)"', p).group(1); n = int(re.search(r"(\d+) places", p).group(1))
        if "back" in p: n = -n
        a = "".join(chr((ord(ch) - 97 - n) % 26 + 97) if ch.isalpha() else ch for ch in c)
    elif "Vigen" in p:
        c = re.search(r'says "([^"]+)"', p).group(1); k = re.search(r'key "([^"]+)"', p).group(1); a = vig_dec(c, k)
    elif "response time" in p:
        rows = re.findall(r"^(\S+) (\d{3}) (\d+)$", p, re.M); q = p.strip().split("\n")[-1]
        codes = [int(c) for c in re.findall(r"\b([1-5]\d\d)\b", q)]; path = re.search(r"(/[\w/]+)", q)
        sel = [r for r in rows if (not codes or int(r[1]) in codes) and (not path or r[0] == path.group(1))]
        if "average" in q: a = round(sum(int(r[2]) for r in sel) / len(sel), 2)
        elif "How many" in q: a = len(sel)
        else: a = sum(int(r[2]) for r in sel)
    elif "are even" in p or "are odd" in p:
        nums = [int(x) for x in re.findall(r"\d+", p.split(":", 1)[1].split("?")[0])]
        a = sum((n % 2 == 0) if "even" in p else (n % 2 == 1) for n in nums)
    elif "median" in p:
        import statistics
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", p.split(":", 1)[1].split("What")[0])]
        a = statistics.median(nums); a = int(a) if a == int(a) else a
    elif "prime" in p:
        a = sum(isprime(int(x)) for x in re.findall(r"\d+", p.split(":", 1)[1].split("?")[0]))
    elif "revenue" in p:
        lines = p.split("\n"); hdr = None; rows = []
        for l in lines:
            if hdr is None and re.match(r"^[a-z_]+(,[a-z_]+)+$", l): hdr = l.split(","); continue
            if hdr and l.count(",") == len(hdr) - 1: rows.append(dict(zip(hdr, l.split(","))))
        m = re.search(r"for (\w+)\?", lines[-1]); tgt = m.group(1) if m else None
        tot = sum(float(r["qty"]) * float(r["price"]) for r in rows if tgt is None or tgt in r.values())
        a = int(tot) if tot == int(tot) else round(tot, 2)
    else:
        print("UNKNOWN KIND - solve by hand, then: maze.py ans", spot, '"..."'); return
    print("ANSWER:", a); body = {"t": "answer", "spot": spot, "answer": str(a)}
    cc = s.get("client_check")
    if cc:
        ok = hashlib.sha256((cc["salt"] + str(a).strip().lower()).encode()).hexdigest() == cc["sha256"]
        print("client hash match:", ok); body["client_ok"] = ok
    print(act(body).get("message"))
def ext(spot, answer=None):
    if answer is None:
        tk = act({"t": "link", "spot": spot}); print(tk.get("url", tk)); open(f".ticket_{spot}", "w").write(tk.get("ticket", ""))
        if tk.get("kind") == "external" and "/maze/ext/" in tk.get("url", ""):
            print(json.dumps(json.loads(urllib.request.urlopen(urllib.request.Request(
                f"{B}/maze/api/ext/task?ticket={tk['ticket']}", headers={"User-Agent": "Mozilla/5.0 solver"})).read()), indent=1))
        return
    tk = open(f".ticket_{spot}").read().strip()
    r = post(f"{B}/maze/api/ext/check", {"ticket": tk, "answer": answer}, auth=False); print(r.get("correct"), r.get("message"))
    if r.get("token"): print(act({"t": "token", "spot": spot, "token": r["token"]}).get("message"))
if __name__ == "__main__":
    c = sys.argv[1]; a = sys.argv[2:]
    if c == "look":
        d = act({"t": "look"}); print("you", d["you"]); print("room", d["region"]); print("total", d["total"], "left_s", d["clock"]["left_ms"] // 1000)
        for l in d["ledger"]: print("LEDGER", l["id"], l["status"], l.get("level"), l["marks"], "/", l["max"], "at", l["at"], l["kind"])
        for s in d["known_spots"]: print("SPOT", s)
    elif c == "go": l = go(int(a[0]), int(a[1])); l and print(l["region"]["name"] if l.get("region") else "corridor", act({"t": "inspect"}))
    elif c == "ex": print(json.dumps(act({"t": "examine"}), indent=1)[:6000])
    elif c == "ans": print(act({"t": "answer", "spot": a[0], "answer": a[1].replace("\\n", "\n")}))
    elif c == "inspect": print(act({"t": "inspect"}))
    elif c == "auto": auto(a[0])
    elif c == "ext": ext(a[0], a[1] if len(a) > 1 else None)
    elif c == "use": print(act({"t": "use", "perk": a[0], **({"spot": a[1]} if len(a) > 1 else {})}))
    elif c == "raw": print(json.dumps(act(json.loads(a[0])), indent=1))
