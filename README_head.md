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
