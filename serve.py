#!/usr/bin/env python3
"""Tiny public API server for "deployment desk" / "API service desk" tasks (v2).
  python3 serve.py [PORT]            -> serves on 0.0.0.0:PORT (default 8787); logs every request to service_log.jsonl
  bash tunnel.sh [PORT]              -> public https URL (Cloudflare quick tunnel) in tunnel_url.txt
Edit service.py while it runs: it hot-reloads on save (like rules.py). CORS is on for every reply.
First step on a new desk: point the checker at the URL, then READ service_log.jsonl to see what it asks for."""
import sys, os, json, time, importlib, traceback
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import service
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "service_log.jsonl")
_m = [os.path.getmtime(service.__file__)]
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
        "Access-Control-Allow-Headers": "*", "Access-Control-Expose-Headers": "*"}

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _do(self):
        m = os.path.getmtime(service.__file__)
        if m != _m[0]:
            _m[0] = m
            try: importlib.reload(service); print("[service.py reloaded]", flush=True)
            except Exception: traceback.print_exc()
        u = urlsplit(self.path); q = {k: v[0] if len(v) == 1 else v for k, v in parse_qs(u.query).items()}
        n = int(self.headers.get("Content-Length") or 0); raw = self.rfile.read(n) if n else b""
        try: body = json.loads(raw) if raw else None
        except Exception: body = raw.decode("utf-8", "replace")
        hdr = {k.lower(): v for k, v in self.headers.items()}
        if self.command == "OPTIONS": status, out, extra = 204, "", {}
        else:
            try: status, out, extra = service.handle(self.command, u.path, q, hdr, body)
            except Exception as e: traceback.print_exc(); status, out, extra = 500, {"error": str(e)}, {}
        if isinstance(out, (dict, list)) or out is None:
            data = json.dumps(out).encode(); ctype = "application/json"
        else:
            data = str(out).encode(); ctype = "text/plain; charset=utf-8"
        self.send_response(status)
        for k, v in {**CORS, "Content-Type": ctype, "Content-Length": str(len(data)), **(extra or {})}.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(data)
        rec = {"t": time.strftime("%H:%M:%S"), "m": self.command, "path": u.path, "q": q, "body": body, "status": status, "reply": out,
               "ua": hdr.get("user-agent"), "auth": bool(hdr.get("authorization"))}
        open(LOG, "a").write(json.dumps(rec, default=str) + "\n")
        print(f"{rec['t']} {self.command} {self.path} -> {status} {json.dumps(out, default=str)[:160]}", flush=True)
    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_HEAD = _do

open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "serve.pid"), "w").write(str(os.getpid()))
print(f"serving on http://0.0.0.0:{PORT}  (edit service.py live; log: service_log.jsonl)", flush=True)
ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
