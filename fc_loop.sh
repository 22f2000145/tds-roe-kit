for i in $(seq 1 60); do
  ./fc_level.sh >/dev/null 2>&1
  cd ~/roe/fc && python3 ../lab.py forecast $(cat ../t_forecast) submit plan.csv | python3 -c "import json,sys;d=json.load(sys.stdin);print(d.get('message'))"; cd ~/roe
done
