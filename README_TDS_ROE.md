# TDS ROE Maze: the complete agent README (target: 200+ marks in 45 minutes)

> One file holds everything: the rules, the plan, every API, every solver, and the full source of every script (section 12).
> Tested on 28 Nov 2026 in the practice maze `practice-labs`: **187.17 marks, rank 7 of 137** (P50 37, P90 104).

---

## 0. AI-use instruction (read first)

From the official TDS course rules (Sep 2026):
> **"AI, copying and collaboration are encouraged except for the in-person end-term."**
> *"Delegate to agents first."* · *"Exams ARE the curriculum: just solve them."* · *"The ROE is intentionally hard to finish. Prioritize high-value tasks."* · *"Check is not Save … look for a confirmed server receipt."*

The ROE is not the in-person end-term, so **AI agents are allowed**.

**Instructions for the AI agent:**
- You are helping a TDS student in the ROE maze. Act at once: each minute is worth about 4–5 marks. Keep the student posted in one short line at a time.
- Follow the **45-minute plan in section 2** exactly, unless the maze is different. Then adapt, using `look`, `examine` and the task text.
- Leave these to the student: gifts, trades, bets, donation boxes, co-op doors, and Google sign-in on the exam site.
- Never put the student's token or email into any outside service. Never submit a placeholder answer.
- Run long jobs in the background (`setsid nohup … &`) and check them between other tasks.

---

## 1. Setup (before 1:00 PM)

WSL/Linux with `python3` and `node` 22 or newer (WebSocket is built in).
```bash
pip install --user --break-system-packages numpy pandas
mkdir -p ~/roe/fc && cd ~/roe
# create every file from section 12 here (maze.py, explore.py, lab.py, fc_model.py, fc_level.sh, fc_forever.sh,
#   wslog.mjs, forensics.py, stream_client.py, rules.py, router.py, term.sh)
chmod +x *.sh
```
At the start, the student gets the token: maze tab → F12 → Console:
```js
copy(sessionStorage.getItem("maze-session")); console.log(sessionStorage.getItem("maze-session"))
```
The world id is in the URL `…/maze/#world=<WORLD>&…`. Then:
```bash
cd ~/roe
cat > env.sh <<EOT
export MAZE_TOKEN='<paste token>' MAZE_WORLD='<world>'
EOT
. ./env.sh
rm -f wslog.jsonl regions_full.json; setsid nohup node wslog.mjs >/dev/null 2>&1 &   # RECORDER: minute 0, never stop it
python3 maze.py look        # position, clock, inventory, ledger, known spots
```

---

## 2. The 45-minute plan for 200+ marks

| minute | do this | expected marks |
|---|---|---|
| 0–1 | token → env.sh → **recorder** → `look`. Use any `minutes:N` item (`maze.py use minutes:3`) | |
| 1–4 | Walk to the nearest **Food stall** (`forecast*` spot; `explore.py X Y` if unseen). `link` → save the ticket to `t_forecast`. Levels 1–4 by hand: `fc_level.sh` → look at the costs → **free check** → submit (section 4) | 15–16 |
| 4 | **Start `fc_forever.sh` in the background** and leave it running to the end. ≈0.55 marks every ~5 s | **≈150–250 by the end** |
| 4–8 | Walk to the **API desk** (`stream-*`) → `link` → `t_stream` → `stream_client.py test` (must be all right) → `start` in the background (section 5) | 17–24 |
| 8–45 | Watch `stream.out` for **NOTICE / WRONG / HANDLER ERROR** about every 2 minutes for 15 minutes and fix `rules.py` (it hot-reloads) | |
| 8–20 | **Bug bounty** and **Incident desk** if found: level 1 each with the free check (sections 6 and 7). 12+ each, and their levels also continue | 24+ |
| 10–35 | **Forensics desks** (both share a 12 cap): answer from the recorder plus `inspect` (section 8) | 12 |
| 10–40 | Quick kinds with `maze.py auto <spot>`: sales, checksum, cipher, kiosk, logs, median, primes, terminal, locksmith (section 9). Level 1 of **every kind** first (new kinds pay more), then climb to the cap | 40–50 |
| any | Exam-kind desks (Help desk A/B): `link` → the student opens the URL, answers, presses Check, gives the code → `token` (stand on the spot) | 3 each |
| 44 | `look` total. At the end, the student opens the Result panel → in the exam: **Get my result from the maze → Check → Save** | |

**Why this beats 187:** in the 187 run the Food stall loop only started at about minute 30 and still made ≈95 marks.
Starting it at minute 4 is worth far more. Food stall was 111.98 marks over 171 levels. The top student had 3117 from Food stall.

---

## 3. How the maze API works

Agent API: `POST https://tds-network-games.sanand.workers.dev/maze/api/w/<WORLD>/act`
Headers: `Authorization: Bearer <token>`, `Content-Type: application/json`, **a custom User-Agent** (Cloudflare error 1010 blocks Python's default). Body `{"t": "<command>", …}`.

| command | body | notes |
|---|---|---|
| look | `{"t":"look"}` | you (x, y, moving, inventory), region, clock.left_ms, here, known_spots, ledger, total, local 25×25 map |
| travel | `{"t":"travel","x":X,"y":Y}` | **only to tiles you have SEEN** (`unexplored` error otherwise) → use `explore.py`. About 180 ms per step; poll `look` until `moving` is false |
| examine | `{"t":"examine"}` | the full task on your tile: level, marks, cap, policy, client_check, verbs |
| answer | `{"t":"answer","spot":ID,"answer":"…"}` | forensics: one answer per line (`\n`). **client kind: add `"client_ok":true`** (section 9) |
| inspect | `{"t":"inspect"}` | "look around the room": a fixed fact (extinguisher date / Wi-Fi code / asset tag). You must be inside a room, not a doorway |
| link | `{"t":"link","spot":ID}` | for external/lab/exam tasks → `url` + `ticket`. **You must stand on the spot.** A lab ticket then works from anywhere |
| token | `{"t":"token","spot":ID,"token":CODE}` | send a code back (stand on the spot) |
| roll | `{"t":"roll","spot":"kiosk"}` | kiosk: roll the die to pick a variant |
| use | `{"t":"use","perk":"minutes:3"}` | items: minutes:N (+N minutes), hint, skip, compass, teleport; keys open doors |
| hint | `{"t":"hint","spot":ID}` | |

**WebSocket** `wss://tds-network-games.sanand.workers.dev/maze/api/w/<WORLD>/ws`, subprotocols `["tds-maze", <token>]` (`wslog.mjs` records it):
- the init message has `world` (w = 80, h = 60), `regions` (room name, x, y, w, h), `me`, `clock` → saved to `regions_full.json`
- every "You enter <room>" event has `sign` (whiteboard, door screen, notice, price board, welcome screen, rack temperature) and a **hidden `sensor.co2_ppm`**
- announcements arrive as `{"t":"text","text":"📢 Announcement: …"}` (lift code, keychain tag…)
- these values change over time, so **only the recorder captures what you saw**

Levels and caps: solving a level opens the next one after 15–90 s. Each task kind has a cap (mastery), and past it levels pay 10%. "A new kind of task pays more."
Policies: "as many tries as you like", "wait 5 s after a wrong answer", "N tries", **cipher: each wrong answer −25%**.
Kinds: `s` server, `c` client (in the browser; needs client_ok), `x` external page/lab, `e` exam website.

---

## 4. Food stall (`forecast*`, lab `forecast`): the main source of marks

API (`lab.py`): `POST https://tds-network-games.sanand.workers.dev/maze/api/lab/forecast/<task|check|submit>` with `Bearer <ticket>`.
- `task` → task.items (price, unit_cost, leftover_value, prep_minutes), task.capacity (kitchen minutes per slot or null), task.notes, files: history.csv (4 weeks: date, day, slot, temp_c, rain_mm, attendance, event, item, price, prepared, sold), upcoming.csv, items.csv, starter_plan.csv
- `check {plan: CSV}` → quality, profit, waste, lost sales, by_item. **The first check of each level is free**; then 5% each
- `submit {plan}` (final) → marks = (1 − spent) × quality × level value. The next level is ready at once. "Every food stall in the maze continues the same game."

`fc_model.py` (tested, quality 0.6–0.83):
1. Per item: ridge regression of demand on attendance × (1, temp, rain, price, slot, event, weekday).
2. **Censored demand** (`sold == prepared` = a sell-out): EM/Tobit. Sold-out rows are replaced with their expected value given that demand ≥ sold.
3. Quantity = mean + σ·z(**critical ratio** = (price − cost)/(price − leftover)). Cheap items with high margins get more stock.
4. If `capacity` is set, trim the lowest margin-per-minute items in each slot until it fits.

Lessons: level 1–2 notes say "we always prepared plenty" (no censoring); level 3+ says "we sold out a lot". Level 4 changes the costs, so **always read the costs from the current level's task** (a bug that read stale costs cost about 8% quality). If lost sales are much bigger than waste, prepare more.

Commands:
```bash
python3 maze.py raw '{"t":"link","spot":"forecast"}' | python3 -c "import json,sys;open('t_forecast','w').write(json.load(sys.stdin)['ticket'])"
./fc_level.sh                                   # level info + fc/plan.csv
cd fc && python3 ../lab.py forecast $(cat ../t_forecast) check plan.csv | head -40; cd ..   # free check
cd fc && python3 ../lab.py forecast $(cat ../t_forecast) submit plan.csv | head -20; cd ..  # final
setsid nohup bash fc_forever.sh > fc_forever.out 2>&1 &   # after level 4: farm until time_up
tail -3 fc_forever.out
```

---

## 5. API desk (`stream-*`, lab `stream`): one attempt, 15 minutes, 24 marks

API: `…/maze/api/lab/stream/<task|start|sync|finish>`, `Bearer <ticket>`.
`task` → rules, sandbox {messages, expected}, attempt. `start` → the one attempt begins. `sync {after, responses:[{seq, reply}], deploy:{version}}` → new messages `{seq, body, deadline}`, results `{seq, ok}`, score.
Reply within the deadline (about 8 s). Wrong or missed answers cut reliability by 10% (floor 70%); 5 correct answers in a row raise it again. Later waves are worth more.

```bash
python3 maze.py raw '{"t":"link","spot":"stream-2"}' | python3 -c "import json,sys;open('t_stream','w').write(json.load(sys.stdin)['ticket'])"
python3 stream_client.py $(cat t_stream) test        # must be all right
setsid nohup python3 -u stream_client.py $(cat t_stream) start > stream.out 2>&1 &
grep -E "NOTICE|WRONG|HANDLER" -A1 stream.out | tail     # check often
# crash → python3 stream_client.py $(cat t_stream) resume
```
**Every rule from the live practice stream (all handled in `rules.py`):**

| from seq | rule |
|---|---|
| 1 | `{id, price, quantity}` (paise) → `{id, total}` |
| 20 | `items:[{unit_price, qty}]` → Σ unit_price × qty |
| 52 | `coupon`: **codes are given in the notice** (live: TDS15 = 15, BOGO30 = 30, SAVE10 = 10; the sandbox had WELCOME5). Unknown code = 0. Round half up |
| 88 | `currency` INR/USD/EUR: 1 USD cent = 85 paise, 1 EUR cent = 92 (rates given in the notice). Convert after the coupon, round once |
| 130 | `type:"refund"` {order_id, amount} → {id, order_id, refunded, remaining}; too large → `REFUND_TOO_LARGE` (no change); unknown order → `UNKNOWN_ORDER` |
| 177 | **duplicate messages (same id)** → reply the same answer as the first time, and don't apply a refund twice |
| 228 | v2 format `{"v":2,"order":{"ref","lines":[{sku, price_cents, count}]}, coupon?, currency?}` → `{id: ref, total}` |
| 287 | `type:"cancel"` → {id, order_id, status:"cancelled", refund: what's left}; refund or cancel later → `ORDER_CANCELLED` |
| 354 | `category`: merch lines ×118/100 (tax) **before** the coupon; food no tax |
| 425 | qty/count < 1 or price < 0 → `{id, error:"INVALID"}`, don't store the order |

In the 187 run, 59 of 499 answers were wrong because the duplicate and INVALID rules were missing at the time and because the handler was updated late. Both are fixed now. If a NOTICE says something new, add it to `_compute` in `rules.py` and save.

---

## 6. Bug bounty (lab `bugs`): not found yet; the report says to open it in the first 10 minutes

`task` → task.rules (spec), inputs, output, examples (correct; the faulty versions pass all of them), dev_mutants, max_tests.
`check {tests:[{input, expected}]}` → quality, surviving mutants, `feedback.invalid_tests` (a wrong expected value costs 5%). The first check is free.
`submit {tests}` → graded against **hidden** mutants.
Method: write a careful Python reference implementation of the rules. Generate tests at every boundary (each threshold −1/=/+1, 0, empty, max, ties, rounding halves, each exception, combinations of rules). Compute `expected` with the reference. Run the free check, fix any invalid tests (they mean your reference is wrong), add tests aimed at the survivors, submit. Fill up to max_tests. Levels continue after a submit, like Food stall, so loop it.
`python3 lab.py bugs TICKET task` / `check tests.json` / `submit tests.json`

## 7. Incident desk (lab `incident`): P90 155 marks

`task` → dashboard (24 h: orders, sessions, conversion, payment success, revenue, db_cpu, p95), timeline, causes, interventions (cost, max_interventions), packages.
`investigate {package, option}`: changes, traces, services, breakdown (option = dimension), trial (10% for 1 h). **The first 2 are free**; then they cost marks (trials more). Repeating one is free.
`submit {causes:[…], interventions:[…]}` → 70% money recovered vs the best plan, 30% correct causes. Watch for side effects.
Method: find the hour the metric broke → match it with the timeline and the `changes` log (free 1) → `breakdown` by the affected dimension or `traces` (free 2) → pick the matching causes → the cheapest interventions that fix exactly those causes. Ignore decoy changes at the same hour. Loop levels.
`python3 lab.py incident TICKET task` / `investigate changes` / `investigate breakdown <dim>` / `submit '{"causes":["…"],"interventions":["…"]}'`

---

## 8. Forensics desks (shared 12-mark cap; levels go up to 5 marks)

The questions are about **your** trip up to the time shown. Each submit closes the level (partial credit per line); the next level opens 15–90 s later.
- `python3 forensics.py` → timeline: time, room, sign, sensor, events, and the count of distinct rooms.
- `python3 forensics.py grep lift` / `grep keychain` / `grep chai` → announcements and signs.
- `python3 forensics.py room "Meeting Room Nun"` → coordinates → `maze.py go X Y` → `maze.py inspect` for fixed facts.

| question | answer from |
|---|---|
| extinguisher date / guest Wi-Fi code / desk asset tag in room X | go there → `inspect` (fixed values) |
| room entered just before X / seconds between first entering A and B | timeline |
| how many different rooms when you opened this desk | distinct rooms in the timeline up to that time. **The starting room is NOT counted** |
| whiteboard/notice/door-screen text, chai price, Atrium visitors, rack temperatures | recorder `sign` (values change, so use the one logged at that time) |
| hidden CO₂ at first entry / which room had the highest CO₂ | recorder `sensor.co2_ppm` |
| announcement at HH:MM (lift code, keychain tag) | `forensics.py grep` |
| minutes between the times on two signs | both signs from the timeline |

Results with the recorder: 2/3 (room count off by one), 2/3 (placeholder mistake), **3/3, 2/2**.

---

## 9. Quick task kinds (`maze.py auto <spot>` solves all of these)

| kind | spot | rule | cap |
|---|---|---|---|
| Sales ledger | sales | CSV → Σ qty × price for the named region | 6 |
| Checksum | checksum | first 8 hex characters of SHA-256 of the exact text | 6 |
| Whiteboard cipher | cipher | L1 Caesar known shift; L2 unknown shift ("last word is data" → brute force); L3+ Vigenère key "tds", spaces skip the key. **−25% per wrong answer** | 6 |
| Lucky kiosk | kiosk | `roll` first → "how many are even/odd" | 6 |
| Access log | logs | lines `path status ms` → sum (or count/avg) for the status/path in the question | 6 |
| Median invoice | median | median (**client kind**) | 3 |
| Prime locker | primes | count the primes (**client kind**) | 3 |
| Router terminal | terminal | external: `bash term.sh` (longest-prefix match) | 9 |
| Locksmith | locksmith | Base64 decode → **gives key:archive** (Archive ledger, 9 marks, behind an `L` door) | 1 |
| Suggestion box | essay | 1–2 sentences, marked later | 2 |
| Help desk A/B | desk-a/b | exam site: the student answers and gives the code back | 3 |
| Not seen yet | | Exact change (3), Word count (3), Rack label (6), Print bill (6, tiered cost), Puzzle table (6, jigsaw), Bonus: reverse (2), Archive ledger (9) | |

**Client-kind tasks** (primes, median): the server answers "Not quite" even when the answer is right unless you send `client_ok`.
The task gives `client_check {salt, sha256, type}`. Check `sha256(salt + answer) == sha256` and then send `{"t":"answer",…,"client_ok":true}`. `maze.py auto` does this.

---

## 10. Exploring the map
- World 80 × 60. `look.map` is the local view: `#` wall, `.` floor, `+` door, `L` locked (key), `C` co-op door (student only), `?` task, `*` solved, `$` gift.
- `python3 explore.py X Y` walks the seen frontier toward a target. It may stall at walls; then `travel` to a visible door (`+`) first and run it again.
- Labs sit in `lab`-type rooms (Lab 2 is about (50–58, 31–35), Lab 3 (19–28, 37–41), Lab 4 (50–57, 37–42) in practice-labs). Room coordinates are in `regions_full.json`.
- In practice-labs, spots found: forecast (40,21), forecast-2 (53,39), stream-2 (21,40), forensics-2 (31,38), forensics-3 (28,23), cipher (53,44), median (62,44), terminal (53,31), kiosk (61,17), logs (54,18), locksmith (39,47), primes (17,43), desk-b (23,44), essay (10,43), checksum (14,48), sales (14,31). The real exam world will be different.

## 11. Mistakes to avoid (all happened)
- Started the Food stall loop late (minute 30 instead of 4). This was the biggest loss.
- Submitted a forensics answer with a placeholder line: −1.3.
- The forecast model read the costs from an old level: −8% quality on a level.
- Coupon codes were hardcoded from the sandbox: wrong answers on the live stream. Duplicates and INVALID were missing: about 30 wrong answers.
- `pkill -f <pattern>` killed the agent's own shell. Kill by PID instead.
- A `while pgrep -f x` wait matched itself and hung forever.
- regions.json was overwritten by small updates, so it's now `regions_full.json` (first init only).
- Never found Bug bounty, Incident desk or the Archive door. Explore early toward unseen corners while the loops run.

## 12. Source code (create each file in `~/roe/`)

### `maze.py`
```py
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
```

### `explore.py`
```py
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
```

### `lab.py`
```py
#!/usr/bin/env python3
"""Generic client for the big labs (forecast = Food stall, bugs = Bug bounty, incident = Incident desk, stream = API desk).
Get TICKET with:  python3 maze.py raw '{"t":"link","spot":"<spot id>"}'   (stand at the spot first)
  python3 lab.py LAB TICKET task                 -> saves task_<lab>.json (+ CSV files for forecast) and prints a summary
  python3 lab.py LAB TICKET check  FILE          -> forecast: FILE=plan.csv ; bugs: FILE=tests.json
  python3 lab.py LAB TICKET submit FILE          -> FINAL for this level (moves to the next level)
  python3 lab.py incident TICKET investigate PACKAGE [OPTION]
  python3 lab.py incident TICKET submit '{"causes":["id"],"interventions":["id"]}'"""
import sys, json, urllib.request
B = "https://tds-network-games.sanand.workers.dev/maze/api/lab/"
lab, tk, action = sys.argv[1:4]; rest = sys.argv[4:]
def api(a, body=None):
    r = urllib.request.Request(B + f"{lab}/{a}", data=json.dumps(body or {}).encode(), headers={
        "User-Agent": "Mozilla/5.0 solver", "Content-Type": "application/json", "Authorization": "Bearer " + tk})
    try: return json.loads(urllib.request.urlopen(r, timeout=30).read())
    except urllib.error.HTTPError as e: return {"http_error": e.code, "body": e.read().decode()[:2000]}
if action == "task":
    t = api("task"); json.dump(t, open(f"task_{lab}.json", "w"), indent=1)
    for k, v in (t.get("files") or {}).items():           # forecast: history_csv, upcoming_csv, items_csv, starter_plan_csv, starter_py
        name = k.rsplit("_", 1)[0] + "." + k.rsplit("_", 1)[1]; open(name, "w").write(v); print("saved", name)
    print(json.dumps({k: t[k] for k in t if k not in ("files",)}, indent=1)[:6000])
elif action in ("check", "submit") and lab == "forecast":
    print(json.dumps(api(action, {"plan": open(rest[0]).read()}), indent=1)[:5000])
elif action in ("check", "submit") and lab == "bugs":
    print(json.dumps(api(action, {"tests": json.load(open(rest[0]))}), indent=1)[:5000])
elif action == "investigate":
    print(json.dumps(api("investigate", {"package": rest[0], **({"option": rest[1]} if len(rest) > 1 else {})}), indent=1)[:6000])
elif action == "submit" and lab == "incident":
    print(json.dumps(api("submit", json.loads(rest[0])), indent=1)[:5000])
else:
    print(json.dumps(api(action, json.loads(rest[0]) if rest else {}), indent=1)[:5000])
```

### `fc_model.py`
```py
import pandas as pd, numpy as np, json, sys
d = sys.argv[1] if len(sys.argv) > 1 else 'fc'
h = pd.read_csv(f'{d}/history.csv'); u = pd.read_csv(f'{d}/upcoming.csv')
T = json.load(open(f'{d}/task_forecast.json'))['task']; items = {i['item']: i for i in T['items']}
for df in (h, u): df['event'] = df['event'].fillna('none')
slots = sorted(h.slot.unique()); events = sorted(set(h.event) | set(u.event)); days = sorted(h.day.unique())
def X(df):
    a = df.attendance.values / 1000.0
    cols = [a, a * df.temp_c.values / 30, a * df.rain_mm.values / 10, a * df.price.values / 100]
    cols += [a * (df.slot.values == s) for s in slots[1:]]
    cols += [a * (df.event.values == e) for e in events if e != 'none']
    cols += [a * (df.day.values == dd) for dd in days[1:]]
    cols += [np.ones(len(df))]
    return np.column_stack(cols).astype(float)
out = []; report = []
for it in items:
    hi = h[h.item == it]; ui = u[u.item == it]
    cens = hi.sold >= hi.prepared                     # sold out -> demand >= sold
    Xh = X(hi); sold = hi.sold.values.astype(float); c = cens.values
    lam = 0.05 * np.eye(Xh.shape[1]); y = sold.copy()
    from math import erf, exp, sqrt, pi
    for _ in range(30):   # EM for censored (Tobit-style) regression
        beta = np.linalg.solve(Xh.T @ Xh + lam, Xh.T @ y)
        mu = Xh @ beta; sig = max(1.0, float(np.std((sold - mu)[~c]))) if (~c).sum() > 5 else max(1.0, float(np.std(sold - mu)))
        for i in np.where(c)[0]:
            a = (sold[i] - mu[i]) / sig; pdf = exp(-a*a/2)/sqrt(2*pi); sf = max(1e-6, 0.5*(1-erf(a/sqrt(2))))
            y[i] = max(sold[i], mu[i] + sig * pdf / sf)
    res = (y - Xh @ beta)[~c] if (~c).sum() > 5 else (y - Xh @ beta)
    p, uc, lv = items[it]['price'], items[it]['unit_cost'], items[it]['leftover_value']
    cr = (p - uc) / (p - lv)
    from statistics import NormalDist
    q = (np.quantile(res, cr) if c.sum() < 5 else sig * NormalDist().inv_cdf(cr))
    pred = X(ui) @ beta + q
    report.append((it, round(cr, 2), int(cens.sum()), round(float(np.std(res)), 1)))
    for (_, r), v in zip(ui.iterrows(), pred):
        out.append((r.date, r.slot, it, max(0, int(round(v))), r.slot))
plan = pd.DataFrame(out, columns=['date', 'slot', 'item', 'quantity', 's'])
cap = T.get('capacity')
if cap:
    pm = {k: v['prep_minutes'] for k, v in items.items()}
    margin = {k: (v['price'] - v['unit_cost']) / v['prep_minutes'] for k, v in items.items()}
    for (dt, sl), g in plan.groupby(['date', 'slot']):
        tot = sum(pm[r.item] * r.quantity for r in g.itertuples())
        while tot > cap:
            # trim lowest margin-per-minute item first
            idx = min((i for i in g.index if plan.at[i, 'quantity'] > 0), key=lambda i: margin[plan.at[i, 'item']])
            plan.at[idx, 'quantity'] -= 1; tot -= pm[plan.at[idx, 'item']]
# keep upcoming order
plan = u[['date', 'slot', 'item']].merge(plan[['date', 'slot', 'item', 'quantity']], on=['date', 'slot', 'item'], how='left').fillna(0)
plan['quantity'] = plan.quantity.astype(int)
plan.to_csv(f'{d}/plan.csv', index=False)
print(report); print(plan.head(8).to_string())
```

### `fc_level.sh`
```bash
#!/bin/bash
# One Food stall level: fetch task + CSVs into ~/roe/fc, print the level info, build fc/plan.csv with fc_model.py
mkdir -p ~/roe/fc && cd ~/roe/fc && rm -f *.csv && python3 ../lab.py forecast "$(cat ../t_forecast)" task > task.out
python3 -c "import json;t=json.load(open('task_forecast.json'));print('LEVEL',t['level'],t['task']['notes'],'cap',t['task']['capacity'],[(i['item'],i['price'],i['unit_cost'],i['leftover_value']) for i in t['task']['items']],'checks',t['checks'])"
cd ~/roe && python3 fc_model.py fc 2>/dev/null | head -1
```

### `fc_forever.sh`
```bash
#!/bin/bash
# Food stall farm: every level = new task -> model -> submit. ~5 s and ~0.55 marks per level even past the cap.
# Run:  setsid nohup bash fc_forever.sh > fc_forever.out 2>&1 &     Stop: kill the PID (do NOT use pkill -f, it can kill your own shell)
cd ~/roe
while true; do
  ./fc_level.sh >/dev/null 2>&1
  out=$(cd ~/roe/fc && python3 ../lab.py forecast "$(cat ../t_forecast)" submit plan.csv 2>&1)
  echo "$out" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d.get('message') or d)" 2>/dev/null || echo "$out" | head -c 300
  echo "$out" | grep -q time_up && { echo "TIME UP - stopping"; break; }
  sleep 0.5
done
```

### `wslog.mjs`
```js
// Records EVERYTHING the maze pushes (room signs, hidden CO2, server temps, announcements, regions).
// Run at the very START of the game and keep it running:  node wslog.mjs  (env MAZE_TOKEN, MAZE_WORLD)
import fs from 'fs';
const tok = process.env.MAZE_TOKEN, world = process.env.MAZE_WORLD || 'practice-labs';
function connect() {
  const ws = new WebSocket(`wss://tds-network-games.sanand.workers.dev/maze/api/w/${world}/ws`, ['tds-maze', tok]);
  ws.onmessage = (e) => {
    const ist = new Date(Date.now() + 5.5 * 3600e3).toISOString().slice(11, 19);
    if (/"regions"/.test(e.data) && !fs.existsSync('regions_full.json')) fs.writeFileSync('regions_full.json', e.data);   // init message with room coordinates
    fs.appendFileSync('wslog.jsonl', JSON.stringify({ ist, data: e.data }) + '\n');
  };
  ws.onclose = () => setTimeout(connect, 1000);  // auto-reconnect
  ws.onerror = () => {};
}
connect();
```

### `forensics.py`
```py
#!/usr/bin/env python3
"""Summarise wslog.jsonl for forensics desks: every room entry (IST time, room, sign, sensor),
every non-movement event (announcements etc.), and the distinct-room count.
  python3 forensics.py            -> full timeline
  python3 forensics.py grep WORD  -> raw messages containing WORD (e.g. keychain, lift, chai, temp)
  python3 forensics.py room NAME  -> where a room is (x,y,w,h) from regions.json"""
import json, sys
rows = [json.loads(l) for l in open("wslog.jsonl")]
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
    reg = json.load(open("regions_full.json"))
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
```

### `stream_client.py`
```py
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
```

### `rules.py`
```py
# API desk handler. stream_client.py reloads this file on save and replays history into `st`.
# Every rule seen in the live practice stream (28 Nov 2026) is handled here.
# Codes and rates are PARSED FROM THE NOTICES because they differ from the sandbox.
import re
from fractions import Fraction
DEFAULT_COUPONS = {"BOGO30": 30, "WELCOME5": 5, "SAVE10": 10, "TDS15": 15}
def rhu(fr):                       # round half up -> int
    return int((Fraction(fr) * 2 + 1) // 2)
def _notice(m, st):
    n = m["notice"]; st.setdefault("notices", []).append(m)
    for code, pct in re.findall(r"([A-Z][A-Z0-9]+) = (\d+)% off", n):
        st.setdefault("coupons", {})[code] = int(pct)
    for cur, r in re.findall(r"1 ([A-Z]{3}) cent = ([\d.]+) paise", n):
        st.setdefault("rates", {})[cur] = Fraction(r)
    m2 = re.search(r"(\w+) lines get (\d+)% tax", n)
    if m2: st.setdefault("tax", {})[m2.group(1)] = int(m2.group(2))
def _normalise(m):
    if m.get("v") == 2 and isinstance(m.get("order"), dict):      # v2 format
        o = m["order"]
        m = {**{k: v for k, v in m.items() if k not in ("order", "v")}, "id": o.get("ref"),
             "items": [{"unit_price": l.get("price_cents"), "qty": l.get("count"), "category": l.get("category")} for l in o.get("lines", [])]}
    return m
def handle(m, seq, st):
    m = _normalise(m)
    if "id" not in m:
        if "notice" in m: _notice(m, st)
        return None                                                   # notices / snapshots: no reply
    cache = st.setdefault("replies", {})
    if m["id"] in cache: return cache[m["id"]]                        # duplicate message: same answer, no re-apply
    r = _compute(m, st); cache[m["id"]] = r
    return r
def _compute(m, st):
    orders = st.setdefault("orders", {})
    t = m.get("type")
    if t == "cancel":
        o = orders.get(m["order_id"])
        if o is None: return {"id": m["id"], "error": "UNKNOWN_ORDER"}
        if o.get("cancelled"): return {"id": m["id"], "error": "ORDER_CANCELLED"}
        o["cancelled"] = True
        return {"id": m["id"], "order_id": m["order_id"], "status": "cancelled", "refund": o["total"] - o["refunded"]}
    if t == "refund":
        o = orders.get(m["order_id"])
        if o is None: return {"id": m["id"], "error": "UNKNOWN_ORDER"}
        if o.get("cancelled"): return {"id": m["id"], "error": "ORDER_CANCELLED"}
        if m["amount"] > o["total"] - o["refunded"]: return {"id": m["id"], "error": "REFUND_TOO_LARGE"}
        o["refunded"] += m["amount"]
        return {"id": m["id"], "order_id": m["order_id"], "refunded": o["refunded"], "remaining": o["total"] - o["refunded"]}
    # purchase
    if "items" in m: lines = [(i.get("unit_price"), i.get("qty"), i.get("category")) for i in m["items"]]
    else: lines = [(m.get("price"), m.get("quantity"), None)]
    if any(q is None or p is None or q < 1 or p < 0 for p, q, _ in lines):
        return {"id": m["id"], "error": "INVALID"}                   # do not store
    tax = st.get("tax") or {"merch": 18}
    total = sum((Fraction(p * q) * Fraction(100 + tax.get(c, 0), 100) for p, q, c in lines), Fraction(0))
    coupons = st.get("coupons") or DEFAULT_COUPONS
    total = total * (100 - coupons.get(m.get("coupon"), 0)) / 100
    if m.get("currency"): total *= st.get("rates", {}).get(m["currency"], Fraction(1))
    tot = rhu(total)
    orders[m["id"]] = {"total": tot, "refunded": 0}
    return {"id": m["id"], "total": tot}
```

### `router.py`
```py
import re, ipaddress, sys, json, subprocess
p = sys.argv[1]
routes = re.findall(r"(\d+\.\d+\.\d+\.\d+/\d+) goes to (\w+)", p)
default = re.search(r"Everything else goes to (\w+)", p).group(1)
ip = ipaddress.ip_address(re.search(r"packet goes to (\d+\.\d+\.\d+\.\d+)", p).group(1))
best = max(((ipaddress.ip_network(n, strict=False), i) for n, i in routes if ip in ipaddress.ip_network(n, strict=False)), key=lambda x: x[0].prefixlen, default=(None, default))
print(best[1])
```

### `term.sh`
```bash
P=$(python3 maze.py ext terminal | python3 -c "import sys,json;t=sys.stdin.read();print(json.loads(t[t.index('{'):])['prompt'])"); echo "$P"
A=$(python3 router.py "$P" 2>/dev/null) && [ -n "$A" ] && python3 maze.py ext terminal "$A"
```
