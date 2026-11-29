#!/bin/bash
# Preflight: run before the exam (and again after pasting the token). Prints OK/FIX lines.
cd "$(dirname "$0")"
ok(){ echo "OK   $*"; }; bad(){ echo "FIX  $*"; }
command -v python3 >/dev/null && ok "python3 $(python3 -V 2>&1)" || bad "install python3"
python3 -c "import numpy, pandas" 2>/dev/null && ok "numpy+pandas" || bad "pip install --user --break-system-packages numpy pandas"
python3 -c "import PIL" 2>/dev/null && ok "pillow (jigsaw.py)" || echo "WARN pip install --user --break-system-packages pillow  (Puzzle table solver)"
[ -f ~/.claude/skills/tds-roe/SKILL.md ] && cmp -s ~/.claude/skills/tds-roe/SKILL.md skills/tds-roe/SKILL.md && ok "agent skill tds-roe installed + current" || bad "bash install_skill.sh   (agents must load the skill FIRST)"
v=$(node -e 'console.log(process.versions.node.split(".")[0])' 2>/dev/null); [ "${v:-0}" -ge 22 ] && ok "node $v" || bad "need node 22+ (built-in WebSocket)"
{ command -v cloudflared || [ -x ~/dropzone/bin/cloudflared ] || [ -x ./bin/cloudflared ]; } >/dev/null 2>&1 && ok "cloudflared (tunnel.sh)" || echo "WARN cloudflared missing: tunnel.sh will download it"
python3 tests/test_offline.py >/tmp/roe_test.$$ 2>&1 && ok "offline tests: $(tail -1 /tmp/roe_test.$$)" || { bad "offline tests failed:"; tail -15 /tmp/roe_test.$$; }
rm -f /tmp/roe_test.$$
if [ -f env.sh ]; then . ./env.sh; fi
if [ -n "$MAZE_TOKEN" ]; then
  ok "MAZE_WORLD=${MAZE_WORLD:-<unset: defaults to roe-2026-11>}"
  out=$(python3 maze.py look 2>&1 | head -3); echo "$out" | grep -q '^world' && ok "token works: $(echo "$out" | sed -n 3p)" || bad "look failed: $out"
  [ -f wslog.pid ] && kill -0 "$(cat wslog.pid)" 2>/dev/null && ok "recorder running (pid $(cat wslog.pid))" || bad "recorder not running: setsid nohup node wslog.mjs > wslog.out 2>&1 &"
else echo "INFO no MAZE_TOKEN yet (fine before the exam). After entering the maze: write env.sh, . ./env.sh, re-run doctor.sh"; fi
curl -s -A "Mozilla/5.0" https://tds-network-games.sanand.workers.dev/maze/api/worlds | python3 -c "
import json,sys
for w in json.load(sys.stdin)['worlds']:
  if not w['practice'] or w['state']=='open': print('INFO world', w['id'], w['state'], w['opens'][11:16], '->', w['closes'][11:16], w['size'])" 2>/dev/null
