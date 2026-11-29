---
name: tds-roe
description: Play the IIT Madras TDS ROE maze (Remote Online Exam) with the ~/roe kit - maze API client, Food stall/API desk/Bug bounty/Incident/forensics solvers, Deployment desk (GitHub Pages) and API service desk (live web service + tunnel). Use when the student mentions the ROE, the maze, tds-network-games, a maze-session token, Food stall, API desk, deployment desk or service desk.
---

# TDS ROE maze

The kit lives in `~/roe` (GitHub: 22f2000145/tds-roe-kit). **Everything is in `~/roe/AGENTS.md`. Read it first, completely**, then `~/roe/docs/DETAILS.md` for the lab you are working on.

Quick start:
1. `cd ~/roe && git pull -q && bash doctor.sh`
2. Get the token from the student (maze tab console: `copy(sessionStorage.getItem("maze-session"))`) → write `env.sh` → `. ./env.sh` → start the recorder `setsid nohup node wslog.mjs > wslog.out 2>&1 &`
3. Start the avatar loop `setsid nohup python3 -u play.py > play.out 2>&1 &` and work labs in parallel from `todo.txt` (Deployment desk first). `python3 recon.py` (new spot types, labs, one-way texts in today's maze code), then follow the 45-minute plan in AGENTS.md section 2.
4. Before entering any special room read AGENTS.md section 4b. One-way rooms (Observatory) are captured automatically by explore.py → obs.py; never walk through them by hand.
5. Unknown task → section 5; something broke → section 6; lessons from live runs → section 7b.

Hard rules: capture before leaving any one-way room; never share/commit the token or tickets, never submit placeholders, kill background jobs only with `bash stop.sh ...` (never `pkill -f`), leave gifts/trades/co-op doors/sign-ins to the student.
