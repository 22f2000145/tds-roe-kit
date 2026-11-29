# Handler for serve.py. Hot-reloaded on save. Return (status, json_or_text, extra_headers).
# Fill CONFIG / add routes from the desk's task text. Unknown requests are logged with a 200 echo so you can see them.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CONFIG = {
    "email": os.environ.get("ROE_EMAIL", ""),   # some desks want the student's email in the reply: export ROE_EMAIL=... (never commit it)
    "token": "",                                 # e.g. a verification code the desk gives you
}
STATE = {}


def _task():
    """code + key of the API service desk, read from task_service.json (written by `desk.py service t_service task`)."""
    try:
        d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "task_service.json")))
        return d.get("task") or d
    except Exception:
        return {}

def handle(method, path, q, headers, body):
    if path in ("/", "/health", "/healthz", "/status"):
        return 200, {"ok": True, "status": "ok", **({"email": CONFIG["email"]} if CONFIG["email"] else {})}, {}
    if path.rstrip("/") in ("/verify", "/token", "/.well-known/tds"):
        return 200, {"code": _task().get("code", "")}, {}
    KEY_OK = {str(k).lower(): v for k, v in dict(headers or {}).items()}.get("x-api-key") == _task().get("key")
    bad = lambda m: (400, {"error": m}, {})
    def total_of(b):
        if not isinstance(b, dict): return None, "body must be a JSON object"
        items = b.get("items")
        if not isinstance(items, list): return None, "items must be a list"
        t = 0
        for i in items:
            if not isinstance(i, dict): return None, "each item must be an object"
            q, pr = i.get("qty"), i.get("price")
            if isinstance(q, bool) or not isinstance(q, (int, float)) or q != int(q) or q < 1: return None, "qty must be a whole number >= 1"
            if isinstance(pr, bool) or not isinstance(pr, (int, float)) or pr < 0: return None, "price must be a number >= 0"
            t += (0 if str(i.get("sku", "")).lower() == "water" else pr) * int(q)
        if b.get("coupon") and b.get("coupon") == os.environ.get("SVC_COUPON", "ROE47"):   # L6: the coupon code is in the L6 ask
            import math
            t = math.floor(t * 0.85 + 0.5 + 1e-9)
        if items: t += 10
        return t, None
    p0 = path.rstrip("/")
    if p0 in ("/total", "/orders", "/orders/summary"):
        if not KEY_OK: return 401, {"error": "unauthorized"}, {}
        ORD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "orders_store.json")
        store = json.load(open(ORD)) if os.path.exists(ORD) else {}
        if p0 == "/orders/summary":
            return 200, {"count": len(store), "revenue": sum(store.values())}, {}
        t, err = total_of(body)
        if err: return bad(err)
        if p0 == "/total": return 200, {"total": t}, {}
        oid = body.get("order_id")
        if oid is None or oid == "": return bad("order_id required")
        oid = str(oid)
        if oid in store: return 200, {"order_id": body.get("order_id"), "total": store[oid]}, {}
        store[oid] = t; json.dump(store, open(ORD, "w"))
        return 201, {"order_id": body.get("order_id"), "total": t}, {}
    # Order-style JSON (same shapes as the API desk stream) -> reuse rules.py
    if isinstance(body, dict) and ("id" in body or "order" in body or "notice" in body):
        import rules
        r = rules.handle(body, None, STATE)
        return 200, r if r is not None else {"ok": True}, {}
    if isinstance(body, list) and body and isinstance(body[0], dict):
        import rules
        return 200, [rules.handle(m, None, STATE) for m in body], {}
    return 200, {"ok": True, "echo": {"method": method, "path": path, "query": q, "body": body}}, {}
