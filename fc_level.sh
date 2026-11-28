#!/bin/bash
# One Food stall level: fetch task + CSVs into ~/roe/fc, print the level info, build fc/plan.csv with fc_model.py
mkdir -p ~/roe/fc && cd ~/roe/fc && rm -f *.csv && python3 ../lab.py forecast "$(cat ../t_forecast)" task > task.out
python3 -c "import json;t=json.load(open('task_forecast.json'));print('LEVEL',t['level'],t['task']['notes'],'cap',t['task']['capacity'],[(i['item'],i['price'],i['unit_cost'],i['leftover_value']) for i in t['task']['items']],'checks',t['checks'])"
cd ~/roe && python3 fc_model.py fc 2>/dev/null | head -1
