# API desk handler. stream_client.py reloads this file on save and replays history into `st`.
# Every rule seen in the live practice stream (28 Nov 2026) is handled here.
# Codes and rates are PARSED FROM THE NOTICES because they differ from the sandbox.
import re
from fractions import Fraction
DEFAULT_COUPONS = {"BOGO30": 30, "WELCOME5": 5, "SAVE10": 10, "TDS15": 15}
def rhu(fr):                       # round half up -> int
    return int((Fraction(fr) * 2 + 1) // 2)
def _notice(m, st):
    n = m["notice"]; st.setdefault("notices", []).append(m)
    for code, pct in re.findall(r"([A-Z][A-Z0-9]+) = (\d+)% off", n):
        st.setdefault("coupons", {})[code] = int(pct)
    for cur, r in re.findall(r"1 ([A-Z]{3}) cent = ([\d.]+) paise", n):
        st.setdefault("rates", {})[cur] = Fraction(r)
    m2 = re.search(r"(\w+) lines get (\d+(?:\.\d+)?)% tax", n)
    m3 = re.search(r'"points".*?÷ *(\d+)', n)
    if m3: st["points"] = (int(m3.group(1)), m.get("effective_from", 0))
    if m2: st.setdefault("tax", {})[m2.group(1).lower()] = Fraction(m2.group(2))
def _normalise(m):
    if m.get("v") == 2 and isinstance(m.get("order"), dict):      # v2 format
        o = m["order"]
        m = {**{k: v for k, v in m.items() if k not in ("order", "v")}, "id": o.get("ref"),
             "items": [{"unit_price": l.get("price_cents"), "qty": l.get("count"), "category": l.get("category")} for l in o.get("lines", [])]}
    return m
def handle(m, seq, st):
    st["_seq"] = seq
    m = _normalise(m)
    if "id" not in m:
        if "notice" in m: _notice(m, st)
        return None                                                   # notices / snapshots: no reply
    cache = st.setdefault("replies", {})
    if m["id"] in cache: return cache[m["id"]]                        # duplicate message: same answer, no re-apply
    r = _compute(m, st); cache[m["id"]] = r
    return r
def _compute(m, st):
    orders = st.setdefault("orders", {})
    t = m.get("type")
    if t == "cancel":
        o = orders.get(m["order_id"])
        if o is None: return {"id": m["id"], "error": "UNKNOWN_ORDER"}
        if o.get("cancelled"): return {"id": m["id"], "error": "ORDER_CANCELLED"}
        o["cancelled"] = True
        return {"id": m["id"], "order_id": m["order_id"], "status": "cancelled", "refund": o["total"] - o["refunded"]}
    if t == "refund":
        o = orders.get(m["order_id"])
        if o is None: return {"id": m["id"], "error": "UNKNOWN_ORDER"}
        if o.get("cancelled"): return {"id": m["id"], "error": "ORDER_CANCELLED"}
        if m["amount"] > o["total"] - o["refunded"]: return {"id": m["id"], "error": "REFUND_TOO_LARGE"}
        o["refunded"] += m["amount"]
        return {"id": m["id"], "order_id": m["order_id"], "refunded": o["refunded"], "remaining": o["total"] - o["refunded"]}
    # purchase
    if "items" in m: lines = [(i.get("unit_price"), i.get("qty"), i.get("category")) for i in m["items"]]
    else: lines = [(m.get("price"), m.get("quantity"), None)]
    if any(q is None or p is None or q < 1 or p < 0 for p, q, _ in lines):
        return {"id": m["id"], "error": "INVALID"}                   # do not store
    tax = st.get("tax") or {"merch": 18}
    total = sum((Fraction(p * q) * (100 + Fraction(tax.get((c or "").lower(), 0))) / 100 for p, q, c in lines), Fraction(0))
    coupons = st.get("coupons") or DEFAULT_COUPONS
    total = total * (100 - coupons.get(m.get("coupon"), 0)) / 100
    if m.get("currency"): total *= st.get("rates", {}).get(m["currency"], Fraction(1))
    tot = rhu(total)
    orders[m["id"]] = {"total": tot, "refunded": 0}
    out = {"id": m["id"], "total": tot}
    pts = st.get("points")
    if pts and (st.get("_seq") is None or st["_seq"] >= pts[1]): out["points"] = tot // pts[0]
    return out
