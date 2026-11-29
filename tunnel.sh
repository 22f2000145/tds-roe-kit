#!/bin/bash
# Public HTTPS URL for serve.py via a Cloudflare quick tunnel (no account needed). URL -> tunnel_url.txt
# Run: setsid nohup bash tunnel.sh 8787 > tunnel.out 2>&1 &   then  cat tunnel_url.txt
cd "$(dirname "$0")"; PORT=${1:-8787}
CF=$(command -v cloudflared || ls ~/dropzone/bin/cloudflared ./bin/cloudflared 2>/dev/null | head -1)
if [ -z "$CF" ]; then
  mkdir -p bin; arch=$(uname -m | sed 's/x86_64/amd64/;s/aarch64/arm64/')
  curl -fsSL -o bin/cloudflared "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$arch" && chmod +x bin/cloudflared && CF=./bin/cloudflared
fi
[ -x "$CF" ] || { echo "cloudflared not available"; exit 1; }
rm -f tunnel_url.txt; echo $$ > tunnel.pid
"$CF" tunnel --no-autoupdate --url "http://localhost:$PORT" --pidfile cloudflared.pid 2>&1 | while read -r line; do
  echo "$line"
  u=$(echo "$line" | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com'); [ -n "$u" ] && [ ! -s tunnel_url.txt ] && { echo "$u" > tunnel_url.txt; echo "PUBLIC URL: $u"; }
done
# NOTE: WSL's own DNS may not resolve a brand-new trycloudflare host for a minute; the URL already works for the
# outside world. To test from WSL:  bash tunnel_check.sh
