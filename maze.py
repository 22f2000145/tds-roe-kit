#!/usr/bin/env python3
"""Maze agent helper (v2). Env: MAZE_TOKEN (sessionStorage "maze-session"), MAZE_WORLD (URL #world=...).
  python3 maze.py look             -> position, clock, total, ledger, known spots (also updates map_cache.json)
  python3 maze.py kinds            -> marks per task kind vs its cap: where marks are still cheap (mastery)
  python3 maze.py spots            -> known spots, nearest first, with status
  python3 maze.py go X Y           -> travel and wait until arrived (prints room + inspect text)
  python3 maze.py ex               -> examine the spot you stand on (full prompt + fields)
  python3 maze.py ans SPOT "text"  -> answer (\\n = new line, for forensics). Refuses placeholders.
  python3 maze.py inspect          -> 'Look around the room' (forensics facts)
  python3 maze.py auto SPOT        -> auto-solve known kinds; unknown kinds print the prompt for you to solve
  python3 maze.py link SPOT        -> ticket + url for lab/external/exam spots; saves ticket to t_SPOT (+ t_<lab>)
  python3 maze.py ext SPOT [ANS]   -> external task: no ANS = show prompt; with ANS = check + send token back
  python3 maze.py token SPOT CODE  -> send a code back (exam-site desks, jigsaw, ...). Stand on the spot.
  python3 maze.py use ITEM [SPOT]  -> e.g. minutes:3, hint, skip, compass, teleport
  python3 maze.py raw '{"t":"..."}'
  python3 maze.py time             -> minutes left"""
import os, sys, json, time, re, hashlib, base64, math
from common import BASE, http, env, dump, KIT

TOK = env("MAZE_TOKEN", required=True)
WORLD = env("MAZE_WORLD", "roe-2026-11")
MAPF = os.path.join(KIT, "map_cache.json")


def _account():
    """Who the token belongs to (hashed). Map cache / play state / Observatory answers are kept per world AND account:
    a second account on the same world must not reuse the first one's map (travel fails with no_route)."""
    try:
        seg = TOK.split(".")[1]; seg += "=" * (-len(seg) % 4)
        return hashlib.sha1(json.loads(base64.urlsafe_b64decode(seg)).get("sub", "").encode()).hexdigest()[:10]
    except Exception:
        return "anon"


ACCOUNT = _account()
KEY = f"{WORLD}:{ACCOUNT}"          # use this (not WORLD) for any cached personal state


def act(o):
    r = http(f"{BASE}/maze/api/w/{WORLD}/act", o, bearer=TOK)
    if r.get("http_error") == 401 or r.get("error") in ("unauthorized", "bad_token"):
        print("!! TOKEN REJECTED: get a fresh maze-session from the maze tab and re-run `. ./env.sh`", file=sys.stderr)
    if isinstance(r, dict) and isinstance(r.get("map"), dict):
        _merge_map(r["map"])
    return r


def _merge_map(m):
    try:
        ox, oy = m["origin"]
        cache = json.load(open(MAPF)) if os.path.exists(MAPF) else {}
        cw = cache.setdefault(KEY, {})
        for y, row in enumerate(m["rows"]):
            for x, c in enumerate(row):
                if c != " ":
                    cw[f"{ox + x},{oy + y}"] = c
        json.dump(cache, open(MAPF + ".tmp", "w")); os.replace(MAPF + ".tmp", MAPF)
    except Exception:
        pass


def _obs_done():
    f = os.path.join(KIT, "obs_answers.json")
    try: return json.load(open(f)).get("key") == KEY
    except Exception: return False


def look():
    return act({"t": "look"})


_explore_fallback = not os.environ.get("ROE_NO_EXPLORE_FALLBACK")


def go(x, y, timeout=90):
    r = act({"t": "travel", "x": int(x), "y": int(y)})
    for _ in range(3):                                  # frozen by a trap / meeting: use a skip item or wait it out
        txt = json.dumps(r).lower()
        if "arrives_at" in r or not any(w in txt for w in ("move again", "frozen", "trap", "wait")): break
        inv = (look().get("you") or {}).get("inventory") or {}
        if any(k.startswith("skip") for k in inv): print("trap: using skip item"); act({"t": "use", "perk": next(k for k in inv if k.startswith("skip"))})
        else:
            until = r.get("until") or 0; w = max(1, min(30, (until / 1000 - time.time()) if until else 10)); print(f"trap: waiting {w:.0f}s"); time.sleep(w)
        r = act({"t": "travel", "x": int(x), "y": int(y)})
    if "arrives_at" not in r:
        print("travel failed:", r)
        if _explore_fallback and any(w in json.dumps(r).lower() for w in ("unexplored", "no_route", "not seen", "explore more")):
            print("-> path unknown or changed: exploring toward", x, y, "by itself")
            try:
                import explore
                explore.explore_to(int(x), int(y), maxhops=25)
                you = (look().get("you") or {})
                if abs(you.get("x", -99) - int(x)) + abs(you.get("y", -99) - int(y)) <= 1: return look()
                r2 = act({"t": "travel", "x": int(x), "y": int(y)})
                if "arrives_at" in r2: r = r2
                else: return None
            except Exception as ex:
                print("explore fallback failed:", ex); return None
        else:
            return None
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(1.0)
        l = look()
        you = l.get("you") or {}
        if not you.get("moving", False):
            return l
        if not os.environ.get("ROE_NO_OBS_GUARD") and (l.get("region") or {}).get("type") == "observatory" \
                and not _obs_done():
            act({"t": "travel", "x": you.get("x"), "y": you.get("y")})
            print("!!! Stopped inside the OBSERVATORY (one-way room). Run:  python3 obs.py auto"); return look()
    print("still moving after", timeout, "s"); return look()


def left_min(l=None):
    l = l or look()
    ms = (l.get("clock") or {}).get("left_ms")
    return None if ms is None else round(ms / 60000, 1)


# ---------------------------------------------------------------- solvers
def isprime(n): return n > 1 and all(n % i for i in range(2, int(n ** .5) + 1))


def shift(c, n):
    return "".join(chr((ord(ch.lower()) - 97 - n) % 26 + 97) if ch.isalpha() and ch.isascii() else ch for ch in c)


def vig_dec(c, k):
    o, i = "", 0
    for ch in c:
        if not (ch.isalpha() and ch.isascii()): o += ch; continue
        o += chr((ord(ch.lower()) - 97 - (ord(k[i % len(k)].lower()) - 97)) % 26 + 97); i += 1
    return o


def num(x):
    x = float(x)
    return int(x) if x == int(x) else round(x, 2)


def _tables(p):
    """Parse labelled CSV blocks like 'Orders:' / 'Prices:' -> {label_lower: [ {col: val} ]}."""
    lines = [l.strip() for l in p.splitlines()]
    out, cur, hdr = {}, None, None
    lab = re.compile(r"\b(orders|prices|products|costs|items|regions|stock)\s*:\s*(.*)$", re.I)
    for l in lines:
        m = lab.search(l)
        if m:
            cur = m.group(1).lower(); hdr = None; out.setdefault(cur, [])
            rest = m.group(2).strip()
            if "," in rest:
                hdr = [c.strip().lower() for c in rest.split(",")]
            continue
        if cur is None or not l: continue
        if "," not in l:
            if re.match(r"^(what|which|how|type|give|return)\b", l, re.I) or l.endswith("?"):
                cur = None
            continue
        cells = [c.strip() for c in l.split(",")]
        if hdr is None:
            hdr = [c.lower() for c in cells]; continue
        if len(cells) == len(hdr):
            out[cur].append(dict(zip(hdr, cells)))
    return out


def _join_tables(p):
    t = _tables(p)
    orders = t.get("orders") or t.get("items") or []
    prices = t.get("prices") or t.get("products") or t.get("costs") or []
    if not orders or not prices: return None
    price = {}
    for r in prices:
        name = r.get("product") or r.get("item") or r.get("sku") or r.get("name")
        if name is None: continue
        v = r.get("price") or r.get("unit_price") or r.get("cost")
        if v is None: continue
        price[name] = float(v)
        if r.get("cost") is not None: price[name + "\0cost"] = float(r["cost"])
    q = p.strip().split("\n")[-1]
    profit = "profit" in q.lower()
    rows = []
    for r in orders:
        prod = r.get("product") or r.get("item") or r.get("sku")
        qty = float(r.get("qty") or r.get("quantity") or r.get("count") or 0)
        if prod is None or prod not in price: continue
        unit = price[prod] - (price.get(prod + "\0cost", 0) if profit else 0)
        rows.append((r.get("region") or r.get("city") or "", qty * unit))
    if not rows: return None
    regions = sorted({r for r, _ in rows if r})
    if "which region" in q.lower() or "highest" in q.lower() or "most" in q.lower():
        agg = {}
        for r, v in rows: agg[r] = agg.get(r, 0) + v
        return max(agg, key=agg.get) if agg else None
    tgt = next((r for r in regions if re.search(r"\b%s\b" % re.escape(r), q)), None)
    return num(sum(v for r, v in rows if tgt is None or r == tgt))


def solve(p):
    """Return an answer for a known prompt kind, or None. Pure function: test with solver_test.py."""
    q = p.strip().split("\n")[-1]
    if "How much change" in p:                                         # vending / exact change
        costs = [int(x) for x in re.findall(r"\d+", re.search(r"cost (.*?)\. You pay", p, re.S).group(1))]
        return int(re.search(r"You pay \D*(\d+)", p).group(1)) - sum(costs)
    if "IPv4" in p and re.search(r"0x[0-9a-fA-F]{8}", p):              # rack label hex -> dotted IP
        h = int(re.search(r"0x([0-9a-fA-F]{8})", p).group(1), 16)
        return ".".join(str((h >> s) & 255) for s in (24, 16, 8, 0))
    if "do not overlap" in p or ("both networks" in p and p.count("/") >= 2):   # CIDR overlap size
        import ipaddress
        a, b = [ipaddress.ip_network(n, strict=False) for n in re.findall(r"(\d+\.\d+\.\d+\.\d+/\d+)", p)[:2]]
        return min(a.num_addresses, b.num_addresses) if a.overlaps(b) else 0
    if "→" in p and "packet goes to" in p:                            # routing table, longest prefix match
        import ipaddress
        ip = ipaddress.ip_address(re.search(r"packet goes to (\d+\.\d+\.\d+\.\d+)", p).group(1))
        rt = [(ipaddress.ip_network(n, strict=False), i) for n, i in re.findall(r"(\d+\.\d+\.\d+\.\d+/\d+)\s*→\s*(\S+)", p)]
        m = [(n.prefixlen, i) for n, i in rt if ip in n]
        return max(m)[1] if m else None
    if re.search(r"allows? \d+\.\d+\.\d+\.\d+/\d+", p):                 # firewall CIDR count
        import ipaddress
        net = ipaddress.ip_network(re.search(r"(\d+\.\d+\.\d+\.\d+/\d+)", p).group(1), strict=False)
        rest = p.split("?", 1)[1] if "?" in p else p
        return sum(ipaddress.ip_address(a) in net for a in re.findall(r"\b\d+\.\d+\.\d+\.\d+\b(?!/)", rest))
    if "pages" in p and "after that" in p:                             # printer tiered cost
        jobs = [int(x) for x in re.findall(r"\d+", re.search(r"jobs of (.*?) pages", p).group(1))]
        tot = sum(jobs)
        tiers = re.findall(r"(?:first|next) (\d+) pages[^₹\d]*?₹?(\d+(?:\.\d+)?) each", p)
        last = re.search(r"after that costs? \D*?(\d+(?:\.\d+)?)", p)
        cost, left = 0.0, tot
        for n, c in tiers:
            take = min(left, int(n)); cost += take * float(c); left -= take
        cost += left * float(last.group(1)) if last else 0
        return num(cost)
    if "SHA-256" in p and "exact text: " in p:
        return hashlib.sha256(p.split("exact text: ")[1].strip().encode()).hexdigest()[:8]
    if "You do not know the number" in p:
        c = re.search(r'says "([^"]+)"', p).group(1); w = re.search(r"last word is (\w+)", p).group(1).lower()
        for n in range(26):
            if shift(c, n).split()[-1].strip(".,!?") == w: return shift(c, n)
        return None
    if "places forward" in p or "places back" in p:
        c = re.search(r'says "([^"]+)"', p).group(1); n = int(re.search(r"(\d+) places", p).group(1))
        return shift(c, -n if "back" in p else n)
    if "Vigen" in p:
        c = re.search(r'says "([^"]+)"', p).group(1); k = re.search(r'key "([^"]+)"', p).group(1)
        return vig_dec(c, k)
    if "response time" in p:
        rows = re.findall(r"^(\S+) (\d{3}) (\d+)$", p, re.M)
        codes = [int(c) for c in re.findall(r"\b([1-5]\d\d)\b", q)]; path = re.search(r"(/[\w/.-]+)", q)
        sel = [r for r in rows if (not codes or int(r[1]) in codes) and (not path or r[0] == path.group(1))]
        if not sel: return None
        if "average" in q or "mean" in q: return round(sum(int(r[2]) for r in sel) / len(sel), 2)
        if "How many" in q or "how many" in q: return len(sel)
        if "max" in q.lower() or "slowest" in q.lower(): return max(int(r[2]) for r in sel)
        return sum(int(r[2]) for r in sel)
    if "are even" in p or "are odd" in p:
        nums = [int(x) for x in re.findall(r"-?\d+", p.split(":", 1)[1].split("?")[0])]
        return sum((n % 2 == 0) if "even" in p else (n % 2 != 0) for n in nums)
    if "median" in p.lower():
        import statistics
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", p.split(":", 1)[1].split("What")[0])]
        return num(statistics.median(nums)) if nums else None
    if "prime" in p.lower():
        return sum(isprime(int(x)) for x in re.findall(r"\d+", p.split(":", 1)[1].split("?")[0]))
    if ("Orders:" in p or "orders:" in p) and ("Prices:" in p or "prices:" in p):   # 2-table join (sales L2+)
        return _join_tables(p)
    if "revenue" in p:
        lines = p.split("\n"); hdr = None; rows = []
        for l in lines:
            if hdr is None and re.match(r"^[a-z_]+(,[a-z_]+)+$", l.strip()): hdr = l.strip().split(","); continue
            if hdr and l.count(",") == len(hdr) - 1: rows.append(dict(zip(hdr, l.strip().split(","))))
        if not rows or "qty" not in hdr or "price" not in hdr: return None
        m = re.search(r"for (?:the )?(\w+)(?: region)?\?", lines[-1]); tgt = m.group(1) if m else None
        return num(sum(float(r["qty"]) * float(r["price"]) for r in rows if tgt is None or tgt in r.values()))
    if "goes to" in p and "Everything else goes to" in p:           # router terminal (longest prefix match)
        import ipaddress
        routes = re.findall(r"(\d+\.\d+\.\d+\.\d+/\d+) goes to (\w+)", p)
        default = re.search(r"Everything else goes to (\w+)", p).group(1)
        ip = ipaddress.ip_address(re.search(r"packet goes to (\d+\.\d+\.\d+\.\d+)", p).group(1))
        best = [(ipaddress.ip_network(n, strict=False).prefixlen, i) for n, i in routes if ip in ipaddress.ip_network(n, strict=False)]
        return max(best)[1] if best else default
    if re.search(r"[Bb]ase ?64", p):
        for cand in sorted(re.findall(r"[A-Za-z0-9+/]{8,}={0,2}", p), key=len, reverse=True):
            try:
                s = base64.b64decode(cand + "=" * (-len(cand) % 4), validate=True).decode()
                if s.isprintable(): return s
            except Exception: continue
        return None
    if re.search(r"\breverse", p, re.I) and re.search(r'"([^"]+)"', p):
        return re.search(r'"([^"]+)"', p).group(1)[::-1]
    if re.search(r"how many words", p, re.I) and re.search(r'"([^"]+)"', p):
        return len(re.search(r'"([^"]+)"', p).group(1).split())
    return None


def client_ok(spot_info, a):
    cc = spot_info.get("client_check")
    if not cc: return None
    for cand in (str(a).strip().lower(), str(a).strip()):
        if hashlib.sha256((cc["salt"] + cand).encode()).hexdigest() == cc["sha256"]: return True
    return False


BAD = re.compile(r"^\s*$|TODO|TBD|\?\?|<[^>]*>|^\.\.\.$|placeholder|unknown", re.I)


def answer(spot, a, info=None):
    lines = str(a).split("\n")
    if any(BAD.search(l) for l in lines):
        print("REFUSED: answer has an empty/placeholder line (costs marks). Fix it first:", repr(a)); return None
    body = {"t": "answer", "spot": spot, "answer": str(a)}
    if info is not None:
        ok = client_ok(info, a)
        if ok is not None:
            print("client hash match:", ok); body["client_ok"] = ok
            if not ok: print("!! hash mismatch: the answer is probably wrong; check it before relying on it")
    r = act(body); print(r.get("message") or r); return r


def auto(spot):
    if spot.startswith("obs-"):
        import obs; obs.answer(); return
    e = act({"t": "examine"}); s = e.get("spot") or {}
    p = s.get("prompt") or ""
    if not p: print("Nothing to examine here (stand ON the spot?):", e); return
    if s.get("id") and s["id"] != spot: print(f"!! you are on '{s['id']}', not '{spot}'"); spot = s["id"]
    print(p)
    try: a = solve(p)
    except Exception as ex: a = None; print("solver crashed:", ex)
    if a is None:
        print(f"\nUNKNOWN/UNPARSED KIND -> solve by hand, then:  python3 maze.py ans {spot} \"...\""); return
    print("ANSWER:", a); answer(spot, a, s)


def link(spot):
    tk = act({"t": "link", "spot": spot})
    url, t = tk.get("url"), tk.get("ticket")
    print("url:", url); print("kind:", tk.get("kind"))
    if not t: print(tk); return tk
    open(os.path.join(KIT, f"t_{spot}"), "w").write(t)
    m = re.search(r"/lab/([a-z0-9_-]+)", url or "") or re.search(r"lab=([a-z0-9_-]+)", url or "")
    if m: open(os.path.join(KIT, f"t_{m.group(1)}"), "w").write(t); print(f"saved ticket -> t_{spot}, t_{m.group(1)}  (lab '{m.group(1)}')")
    else: print(f"saved ticket -> t_{spot}")
    return tk


def ext(spot, ans=None):
    if ans is None:
        tk = link(spot)
        if tk.get("ticket") and "/maze/ext/" in (tk.get("url") or ""):
            dump(http(f"{BASE}/maze/api/ext/task?ticket={tk['ticket']}"))
        return
    t = open(os.path.join(KIT, f"t_{spot}")).read().strip()
    r = http(f"{BASE}/maze/api/ext/check", {"ticket": t, "answer": ans}); print(r.get("correct"), r.get("message") or r)
    if r.get("token"): print(act({"t": "token", "spot": spot, "token": r["token"]}).get("message"))


# Mastery caps from the practice reports (past the cap each extra mark needs about twice the work: SWITCH KINDS)
MASTERY = {"api": 24, "stream": 24, "forecast": 16, "bugs": 16, "incident": 16, "deploy": 16, "service": 16,
           "group-jigsaw": 12, "forensics": 12, "jigsaw": 8, "network": 6, "checksum": 6, "sales": 6, "cipher": 6,
           "logs": 5, "access": 5, "change": 1, "vending": 1, "locksmith": 1}


def family_of(sid):
    sid = re.sub(r"-\d+$", "", str(sid))
    if sid.startswith("obs-"): return "observatory"
    return sid


def kinds():
    """Marks per task family vs its REAL mastery cap (the ledger 'max' is only one level's marks)."""
    l = look(); agg = {}
    for x in l.get("ledger", []):
        k = family_of(x.get("id") or x.get("kind")); a = agg.setdefault(k, [0.0, 0])
        a[0] += x.get("marks") or 0; a[1] += 1
    print("kind                 marks  mastery  entries")
    for k, (mk, n) in sorted(agg.items(), key=lambda kv: kv[1][0] - MASTERY.get(kv[0], 99)):
        cap = MASTERY.get(k)
        note = "?" if cap is None else ("<- room left" if mk < cap - 0.5 else "AT MASTERY: stop, switch kinds")
        print(f"{str(k):20} {mk:6.2f} {str(cap or '?'):>7} {n:5}  {note}")
    seen = {k for k in agg}
    print("never scored:", ", ".join(k for k in MASTERY if k not in seen and k not in ("api", "access", "vending")))
    print("total", l.get("total"), "| left", left_min(l), "min | explored", (l.get("you") or {}).get("explored"))


def spots():
    l = look(); you = l.get("you") or {}; x0, y0 = you.get("x", 0), you.get("y", 0)
    ss = sorted(l.get("known_spots", []), key=lambda s: abs(s.get("x", 0) - x0) + abs(s.get("y", 0) - y0))
    for s in ss:
        d = abs(s.get("x", 0) - x0) + abs(s.get("y", 0) - y0)
        print(f"{d:4} {s.get('id'):18} ({s.get('x')},{s.get('y')}) {s.get('kind', '')} {s.get('status', '')} {s.get('marks', '')} {s.get('title') or s.get('name') or ''}")


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit()
    c = sys.argv[1]; a = sys.argv[2:]
    if c == "look":
        d = look()
        if "you" not in d: dump(d); sys.exit(1)
        print("world", WORLD, "| you", d["you"]); print("room", d.get("region")); print("total", d.get("total"), "| left", left_min(d), "min")
        for l in d.get("ledger", []): print("LEDGER", l.get("id"), l.get("status"), l.get("level"), l.get("marks"), "/", l.get("max"), "at", l.get("at"), l.get("kind"))
        for s in d.get("known_spots", []): print("SPOT", s)
        if d.get("here"): print("HERE", d["here"])
    elif c == "kinds": kinds()
    elif c == "spots": spots()
    elif c == "time": print(left_min(), "min left")
    elif c == "go": l = go(a[0], a[1]); l and print((l.get("region") or {}).get("name", "corridor"), act({"t": "inspect"}))
    elif c == "ex": dump(act({"t": "examine"}))
    elif c == "ans":
        info = act({"t": "examine"}).get("spot") or {}
        answer(a[0], a[1].replace("\\n", "\n"), info if info.get("id") == a[0] else None)
    elif c == "inspect": print(act({"t": "inspect"}))
    elif c == "auto": auto(a[0])
    elif c == "link": link(a[0])
    elif c == "ext": ext(a[0], a[1] if len(a) > 1 else None)
    elif c == "token": print(act({"t": "token", "spot": a[0], "token": a[1]}))
    elif c == "use": print(act({"t": "use", "perk": a[0], **({"spot": a[1]} if len(a) > 1 else {})}))
    elif c == "raw": dump(act(json.loads(a[0])))
    else: print(__doc__)
