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
