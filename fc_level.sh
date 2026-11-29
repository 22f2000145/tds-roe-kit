#!/bin/bash
# One Food stall level: fetch task + CSVs into fc/, print the level info, build fc/plan.csv with fc_model.py
cd "$(dirname "$0")"; mkdir -p fc && cd fc && rm -f *.csv task_forecast.json
python3 ../lab.py forecast ../t_forecast task > task.out
[ -s task_forecast.json ] || { echo "task fetch failed:"; head -c 400 task.out; exit 1; }
python3 -c "
import json;t=json.load(open('task_forecast.json'));T=t.get('task') or {}
print('LEVEL',t.get('level'),T.get('notes'),'cap',T.get('capacity'),[(i.get('item'),i.get('price'),i.get('unit_cost'),i.get('leftover_value')) for i in T.get('items',[])],'checks',t.get('checks'))"
cd .. && python3 fc_model.py fc 2>&1 | head -3 || { echo "model failed: using starter plan"; cp fc/starter_plan.csv fc/plan.csv 2>/dev/null; }
[ -s fc/plan.csv ] || cp fc/starter_plan.csv fc/plan.csv 2>/dev/null
