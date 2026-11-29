#!/bin/bash
# Test the public tunnel URL from WSL without waiting for local DNS: resolve through Cloudflare DNS-over-HTTPS.
cd "$(dirname "$0")"; H=$(sed 's#https://##' tunnel_url.txt); P=${1:-/health}
IP=$(curl -s -m 8 -H 'accept: application/dns-json' "https://cloudflare-dns.com/dns-query?name=$H&type=A" | python3 -c "import json,sys;print(json.load(sys.stdin)['Answer'][0]['data'])")
curl -s -m 10 --resolve "$H:443:$IP" -A roe-check "https://$H$P"; echo
