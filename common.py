"""Shared HTTP + config for every ROE script. Robust against: missing env, network blips,
Cloudflare 1010 (custom User-Agent), 429/5xx (backoff), non-JSON bodies, expired tickets."""
import os, sys, json, time, urllib.request, urllib.error

BASE = os.environ.get("MAZE_BASE", "https://tds-network-games.sanand.workers.dev")
UA = "Mozilla/5.0 (X11; Linux x86_64) roe-kit/2"
KIT = os.path.dirname(os.path.abspath(__file__))


def env(name, default=None, required=False):
    v = os.environ.get(name, default)
    if required and not v:
        sys.exit(f"ERROR: {name} is not set. Run:  cd ~/roe && . ./env.sh   (see AGENTS.md step 1)")
    return v


def ticket(arg):
    """Accept a raw ticket, or a file holding one (t_forecast, t_stream, ...)."""
    for p in (arg, os.path.join(KIT, arg)):
        if p and os.path.isfile(p):
            return open(p).read().strip()
    return arg.strip()


def http(url, body=None, bearer=None, method=None, tries=5, timeout=20):
    """POST json (or GET when body is None and method is None). Returns a dict, never raises
    for HTTP errors: {"http_error": code, ...} instead. Retries network errors, 429 and 5xx."""
    h = {"User-Agent": UA, "Accept": "application/json"}
    data = None
    if body is not None:
        h["Content-Type"] = "application/json"; data = json.dumps(body).encode()
    if bearer:
        h["Authorization"] = "Bearer " + bearer
    delay = 0.6
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=h, method=method or ("POST" if data is not None else "GET"))
            raw = urllib.request.urlopen(req, timeout=timeout).read()
            return _parse(raw)
        except urllib.error.HTTPError as e:
            raw = e.read() or b""
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                ra = e.headers.get("Retry-After")
                time.sleep(float(ra) if ra and ra.replace(".", "").isdigit() else delay); delay *= 2; continue
            out = _parse(raw); out = out if isinstance(out, dict) else {"body": out}
            out["http_error"] = e.code
            if e.code == 401: out.setdefault("hint", "token/ticket rejected: get a fresh one (maze-session for the maze, `link` again for a lab)")
            if e.code == 403 and b"1010" in raw: out.setdefault("hint", "Cloudflare 1010: User-Agent blocked")
            return out
        except Exception as e:                      # timeouts, DNS, connection reset
            if i == tries - 1:
                return {"net_error": str(e)}
            time.sleep(delay); delay *= 2
    return {"net_error": "gave up"}


def _parse(raw):
    try:
        return json.loads(raw)
    except Exception:
        return {"text": raw.decode("utf-8", "replace")[:4000]}


def dump(o, n=6000):
    s = json.dumps(o, indent=1, ensure_ascii=False)
    print(s if len(s) <= n else s[:n] + f"\n... [{len(s) - n} more chars; use > file.json to see all]")
