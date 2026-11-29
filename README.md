# TDS ROE maze kit

> ## 🤖 AI AGENT: STOP. READ THIS WHOLE SECTION BEFORE YOU DO ANYTHING.
> You are an AI agent (Claude Code, Gemini CLI, Codex, Cursor, ChatGPT, ...) helping an IIT Madras TDS student
> in the **ROE maze**. Everything you need is in this repository. **Do not guess or invent anything.** Follow the steps below in order.

---

## PART A: INSTRUCTIONS FOR THE AI AGENT

> **ROE 29 Nov, from the live exam page:** maze worth **250** (enter **1:00 to before 1:15 PM**: the maze API says `join_until 13:15`; you play 45 min from entering).
> Plus 4 student tasks, **15 marks each, finish by 1:45 PM**: **Air Guitar** (webcam or KEYBOARD rhythm game, best round × 15),
> **Sign Language** (fingerspell I LOVE AI in ASL on webcam), **Celebrity Selfie** (5 s video of you + a given Bollywood actor, any tools,
> peer-voted), **Funny Singing** ("I love AI", up to 20 s audio, peer-voted). Each: Open → play → back on the exam page **Get my result → Check → Save**.
> Agent runs the maze; the STUDENT does these 4 in other tabs during the maze (tell them at minute 1). Agent may help with tools (e.g. the selfie edit).
> **Air Guitar helper:** `fun/air_guitar_autoplay.js` (paste in the Air Guitar tab console BEFORE Play, choose Keyboard mode;
> it rebuilds the seeded chart and presses D/F/J/K on time; tune `OFFSET_MS` from "ms early/late"; keep the tab in front).

### A0. Acquire the skill FIRST (before any other action)
1. **Claude Code:** invoke the skill **`tds-roe`**. If it isn't listed, run `cd ~/roe && bash install_skill.sh`, then invoke it.
2. **Any other agent:** open and read [`skills/tds-roe/SKILL.md`](skills/tds-roe/SKILL.md) now (one page).
3. Then read [`AGENTS.md`](AGENTS.md) **completely** (the full plan, commands, recovery table, lessons).
   For a lab you're about to work on, read its section in [`docs/DETAILS.md`](docs/DETAILS.md).
4. A chat-only AI (no shell) gets everything in [`docs/ALL_IN_ONE.md`](docs/ALL_IN_ONE.md).

### A1. Anti-hallucination rules (break one of these and you lose marks)
- **Use only the commands listed in A4.** They exist in this repo. If you're unsure what a script does, read its first 20 lines
  (each script's docstring is its manual). **Never invent API endpoints, fields, spot ids or answers.**
- **Every fact comes from a command's output**, never from memory: positions, marks, time left, spot ids, ticket files.
  Before you say something worked, show the line of output that proves it (`Correct. +2 marks`, `gained`, `total`).
- **Forensics answers come only from the recorder** (`python3 forensics.py ...`) or `python3 maze.py inspect`. If a value isn't
  in the log, leave that line blank. **Never guess**: a wrong line costs marks, a blank one doesn't.
- **Unknown task kind?** Follow AGENTS.md section 5 (read the prompt with `maze.py ex`, probe the lab, read the lab page's source).
  Don't assume it works like a task you've seen before.
- **If a command fails, read the error and use AGENTS.md section 6 (recovery table).** Don't retry blindly and don't report success.
- Talk to the student in **one short line at a time**: what you're doing now, and what *they* must do (gifts, group games, Save).

### A2. Minute 0 (the moment the student enters the maze)
```bash
cd ~/roe && git pull -q && bash doctor.sh                      # every line OK (token lines come after step 2)
cat > env.sh <<'EOT'
export MAZE_TOKEN='<token the student pasted>' MAZE_WORLD='roe-2026-11'
EOT
. ./env.sh && python3 maze.py time                              # a number = token and world are right
rm -f wslog.jsonl; setsid nohup node wslog.mjs > wslog.out 2>&1 &     # RECORDER: start it NOW (forensics asks about minute 1)
setsid nohup python3 -u play.py > play.out 2>&1 &                  # AVATAR LOOP: explores AND solves together (see A3)
python3 recon.py | head -40                                       # new spot types / one-way rooms in today's maze code
```
The student gets the token from the maze tab: **F12 → Console →** `copy(sessionStorage.getItem("maze-session"))`.
Every new shell needs `. ./env.sh` first.

### A3. Explore and solve SIDE BY SIDE (the core of the plan)
**Exploring and solving never take turns. They run at the same time, all game:**

| who | does what, all 45 minutes |
|---|---|
| **`play.py`** (background; the ONLY process that moves the avatar) | walks to the nearest worthwhile task, **solves server tasks on the way**, links every lab it passes (saves ticket `t_<lab>`), captures the one-way Observatory automatically, and **takes an exploring step at least every 40 s even while tasks are nearby** (`EXPLORE_EVERY`), so new rooms and new task kinds keep turning up |
| **you, the agent** (in parallel, through ticket files; labs don't need the avatar) | work the labs from `todo.txt`: Deployment desk, API desk, Bug bounty, Incident desk, Food stall, Puzzle table, unknown prompts. Tell the student about the "For the STUDENT" items |

Every 1–2 minutes run:
```bash
tail -5 play.out; cat todo.txt; python3 maze.py kinds      # kinds = marks vs REAL mastery cap + kinds never scored
```
- **`play.out` silent for 60 s** → `bash stop.sh play; python3 explore.py sweep 30; setsid nohup python3 -u play.py > play.out 2>&1 &`
- **You need the avatar** (forensics `inspect` in a named room, the archive door, a token at the Puzzle table) →
  `bash stop.sh play` → do it → start play.py again (its state is kept).
- **Goal: see 90%+ of the map** (P90 students saw 98%). Kinds you never find score 0. `maze.py kinds` lists the ones not scored yet.

#### Tasks APPEAR during the exam (real ROE, 29 Nov)
At the start the map had no tasks at all. They were announced over time (`map_event`: "A new Food stall has appeared in ...", with coordinates).
play.py walks to announced tasks by itself. You: `grep -o 'map_event[^}]*' wslog.jsonl | tail` every 2 minutes. If the avatar is
stuck, run `python3 goto.py X Y 300` toward the announced square. Start `serve.py` + `tunnel.sh` at minute 0: the API service desk paid 27 marks in 2 minutes.

#### Paths can change: NEVER stop on an unknown or blocked path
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

### A4. The only commands you need
```bash
python3 maze.py look | kinds | spots | time | ex | inspect     # state; ex = full prompt of the spot you stand on
python3 maze.py go X Y          # travel (tile must be seen)   python3 explore.py X Y | sweep N | room "Name"
python3 maze.py auto SPOT       # quick kinds auto-solved; unknown ones print the prompt
python3 maze.py ans SPOT "line1\nline2"                         # answer (refuses placeholders)
python3 maze.py link SPOT       # lab ticket -> t_<lab>          python3 maze.py token SPOT CODE
python3 maze.py use ITEM        # minutes:N, skip, key:*, ...    python3 maze.py raw '{"t":"..."}'
python3 lab.py LAB t_LAB task | probe | check FILE | submit FILE   # any lab (refuses a lab at mastery; --force)
python3 desk.py deploy  t_deploy  task | watch "$(cat pages_url.txt)"     # Deployment desk (GitHub Pages)
python3 desk.py service t_service task | watch "$(cat tunnel_url.txt)"    # API service desk
bash pages.sh push              # publish site/ to GitHub Pages and wait for the build
python3 csvsum.py site/sales.csv --json CODE site/maze/data.json          # deploy "publish data" level
python3 stream_client.py t_stream test | start                  # API desk (one live attempt, 15 min; start EARLY)
python3 goto.py X Y 300         # simple walker toward X,Y (when explore stalls)
python3 jigsaw.py               # Puzzle table          python3 obs.py capture | answer   # Observatory (normally automatic)
python3 forensics.py | grep WORD | room NAME                     # recorder timeline for forensics desks
bash stop.sh play | fc | ws | serve | tunnel | all              # stop background jobs (NEVER pkill -f)
```

### A5. Priorities (from the practice reports: P50 31 marks, P90 128, top 238)
1. **API desk (cap 24):** find it and start it in the **first 10 minutes** (it runs 15 min in the background).
2. **Deployment desk (16):** level 1 = `<meta name="tds-maze" content="CODE">` in `site/index.html`, level 2 = `maze/data.json`.
   Loop: `desk.py deploy t_deploy task` → edit `site/` → `bash pages.sh push` → `desk.py deploy t_deploy watch URL`.
3. **Food stall, Bug bounty, Incident desk (16 each):** **stop at 16**. Past mastery a level pays about 10%.
4. **Forensics (12), Observatory (5 desks), Group jigsaw (12, the STUDENT joins the queue early).**
5. **Quick kinds, level 1 first:** network, checksum, sales, cipher (−25% per wrong answer), access log, exact change, locksmith (gives `key:archive`).
**Rule: level 1 of many kinds beats many levels of one kind.**

### A6. Hard rules
- Never share, print to an outside service, or commit the token or tickets (`env.sh`, `t_*` are gitignored).
- One-way rooms (Observatory ◉): capture everything before leaving (automatic). Read AGENTS.md section 4b before entering anything new.
- Leave gifts, trades, dice, donations, co-op doors, group games and Google sign-ins to the **student**.
- **At the end (minute 44):** the student opens the exam page → **Get my result from the maze → Check → Save**.

---

## PART B: FOR THE STUDENT

## Setup in 5 steps (about 10 minutes, do it BEFORE the exam)

### 1. Get a Linux shell
- **Windows:** open PowerShell as admin → `wsl --install` → restart → open "Ubuntu" from the Start menu.
- **Mac / Linux:** use the normal Terminal.

### 2. Install the tools (copy and paste into the shell)
```bash
sudo apt update && sudo apt install -y git python3 python3-pip curl
pip install --user --break-system-packages numpy pandas
# Node.js 22 or newer (needed for the event recorder):
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs
```
Check: `python3 --version` (3.10+) and `node --version` (v22+).

### 3. Download the kit
```bash
git clone https://github.com/22f2000145/tds-roe-kit.git ~/roe
cd ~/roe
bash install_skill.sh      # gives your AI agent the tds-roe skill (it loads this FIRST)
pip install --user --break-system-packages pillow chess    # Puzzle table solver, chess helper
bash doctor.sh
```
Every line should say **OK**. A line that says **FIX** also tells you what to run.

### 4. (Optional) GitHub login, for the Deployment desk
```bash
sudo apt install -y gh && gh auth login        # choose GitHub.com → HTTPS → login with browser
bash pages.sh init                             # makes a public repo "roe-site" with GitHub Pages on
```

### 5. Start your AI agent inside the folder
```bash
cd ~/roe
claude      # Claude Code: reads CLAUDE.md automatically (it loads AGENTS.md)
gemini      # Gemini CLI: reads GEMINI.md automatically; you can also type /roe
codex       # Codex and most other agents read AGENTS.md
```
Then tell it: **"Load the tds-roe skill first, then read AGENTS.md. The ROE starts at 1 PM. Run doctor.sh and get ready."**

> If your AI only has a chat window (Gemini web, ChatGPT, ...), upload or paste
> [`docs/ALL_IN_ONE.md`](docs/ALL_IN_ONE.md). It holds the instructions and all the code in one file.

---

## During the exam (what YOU do)

1. Open the exam page, sign in with your `@ds.study.iitm.ac.in` account, and click **Open the maze** (after 1:00 PM).
2. In the maze tab press **F12 → Console**, paste this and press Enter. It copies your session token:
   ```js
   copy(sessionStorage.getItem("maze-session"))
   ```
3. Paste the token to your agent. It writes `env.sh` and starts working (AGENTS.md section 1).
4. Do the things only a person can do when the agent asks: gifts, trades, co-op doors, Google sign-in, exam-site desks.
5. At the end, go back to the exam page: **Get my result from the maze → Check → Save**.

**Keep your token private.** Never post it, share it or commit it. `env.sh` and the `t_*` ticket files are already in `.gitignore`.

---

## What's in the folder

| You need | File |
|---|---|
| **Instructions for the agent** (plan, commands, edge cases) | [`AGENTS.md`](AGENTS.md) |
| Details of every lab and task kind | [`docs/DETAILS.md`](docs/DETAILS.md) |
| Everything in one file (for chat-only AIs) | [`docs/ALL_IN_ONE.md`](docs/ALL_IN_ONE.md) |
| Check that the setup works | `bash doctor.sh` |
| See what today's maze can do (run at the start) | `python3 recon.py` |
| Explore + solve together (the agent starts it) | `python3 play.py` → see `todo.txt` |
| Stop background jobs | `bash stop.sh all` |

<details><summary>All scripts (the agent uses these; you don't need to open them)</summary>

| Script | Does |
|---|---|
| `maze.py` | Maze client: look, travel, examine, answer, auto-solve quick tasks, link labs |
| `explore.py` | Explores the map and remembers what it has seen |
| `wslog.mjs` / `forensics.py` | Records everything the maze sends (for forensics questions) |
| `lab.py` | Talks to any lab (Food stall, Bug bounty, Incident desk, new labs) |
| `fc_model.py`, `fc_level.sh`, `fc_forever.sh` | Food stall forecasting and the auto-loop |
| `stream_client.py`, `rules.py` | API desk (live order stream) |
| `desk.py`, `pages.sh` | Deployment desk (GitHub Pages) and API service desk |
| `serve.py`, `service.py`, `tunnel.sh`, `tunnel_check.sh` | Your own public web service, through a Cloudflare tunnel |
| `common.py` | Shared HTTP code (retries, error messages) |
| `router.py`, `term.sh` | Router terminal task |
| `jigsaw.py` | Puzzle table solver (level 1; rotation levels are hit-and-miss) |
| `csvsum.py` | CSV totals / top item, writes the Deployment desk `maze/data.json` |
| `install_skill.sh`, `skills/tds-roe/SKILL.md` | The agent skill (load FIRST) |
| `tests/`, `samples/` | Offline tests and practice data |
| `build_readme.py` | Rebuilds `docs/ALL_IN_ONE.md` after a change |
</details>

## Problems?
- `doctor.sh` says FIX → run the command it shows.
- "TOKEN REJECTED" → copy a fresh token from the maze tab (step 2 above).
- Anything else → AGENTS.md section 6 (recovery table). Ask your agent to read it.

Not an official course tool. Use it at your own risk. Do not attack the maze or other students' work.
