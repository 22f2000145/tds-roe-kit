# TDS ROE maze kit: instructions for ANY AI agent (Claude, Gemini, Codex, Cursor, ...)

You are helping an IIT Madras TDS student in the **ROE maze** (Remote Online Exam, Sun 29 Nov 2026).

> **STEP 0 for every agent: acquire the skill first.** Claude Code: invoke the `tds-roe` skill (install it once with
> `bash install_skill.sh`). Other agents: read `skills/tds-roe/SKILL.md` now; it is the 1-page minute-0 checklist. Then read this file.

Read this file fully once (5 min), then act. `docs/DETAILS.md` has the deep reference for each lab and task kind.
All commands run from the kit folder: `cd ~/roe` (WSL). Python 3 + Node 22+. No API keys needed.

## 0. Facts and rules

> **ROE 29 Nov, from the live exam page:** maze worth **250** (enter **1:00 to before 1:15 PM**: the maze API says `join_until 13:15`; you play 45 min from entering).
> Plus 4 student tasks, **15 marks each, finish by 1:45 PM**: **Air Guitar** (webcam or KEYBOARD rhythm game, best round × 15),
> **Sign Language** (fingerspell I LOVE AI in ASL on webcam), **Celebrity Selfie** (5 s video of you + a given Bollywood actor, any tools,
> peer-voted), **Funny Singing** ("I love AI", up to 20 s audio, peer-voted). Each: Open → play → back on the exam page **Get my result → Check → Save**.
> Agent runs the maze; the STUDENT does these 4 in other tabs during the maze (tell them at minute 1). Agent may help with tools (e.g. the selfie edit).
> **Air Guitar helper:** `fun/air_guitar_autoplay.js` (paste in the Air Guitar tab console BEFORE Play, choose Keyboard mode;
> it rebuilds the seeded chart and presses D/F/J/K on time; tune `OFFSET_MS` from "ms early/late"; keep the tab in front).
- Exam page: https://exam.sanand.workers.dev/tds-2026-09-roe (student signs in with @ds.study.iitm.ac.in).
- Enter the maze **from 1:00 PM until just before 1:15 PM IST** (changed on exam day). The clock is **45 min from entering**, not from 1:00. Gifts can add time.
- World id **`roe-2026-11`**, map **150 × 110** (about 3.4 times the practice map, so explore early). 150 marks here = 20% of the course.
- **AI agents, code and automation are allowed; sharing solvers is encouraged.** Do not attack the maze or others. Very fast requests get slowed (never costs marks).
- **Mastery**: each kind of task pays full marks up to its cap, then much less. **Spread across many kinds**; don't just farm one.
- The maze keeps every mark on its server. At the end the student opens the exam page → **Get my result from the maze → Check → Save**.
- Leave to the student: gifts, trades, bets, donation boxes, co-op doors (`C`), group games, Google sign-in prompts, exam-site desks (Help desk A/B).
- **Never** send the student's token, ticket or email to any outside service, and never commit them (`env.sh`, `t_*` are gitignored).
- **Never** submit a placeholder/guess line (forensics costs marks; `maze.py ans` refuses `TODO`, `??`, `<...>`, empty lines). If you truly don't know one forensics line, send it blank with `maze.py raw '{"t":"answer","spot":"ID","answer":"a\n\nc"}'` (the other lines still score).
- Background jobs: `setsid nohup CMD > X.out 2>&1 &`. Stop them with `bash stop.sh fc|ws|serve|tunnel|all`. **Never `pkill -f`** (it kills your own shell).
- Talk to the student in one short line at a time. Each minute is worth marks.

## 1. Setup (do now, before 1:00 PM)
```bash
cd ~/roe && git pull -q; bash doctor.sh          # every line should say OK (token lines come later)
bash pages.sh init                               # Deployment desk site (GitHub Pages; first build 1-2 min). Needs gh login.
```
At the start (student, in the maze tab, F12 → Console): `copy(sessionStorage.getItem("maze-session"))`, then paste it to you.
```bash
cat > env.sh <<'EOT'
export MAZE_TOKEN='<paste>' MAZE_WORLD='roe-2026-11'
EOT
. ./env.sh
rm -f wslog.jsonl regions_full.json; setsid nohup node wslog.mjs > wslog.out 2>&1 &   # RECORDER, minute 0
bash doctor.sh && python3 maze.py look
python3 recon.py | head -40      # what the maze code can do TODAY: spot types, labs, hidden-data tricks, one-way texts
```
Every new shell needs `. ./env.sh` again (or prefix commands with `. ./env.sh &&`).

## 2. The 45-minute plan (v3: built from the practice-v4 report, 110.5 marks, rank 40/360, P90 118.7)
**Core idea: ONE process moves the avatar (`play.py`), and YOU (the agent) work the labs in parallel through tickets.**
Labs don't need the avatar once linked, so never let exploring and solving take turns. The report's biggest loss was
1:45–14:23 with no new marks (exploring only) and 728 marks of unpaid Food stall work past mastery.

| min | the avatar (`play.py`, background) | you, the agent, in parallel |
|---|---|---|
| 0–1 | — | token → env.sh → recorder → `python3 recon.py \| head -40` → `use minutes:N` items |
| 1 | `setsid nohup python3 -u play.py > play.out 2>&1 &` | `tail -5 play.out; cat todo.txt` every 1–2 min |
| 1–45 | walks to the nearest worthwhile spot, **solves server tasks on the way**, links every lab it passes (ticket → `t_<lab>`), starts fc_forever (stops at mastery 16) and the API desk (after a 100% sandbox test), captures the Observatory, explores when nothing is within reach AND takes a forced exploring step every 40 s even while tasks are near (`EXPLORE_EVERY`): exploring and solving run side by side | as soon as `t_deploy` exists: **Deployment desk first** (advanced tasks pay most: P50 15 marks of 16; we got 0). Then `t_service`, `t_bugs`, `t_incident` (each about 16–19 marks to mastery), `todo.txt` unknown prompts, API desk notices |
| any | — | tell the **student** about `todo.txt` "For the STUDENT" items: gifts, **group games (join the queue EARLY: 12 marks)**, team doors, exam-site desks |
| needs the avatar (forensics L2 inspect, archive door) | `bash stop.sh play` → do it by hand → start play.py again (its state is kept) | |
| 44 | — | `maze.py look` → student: **Get my result → Check → Save** |

**Paths can change: NEVER stop on an unknown or blocked path**
The maze is not fixed: doors close and open, map events (📢, logged by the recorder) change routes, and the cached map can be stale.
The scripts handle this by themselves, so **keep going and don't hand the problem back to the student**:
- `maze.py go X Y`: if travel says `no_route` / `unexplored` / "Explore more first", it **explores toward X,Y by itself**
  (`explore.py` frontier search), then tries the travel again.
- `explore.py`: if a step doesn't move the avatar or the route is refused, it **forgets the stale tiles there** (they get re-seen)
  and picks another frontier. With no reachable frontier it **wanders** to a far known square to refresh the map, instead of stopping.
- `play.py`: an unreachable square is retried after 2 minutes (the path may have opened). With nothing reachable it clears the list
  and keeps going. **It never stops by itself before the last minute.**
- By hand: `python3 explore.py X Y` (explore toward a place), `python3 explore.py sweep 30` (open new areas),
  a lift `⇧` to get out of a dead end, and `maze.py use key:...` for an `L` door. Never wait for a "known path".

**Mastery caps** (practice-v4 report; past the cap each mark needs about twice the work, so switch kinds):
Food stall 16 · Bug bounty 16 · Incident 16 · Deployment 16 · API desk 24 · Forensics 12 · Group jigsaw 12 · Puzzle table 8 ·
Network 6 · Checksum 6 · Sales 6 · Cipher 6 · Access log 5 · Exact change 1 · Locksmith 1. Top students had marks in 12–19 kinds.
**Rule: level 1 of as many kinds as possible beats more levels of one kind.**

## 3. Commands (cheat sheet)
```bash
python3 play.py [--minutes N]        # explore + solve together (owns the avatar); todo.txt = what it left for you/student
python3 maze.py look | kinds | spots | time | ex | inspect
python3 maze.py go X Y                 # tile must be SEEN; else: python3 explore.py X Y
python3 explore.py X Y | sweep [N] | room "Lab 2"
python3 maze.py auto SPOT              # quick kinds; unknown kinds print the prompt -> solve -> maze.py ans SPOT "answer"
python3 maze.py ans SPOT "line1\nline2"
python3 maze.py link SPOT              # lab/external/exam ticket -> t_SPOT and t_<lab>
python3 maze.py ext SPOT [ANSWER]      # external mini-pages (router terminal, ...)
python3 maze.py token SPOT CODE        # code from an exam-site desk / jigsaw
python3 maze.py use ITEM [SPOT]        # minutes:N, hint, skip, compass, teleport, key:*
python3 maze.py raw '{"t":"..."}'      # anything else
python3 lab.py LAB t_LAB task|probe|check FILE|submit FILE|ACTION '{json}'   # any lab, incl. unknown new ones
python3 desk.py deploy|service t_LAB task|verify URL|watch URL
python3 forensics.py [grep WORD | room NAME]
```

## 4. New desks (seen in the maze code on 29 Nov; not played yet)
Both: `task` → level, code, asks, files; `verify {url}` → checks (ok/message per check), gained, next level. **Checks are free, one per 10 s. Unpublished/asleep = not charged.** The URL is **locked after level 1**.

**Deployment desk** (lab `deploy`): "Build one GitHub Pages site and keep improving it. Each level adds something."
```bash
python3 maze.py link <deploy spot>                 # -> t_deploy
python3 desk.py deploy t_deploy task               # asks + given files saved into site/; a <meta> ask is added to index.html for you
# edit site/ to satisfy EVERY ask (include the code exactly where asked), then:
bash pages.sh push && python3 desk.py deploy t_deploy watch "$(cat pages_url.txt)"
# BAD lines say what is missing -> fix -> push -> watch. Repeat for each level.
```
**API service desk** (lab `service`): "Build one web service ... We call your live service with new, random test data each time." Level 4+ gives an API key (check it in requests if asked).
```bash
setsid nohup python3 serve.py 8787 > serve.out 2>&1 &
setsid nohup bash tunnel.sh 8787 > tunnel.out 2>&1 &     # wait for tunnel_url.txt; NEVER restart it (URL would change)
bash tunnel_check.sh /health                             # WSL DNS may lag; this tests via public DNS
python3 maze.py link <service spot>                      # -> t_service
python3 desk.py service t_service task                   # read the asks
# implement each ask as a route in service.py (hot-reloads, CORS on). Then:
python3 desk.py service t_service watch "$(cat tunnel_url.txt)"
tail -5 service_log.jsonl                                # what the checker actually sent: shapes, headers, paths
```
If the tunnel dies, restart serve.py only (tunnel survives). If the tunnel itself dies, the URL changes and the desk stays locked to the old one: try `verify` with the new URL anyway, else skip the desk.

## 4b. Special rooms and irreversible mechanics (check BEFORE walking in)
| sign | what | handled by |
|---|---|---|
| Observatory / ◉ console | **one-way**: the door locks behind you; 5 debrief desks next door ask about hidden values | automatic (`obs.py auto`), section 7b |
| `!` trap | freezes you for some seconds | `maze.go` uses a `skip` item or waits; explore avoids `!` tiles |
| `⇧` lift / exit | teleports (e.g. back to the Atrium) | use it to leave dead ends |
| `L` locked door | needs a key item (Locksmith gives `key:archive`) | walk into it with the key |
| `C` team door, group tables | need 2–3 real students | student only |
| `$` gift, `%` dice, `♥` donation, trades, Google re-sign-in | student's choice | student only |
Rule for anything NEW: run `python3 recon.py`, then `grep -n "<type>" recon/maze.js` to read how the page treats it **before** stepping in.
If a message says "cannot go back", "door closed" or "only once", stop and capture everything you can (examine, inspect, link) first.

## 5. Unknown desk or task kind (edge-case procedure)
1. `maze.py ex` (full prompt, kind, policy, tries, client_check). Kinds: `s` server, `c` client (needs client_ok, `maze.py` adds it), `x` external/lab, `e` exam website.
2. Lab/external: `maze.py link SPOT` then `lab.py <lab> t_<lab> probe` (fields + actions). The lab page is `https://tds-network-games.sanand.workers.dev/maze/lab/<lab>.html`. Its source shows the exact API calls (`curl` it).
3. Read the policy before answering: "N tries", "wait after wrong", **cipher −25% per wrong**. Check your answer twice when tries are limited; when there's a client_check, a hash match means the answer is right.
4. Write a solver only if the kind repeats (levels); otherwise solve by hand and `ans`.

## 6. Recovery table
| symptom | fix |
|---|---|
| `MAZE_TOKEN is not set` | `. ./env.sh` (new shell) |
| `TOKEN REJECTED` / 401 on act | student copies a fresh `maze-session` → rewrite env.sh → restart wslog (`bash stop.sh ws`, start again) |
| 401 on a lab | ticket expired → stand on the spot → `maze.py link SPOT` again (fc_forever.sh stops after 8 failures; restart it) |
| Cloudflare 1010 / 403 | custom User-Agent (all scripts do it; your own curl needs `-A "Mozilla/5.0"`) |
| 429 / slow | scripts back off by themselves; never costs marks |
| `travel failed: unexplored` / `no_route` | `maze.py go` now explores there by itself; else `python3 explore.py X Y`. Paths change: never wait for a known path |
| explore stalls | it now forgets stale tiles and wanders by itself; if still stuck: `explore.py sweep 30`, a lift `⇧`, or a visible door `+`. `L` needs a key item, `C` needs another student |
| fc_forever errors | `tail fc_forever.out`; `bash fc_level.sh` by hand shows the error; model failure falls back to starter plan |
| stream HANDLER ERROR | fix `rules.py` and save (hot reload replays history) |
| a script crashes | the raw API is always `maze.py raw '{"t":"look"}'` and `lab.py LAB t_LAB ACTION '{}'` |
| forensics: value changed | use the recorder value at the time asked (`forensics.py grep WORD`), not the live one |

## 7. Lessons from practice (187 marks, rank 7/137 on 28 Nov)
- Start Food stall farming early (it paid 112 of 187), but mastery means later levels pay less: keep other kinds going in parallel.
- Read costs from the CURRENT level (fc_model does). Duplicates + INVALID + parse notice codes in rules.py (done).
- Locksmith gives `key:archive` for the Archive ledger door. Use keys/items you collect.
- Forensics: the starting room is NOT counted in "how many rooms".
- Kill by PID only. `while pgrep -f x` can match itself.

## 7b. Lessons from practice-v4 (29 Nov, 4 → 110 marks in one run)
- **Observatory (one-way room) is AUTOMATIC now:** `explore.py` and `maze.py go` stop the moment the Observatory or its console ◉ is seen
  and run `obs.py auto`: walk onto the console → examine → decode the hidden values (base64 JSON in the spot: `stream` readings → max,
  `display` → hPa, `trace` → console.info calibration, `skin` → hidden crew code) → GET `/maze/api/w/<world>/console` for the response-header
  trace → save `obs_answers.json` → walk out to the Debrief Room → answer all 5 `obs-*` desks (2 tries each; second candidate on a miss).
  By hand: `python3 obs.py capture` (inside), then `python3 obs.py answer` (in the debrief room). Lift `⇧` goes back to the Atrium.
- **Forensics desks:** first `python3 maze.py raw '{"t":"begin","spot":"<id>"}'`, then read the questions with `maze.py ex`.
  L1 = signs/rooms (recorder), L2 = `inspect` facts in named rooms (go there), L3 = announcements/CO₂/chai price (recorder). 12 marks went 3/3 each.
- **API desk:** never `link` a second stream desk during the attempt (the old ticket stops scoring). stream_client now reloads the ticket file.
  Notices also add tax categories ("Merch" → merch) and **loyalty points** (`points = total // 5000`); both are handled in rules.py now.
  Read every NOTICE in stream.out at once; one missed rule cost about 8 marks.
- **Mastery comes fast:** Food stall, Bug bounty and Incident each pay well for 3–5 levels, then about 10%. Stop fc_forever once a level pays under 0.1.
- **Bug bounty:** write a Fraction reference and test every boundary (−1/=/+1). If a survivor's area is "limits", add an extreme-input test (max values).
- **Incident desk:** free `services` + one `breakdown` usually show the cause straight away: a gateway success drop → failover, CDN p95 spike → purge,
  inventory lag → restart, coupon retries → flag_off:coupons, search p95 → flag_off:search, one app version's checkout drop → rollback.
  Campaign traffic is a decoy (more carts). Use `python3 inc.py show | bd DIM | pkg services`.
- **Deployment desk** level 1 = a GitHub Pages index.html with `<meta name="tds-maze" content="<code>">` in `<head>`. Run `bash pages.sh init` BEFORE the exam.
- `maze.py kinds` now groups by task family, so you can see which kinds are still under their cap.

## 7c. Lessons from practice-v4, second account (29 Nov, 40 → 98 marks, rank 77/459; P50 31, P90 128)
- **Map cache, play state and Observatory answers are now kept per world AND account** (`maze.KEY`). Before this fix a 2nd account
  on the same world reused the 1st account's map: travel failed with `no_route` and play.py silently retried the same tile forever.
  play.py now logs every explore step and never retries an unreachable tile. **If play.out is silent for 60 s, act** (SKILL.md).
- **Exploration decides the score.** We saw 53% of the map (P90 98%) and never found the API desk (24), cipher, checksum, access log
  or exact change. Keep the avatar moving all game; `python3 maze.py kinds` lists kinds never scored: go and find them.
- **Stop at mastery.** Bug bounty work worth 39.8 marks paid 19.7. `lab.py` now refuses task/check/submit on a capped lab (`--force` overrides),
  and `maze.py kinds` shows the REAL mastery cap (the old 'cap' column was one level's marks and was misleading).
- **Start the recorder at minute 0.** Forensics L3 asked about an announcement at 11:20:00; the recorder started at 11:20:38, so that line was lost.
- **Forensics L1–L4 went 3/3, 3/3, 2/3, 3/3** with forensics.py + inspect. Count rooms in the timeline INCLUDING the start room when the question says so.
- **Puzzle table:** `python3 jigsaw.py` (preview image is a decoy). L1 solved; L2 (rotation) not: cap it at 3 checks and move on.
- **Network desk** auto-solves L1–L4 (hex IP, CIDR count, overlap, longest-prefix route); L5 (gateway not in subnet) needs a hand answer.
- **Deployment desk L2** = publish `maze/data.json` from the given CSV: `python3 csvsum.py site/sales.csv --json CODE site/maze/data.json` → check keys against the ask → `bash pages.sh push` → `desk.py deploy t_deploy watch URL`.
- **Report hints for the final ROE** (maze.js `ROE_SECRETS`): selfie video, composing with instruments, singing, chess, sign language.
  Expect media tasks to be student-side; for chess `python-chess` is installed (`sudo apt install stockfish` gives an engine).
  The Radio Room jukebox plays songs; the recorder logs `radio` events (forensics may ask which song played).

## 7d. Lessons from the REAL ROE (29 Nov 2026, world roe-2026-11: 0 for 20 min, then 50.34 in 20 min)
- **Tasks were NOT on the map at the start.** For 20 minutes the avatar saw only gifts, dice and group jigsaws. Tasks appeared later
  through WebSocket `map_event`s ("A new Deployment desk has appeared in Open Office G2", `at: [42,50]`). The recorder logs them:
  `grep -o 'map_event[^}]*' wslog.jsonl`. **play.py now walks toward every announced task by itself** (`event_targets()`).
  Check the announcements every 2 minutes and go for the nearest one.
- **One-way passages exist outside the Observatory.** An exploring step took us to the far north-east (Meeting Room Shivling), and
  the server then had NO route back to the Atrium (`no_route` everywhere). Watch the position: if it jumps far, map the exits at once
  (`maze.py look` map, `+` doors) and use announced doors ("The Fire door is now open for everyone").
- **explore.py `explore_to` stalled** there (picked far frontier tiles the server would not route to). **`python3 goto.py X Y 300`**
  (nearest-edge walker, prints TASK lines) kept moving. Use it whenever play.out or explore.out is silent.
- **API service desk = 27 marks in 2 minutes** (all 6 levels): /verify code → POST /total → validation 400 → X-Api-Key 401 →
  POST /orders idempotent + /orders/summary → coupon (15% off items, round half up, before the ₹10 fee). **All of it is in service.py now**
  (code and key are read from task_service.json, the coupon from SVC_COUPON, default ROE47). Start `serve.py` + `tunnel.sh` at minute 0.
  **Keep the tunnel running until the student has saved.** Save re-checks live services.
- **Food stall:** levels 4 and 5 scored under the 50% gate, and fc_forever re-submitted the same plan forever. It now **skips such a level
  by itself** (`lab.py forecast t_forecast skip '{}'`). Mastery (16) came after 5 levels in about 90 s.
- **Forensics:** each new desk has its own levels. Level-1 questions (room before X, notice text, room count) come straight from the recorder.
  Level 2 asks for `inspect` facts in named rooms: only worth it if those rooms are reachable. The questions don't change until you answer.
  The classifier refuses dummy answers sent to reset them (good: don't do that).
- **Gifts need a Google re-sign-in by the person** (`step_up_required`). The agent can't take them. Tell the student the square and move on.
- **Group jigsaw paid 15** and other players were waiting (2 of 3 ready). Tell the student at once.
- **`pgrep -f PATTERN` inside a shell command matches that shell itself** (exit 144: we killed our own shell twice). Use `bash stop.sh X`
  or a pattern anchored on the program, e.g. `pgrep -f '^python3 -u goto.py'`.
- The 4 media tasks (Air Guitar, Sign Language, Celebrity Selfie, Funny Singing, 15 each, by 1:45) are separate questions on the exam page.

## 8. Files
`common.py` HTTP/retries · `maze.py` maze client + quick solvers · `explore.py` map memory + frontier search · `lab.py` any lab · `play.py` explore+solve loop · `desk.py` deploy/service desks · `inc.py` incident helper · `obs.py` Observatory auto-solver · `recon.py` front-end recon · `pages.sh` GitHub Pages · `serve.py` + `service.py` + `tunnel.sh` public API · `stream_client.py` + `rules.py` API desk · `fc_*.sh`, `fc_model.py` Food stall · `wslog.mjs` recorder · `forensics.py` · `jigsaw.py` Puzzle table · `goto.py` simple walker (use when explore stalls) · `fun/air_guitar_autoplay.js` Air Guitar · `csvsum.py` CSV facts (deploy data.json) · `install_skill.sh` · `doctor.sh` preflight · `stop.sh` · `tests/test_offline.py` · `samples/` practice data · `docs/DETAILS.md` deep reference · `docs/ALL_IN_ONE.md` = everything in ONE file (for chat-only AIs: paste it).
