#!/bin/bash
# Stop background jobs by PID file (NEVER use pkill -f: it can match and kill your own shell).
#   bash stop.sh fc | ws | serve | tunnel | play | goto | all
cd "$(dirname "$0")"
k(){ [ -f "$1" ] && kill "$(cat "$1")" 2>/dev/null && echo "stopped $1"; rm -f "$1"; }
case "${1:-all}" in
  fc) touch STOP_FC; k fc_forever.pid;;
  ws) k wslog.pid;;
  play) k play.pid;;
  goto) k goto.pid;;
  serve) k serve.pid;;
  tunnel) k cloudflared.pid; k tunnel.pid;;
  all) touch STOP_FC; for f in play.pid goto.pid fc_forever.pid wslog.pid serve.pid cloudflared.pid tunnel.pid; do k $f; done;;
esac
