# Handler for serve.py. Hot-reloaded on save. Return (status, json_or_text, extra_headers).
# Fill CONFIG / add routes from the desk's task text. Unknown requests are logged with a 200 echo so you can see them.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CONFIG = {
    "email": os.environ.get("ROE_EMAIL", ""),   # some desks want the student's email in the reply: export ROE_EMAIL=... (never commit it)
    "token": "",                                 # e.g. a verification code the desk gives you
}
STATE = {}

def handle(method, path, q, headers, body):
    if path in ("/", "/health", "/healthz", "/status"):
        return 200, {"ok": True, "status": "ok", **({"email": CONFIG["email"]} if CONFIG["email"] else {})}, {}
    if path.rstrip("/") in ("/verify", "/token", "/.well-known/tds") and CONFIG["token"]:
        return 200, CONFIG["token"], {}
    # Order-style JSON (same shapes as the API desk stream) -> reuse rules.py
    if isinstance(body, dict) and ("id" in body or "order" in body or "notice" in body):
        import rules
        r = rules.handle(body, None, STATE)
        return 200, r if r is not None else {"ok": True}, {}
    if isinstance(body, list) and body and isinstance(body[0], dict):
        import rules
        return 200, [rules.handle(m, None, STATE) for m in body], {}
    return 200, {"ok": True, "echo": {"method": method, "path": path, "query": q, "body": body}}, {}
