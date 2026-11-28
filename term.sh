P=$(python3 maze.py ext terminal | python3 -c "import sys,json;t=sys.stdin.read();print(json.loads(t[t.index('{'):])['prompt'])"); echo "$P"
A=$(python3 router.py "$P" 2>/dev/null) && [ -n "$A" ] && python3 maze.py ext terminal "$A"
