# TDS ROE maze kit

Scripts that help an AI agent (Claude Code, Gemini CLI, Codex, or any agent with a shell) play the
**IIT Madras Tools in Data Science ROE maze**, together with the student.
AI and automation are allowed in the ROE, and sharing solvers is encouraged (see the exam rules page).

Tested in the practice mazes: **187 marks, rank 7 of 137** (28 Nov 2026).

> ### 🤖 For AI agents: acquire the skill FIRST
> Before anything else, load the **`tds-roe` skill**: Claude Code → invoke the skill `tds-roe`;
> any other agent → read [`skills/tds-roe/SKILL.md`](skills/tds-roe/SKILL.md) (one page: minute-0 checklist, priorities, hard rules).
> Then read [`AGENTS.md`](AGENTS.md) completely. Students: run `bash install_skill.sh` once so your agent has the skill.

---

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
