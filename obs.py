#!/usr/bin/env python3
"""Observatory console capture (one-way room: do this BEFORE leaving the Observatory).
Stand on the console spot (label "Observatory console", id like obs-obs), then:
  python3 obs.py [SPOT]        (default SPOT = obs-obs)
It links the spot, saves the console page + every script and API it calls into obs/, prints ALL response headers
(the trace value is in a header), console.log lines in the scripts (calibration), hidden elements (crew code),
and any numbers series (readings / pressure). Also give the URL to the student to open with F12 (Console + Network) as backup."""
import sys, os, re, json, urllib.request
from urllib.parse import urljoin
from common import BASE, UA, KIT
import maze

spot = sys.argv[1] if len(sys.argv) > 1 else "obs-obs"
tk = maze.link(spot)
url = tk.get("url") or ""
if not url: sys.exit("no url: are you standing ON the console?")
full = url if url.startswith("http") else BASE + url
ticket = tk.get("ticket") or ""
print("\nOPEN IN BROWSER (F12 open first):", full, "\n")
out = os.path.join(KIT, "obs"); os.makedirs(out, exist_ok=True)


def get(u, method="GET", body=None):
    h = {"User-Agent": UA}
    if ticket: h["Authorization"] = "Bearer " + ticket
    data = None
    if body is not None: data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers=h, method=method), timeout=20)
        return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), (e.read() or b"").decode("utf-8", "replace")


def show(name, st, hdr, body):
    open(os.path.join(out, re.sub(r"[^\w.-]", "_", name)[:80] + ".txt"), "w").write(json.dumps(hdr, indent=1) + "\n\n" + body)
    print(f"=== {name}  HTTP {st}")
    for k, v in hdr.items():
        if k.lower() not in ("date", "content-length", "connection", "server", "cf-ray", "alt-svc", "vary", "nel", "report-to"):
            print(f"   header {k}: {v}")
    for m in re.findall(r"console\.(?:log|info|warn|debug)\(([^;]{0,200})\)", body): print("   console:", m)
    for m in re.findall(r"<[^>]*(?:hidden|display:\s*none|visibility:\s*hidden|data-[\w-]+=)[^>]*>[^<]{0,120}", body): print("   hidden:", m[:220])
    for m in re.findall(r"<!--(.{0,200}?)-->", body, re.S): print("   comment:", m.strip())


page = full.split("#")[0]
st, hdr, html = get(page); show("page", st, hdr, html)
srcs = re.findall(r'<script[^>]+src="([^"]+)"', html)
inline = "\n".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))
for s in srcs:
    st2, h2, js = get(urljoin(page, s)); show("script " + s, st2, h2, js); inline += "\n" + js
apis = sorted(set(re.findall(r"""["'`](/maze/api/[^"'`$?\s]+)""", inline)))
print("\nAPI paths seen in the page:", apis)
for a in apis:
    for meth, body in (("GET", None), ("POST", {"ticket": ticket})):
        st3, h3, b3 = get(BASE + a + (f"?ticket={ticket}" if meth == "GET" else ""), meth, body)
        if st3 < 400: show(f"{meth} {a}", st3, h3, b3[:20000]); print("   body:", b3[:1500]); break
print("\nSaved everything in", out, "- grep it:  grep -ri 'trace\\|crew\\|calib\\|hpa\\|pressure' obs/")
