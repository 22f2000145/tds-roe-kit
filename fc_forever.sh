#!/bin/bash
# Food stall farm: every level = new task -> model -> submit. ~5 s and ~0.55 marks per level even past the cap.
# Run:  setsid nohup bash fc_forever.sh > fc_forever.out 2>&1 &     Stop: kill $(cat fc_forever.pid)   (never pkill -f)
# Safe: stops on time_up, on 8 errors in a row (bad ticket), or when the STOP file exists (touch ~/roe/STOP_FC).
cd "$(dirname "$0")"; echo $$ > fc_forever.pid; rm -f STOP_FC
[ -s t_forecast ] || { echo "no t_forecast: run  python3 maze.py link <forecast spot>  first"; exit 1; }
fails=0; n=0
while [ ! -e STOP_FC ]; do
  ./fc_level.sh >/dev/null 2>&1
  if [ ! -s fc/plan.csv ]; then fails=$((fails+1)); echo "$(date +%T) no plan (fail $fails)"; tail -c 300 fc/task.out
  else
    out=$(cd fc && timeout 60 python3 ../lab.py forecast ../t_forecast submit plan.csv 2>&1)
    msg=$(echo "$out" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d.get('message') or d.get('error') or d)" 2>/dev/null || echo "$out" | head -c 300)
    n=$((n+1)); echo "$(date +%T) #$n $msg"
    echo "$out" | grep -qi 'time_up\|time is up\|game over' && { echo "TIME UP - stopping"; break; }
    # ROE 29 Nov: a level under the 50% gate re-submitted the same plan forever ("You already submitted exactly this").
    if echo "$msg" | grep -qi 'need 50% quality\|already submitted exactly this'; then
      echo "$(date +%T) level stuck under the 50% gate -> skipping it"; timeout 30 python3 lab.py forecast t_forecast skip '{}' >/dev/null 2>&1
    fi
    if echo "$out" | grep -q 'http_error\|net_error'; then fails=$((fails+1)); else fails=0; fi
  fi
  if [ $((n % 4)) -eq 0 ] && [ -n "$MAZE_TOKEN" ]; then          # mastery check: report showed 728 marks of unpaid work
    got=$(python3 -c "
import maze;l=maze.look();print(sum(float(x.get('marks') or 0) for x in l.get('ledger',[]) if str(x.get('id','')).startswith('forecast')))" 2>/dev/null)
    echo "$(date +%T) Food stall marks so far: $got (stop at ${FC_CAP:-16})"
    python3 -c "import sys;sys.exit(0 if float('${got:-0}' or 0) >= float('${FC_CAP:-16}') else 1)" && { echo "MASTERY reached - stopping (spend the time on other kinds)"; break; }
  fi
  [ $fails -ge 8 ] && { echo "8 failures in a row - stopping (ticket expired? re-link and restart)"; break; }
  sleep $((fails > 0 ? 3 : 0)).5
done
rm -f fc_forever.pid
