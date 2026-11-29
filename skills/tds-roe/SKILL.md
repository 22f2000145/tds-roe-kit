---
name: tds-roe
description: Play the IIT Madras TDS ROE maze (Remote Online Exam) with the ~/roe kit - maze API client, explore+solve loop, Food stall/API desk/Bug bounty/Incident/forensics/Observatory/Puzzle table solvers, Deployment desk (GitHub Pages) and API service desk (live web service + tunnel). Use when the student mentions the ROE, the maze, tds-network-games, a maze-session token, Food stall, API desk, deployment desk, service desk or a maze result/report.
---

# TDS ROE maze (skill v4, 29 Nov 2026)

The kit lives in `~/roe` (GitHub: 22f2000145/tds-roe-kit). This skill is the FIRST thing to load. Then read
`~/roe/AGENTS.md` completely (5 min), and `~/roe/docs/DETAILS.md` for the lab you are working on.

## Minute 0 (do these in order, at once)

> **ROE 29 Nov, from the live exam page:** maze worth **250** (enter **1:00 to before 1:15 PM**: the maze API says `join_until 13:15`; you play 45 min from entering).
> Plus 4 student tasks, **15 marks each, finish by 1:45 PM**: **Air Guitar** (webcam or KEYBOARD rhythm game, best round × 15),
> **Sign Language** (fingerspell I LOVE AI in ASL on webcam), **Celebrity Selfie** (5 s video of you + a given Bollywood actor, any tools,
> peer-voted), **Funny Singing** ("I love AI", up to 20 s audio, peer-voted). Each: Open → play → back on the exam page **Get my result → Check → Save**.
> Agent runs the maze; the STUDENT does these 4 in other tabs during the maze (tell them at minute 1). Agent may help with tools (e.g. the selfie edit).
> **Air Guitar helper:** `fun/air_guitar_autoplay.js` (paste in the Air Guitar tab console BEFORE Play, choose Keyboard mode;
> it rebuilds the seeded chart and presses D/F/J/K on time; tune `OFFSET_MS` from "ms early/late"; keep the tab in front).
1. `cd ~/roe && git pull -q && bash doctor.sh`
2. Student pastes the token (maze tab console: `copy(sessionStorage.getItem("maze-session"))`). Write `env.sh`
   (`export MAZE_TOKEN='...' MAZE_WORLD='roe-2026-11'`), then `. ./env.sh`.
   Check the world with `python3 maze.py time` (a number = right world). Practice worlds: see /maze/api/worlds.
3. **Recorder NOW** (forensics asks about the first minutes): `rm -f wslog.jsonl; setsid nohup node wslog.mjs > wslog.out 2>&1 &`
4. `setsid nohup python3 -u play.py > play.out 2>&1 &` (owns the avatar: explores AND solves SIDE BY SIDE: solves tasks on the way,
   forces an exploring step every 40 s, links labs). You work the labs in parallel through ticket files; never let exploring wait for solving.
5. `python3 recon.py | head -40` (new spot types / one-way texts in today's maze code)

## Every 2 minutes
- **Tasks appear during the game** (`map_event` in wslog.jsonl with `at:[x,y]`). play.py heads for them; if stuck, `python3 goto.py X Y 300`.
- Start `serve.py` + `tunnel.sh` at minute 0 (API service desk: 27 marks, all 6 levels are already in service.py). Keep it up until the student saves.
- `tail -5 play.out; cat todo.txt; python3 maze.py kinds` (kinds shows REAL mastery caps and the kinds never scored).
- If play.out shows no new line for 60 s: `bash stop.sh play`, `python3 explore.py sweep 30`, then start play.py again.
- **Paths change** (doors, map events): never stop on `no_route`/unknown paths. `maze.py go` explores there by itself, explore.py
  forgets stale tiles and wanders, play.py retries unreachable squares after 2 min. Stuck by hand: `explore.py X Y` / `sweep 30` / lift ⇧.
- **Never work a kind at mastery** (`lab.py` refuses with STOP; `--force` overrides). Switch to a kind with room.
- Relay "For the STUDENT" items at once, above all **Group jigsaw (12 marks): join the queue early**.

## Priorities (from the practice reports: P50 31, P90 128, max 238)
1. **API desk (24)**: find and start it in the first 10 minutes (it runs 15 min in the background).
2. Deployment desk (16; levels 2+ = files like `maze/data.json`: `python3 csvsum.py site/sales.csv --json CODE site/maze/data.json`),
   Food stall/Bug bounty/Incident (16 each, stop at 16), Forensics (12), Observatory (5 desks, automatic).
3. Quick kinds, 1 level each is enough at first: network, checksum, sales, cipher, access log, exact change, locksmith (gives key:archive).
4. **Explore: P90 saw 98% of the map.** Unfound kinds = lost marks. Keep play.py moving the whole game.

## Hard rules
Capture before leaving any one-way room (automatic: obs.py). Never share or commit the token/tickets. Never submit
placeholders (a blank line is better than a guess: `maze.py raw '{"t":"answer","spot":"ID","answer":"a\n\nc"}'`).
Kill background jobs only with `bash stop.sh ...` or by PID (never `pkill -f`). Leave gifts/trades/co-op doors/group
games/sign-ins to the student. At the end: student opens the exam page → **Get my result from the maze → Check → Save**.

Unknown task → AGENTS.md section 5; something broke → section 6; lessons → sections 7, 7b, 7c.
