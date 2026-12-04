#!/usr/bin/env python3
"""Web UI for the Token Due-Diligence Agent (stdlib only, v2).

    python3 serve.py            # http://localhost:8000

Two tools on one page:
  1. Due diligence — ticker/address in, memo out, rendered as HTML
     (verdict badge, price cards, UNKNOWN sections shown as amber
     callouts, never hidden).
  2. Monitor — set a token, interval and thresholds, start a background
     monitor; alerts land in a log file you can view from the UI.

No keys are stored: the optional API key field is used for that one
request only and never written to disk. Monitor threads run in-process
and write only to the alerts file you name.
"""

import html
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dd_agent import run
from monitor import run_monitor

PORT = int(os.environ.get("PORT", "8000"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CSS = """
body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;max-width:860px;
margin:0 auto;padding:0 1em 3em;line-height:1.55;color:#1a1a2e;background:#fafafa}
header{background:#14213d;color:#fff;padding:1.2em 1.4em;border-radius:0 0 12px 12px}
header h1{margin:0;font-size:1.5em}header p{margin:.4em 0 0;opacity:.85}
.card{background:#fff;border:1px solid #e2e2e2;border-radius:12px;
padding:1.2em 1.4em;margin-top:1.2em;box-shadow:0 1px 3px rgba(0,0,0,.06)}
h2{margin-top:0}.muted{color:#666;font-size:.9em}
label{display:block;margin:.6em 0 .2em;font-weight:600}
input,select{font-size:1rem;padding:.55em .7em;border:1px solid #ccc;
border-radius:8px;width:100%;box-sizing:border-box}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:0 .8em}
button{font-size:1rem;padding:.6em 1.4em;border:0;border-radius:8px;
background:#14213d;color:#fff;cursor:pointer;margin-top:1em}
button:hover{background:#1f3355}
.badge{display:inline-block;padding:.2em .7em;border-radius:999px;
font-weight:700;font-size:.95em}
.badge-low{background:#dcfce7;color:#166534}
.badge-medium{background:#fef9c3;color:#854d0e}
.badge-high{background:#fee2e2;color:#991b1b}
.badge-unknown{background:#e5e7eb;color:#374151}
.stat{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:.6em;margin:1em 0}
.stat div{background:#f4f6fb;border-radius:8px;padding:.7em .9em}
.stat b{display:block;font-size:1.15em}.stat span{font-size:.8em;color:#666}
.unknown{background:#fffbeb;border:1px solid #fcd34d;border-left:5px solid #f59e0b;
border-radius:8px;padding:.8em 1em;margin:.8em 0}
.unknown b{color:#92400e}
section{margin-top:1.2em}section h3{margin-bottom:.4em}
table{border-collapse:collapse;width:100%;font-size:.9em}
th,td{border:1px solid #ddd;padding:.45em .6em;text-align:left;vertical-align:top}
th{background:#f4f6fb}code{background:#f1f1f1;padding:.1em .3em;border-radius:4px}
pre{background:#111827;color:#e5e7eb;padding:1em;border-radius:8px;overflow:auto}
.alertlog{white-space:pre-wrap;background:#111827;color:#a7f3d0;
padding:1em;border-radius:8px;font-size:.9em}
footer{margin-top:2em;color:#666;font-size:.85em}
"""

PAGE_TOP = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Token Due-Diligence Agent</title><style>{css}</style></head><body>
<header><h1>Token Due-Diligence Agent</h1>
<p>Solana tokens, checked against live CoinGecko API data. Every figure
is traced to its source. Unknown means unknown — never guessed.
Data by CoinGecko API. Not financial advice.</p></header>
"""

PAGE_FOOT = """
<footer>Long Tail: AI Agents with CoinGecko Data — Superteam Earn hackathon.
Python stdlib only. No key is stored by this UI. Onchain pools, security
flags and holder concentration need a CoinGecko API key (Analyst plan for
top-holders); without one they are shown as UNKNOWN.</footer></body></html>
"""


def _md_inline(text):
    """Bold **x** and `code` only — enough for memo bodies."""
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def _md_body(body):
    """Memo section body (markdown-ish) -> HTML."""
    lines = body.strip().split("\n")
    out, in_list = [], False
    for ln in lines:
        ln = ln.strip()
        if ln.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_md_inline(ln[2:])}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            if ln:
                out.append(f"<p>{_md_inline(ln)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def _is_unknown_section(heading, body):
    return body.strip().startswith("- UNKNOWN")


def render_memo_html(memo):
    verdict = memo.verdict
    cls = ("badge-low" if verdict.startswith("LOW")
           else "badge-high" if verdict.startswith("HIGH")
           else "badge-medium" if verdict.startswith("MEDIUM")
           else "badge-unknown")
    parts = [PAGE_TOP.format(css=CSS)]
    parts.append(
        f"<div class='card'><h2>{html.escape(memo.name)} "
        f"({html.escape(memo.symbol)})</h2>"
        f"<p><span class='badge {cls}'>Verdict: {html.escape(verdict)}</span> "
        f"<span class='muted'>Generated {html.escape(memo.generated_at)} · "
        f"CoinGecko id <code>{html.escape(memo.coin_id)}</code></span></p>"
        f"<p class='muted'>Solana address: "
        f"<code>{html.escape(memo.solana_address or 'n/a (native SOL)')}</code> · "
        f"Input: <code>{html.escape(memo.input_raw)}</code></p>")
    if memo.verdict_reasons:
        parts.append("<ul>" + "".join(
            f"<li>{_md_inline(r)}</li>" for r in memo.verdict_reasons) + "</ul>")
    parts.append("</div>")

    for heading, body in memo.sections:
        inner = _md_body(body)
        if _is_unknown_section(heading, body):
            inner = (f"<div class='unknown'><b>UNKNOWN — needs a "
                     f"CoinGecko API key.</b><br>{inner}</div>")
        parts.append(f"<div class='card'><section><h3>{html.escape(heading)}</h3>"
                     f"{inner}</section></div>")

    if memo.sources:
        rows = "".join(
            f"<tr><td>{html.escape(f)}</td><td><code>{html.escape(e)}</code></td>"
            f"<td>{html.escape(v)}</td></tr>" for f, e, v in memo.sources)
        parts.append(f"<div class='card'><h3>Sources — every figure traced</h3>"
                     f"<table><tr><th>Figure</th><th>Endpoint</th><th>Value</th></tr>"
                     f"{rows}</table></div>")
    if memo.calls:
        rows = "".join(
            f"<tr><td><code>{html.escape(c.endpoint)}</code></td>"
            f"<td>{html.escape(c.status)}</td>"
            f"<td>{html.escape(c.detail)}</td></tr>" for c in memo.calls)
        parts.append(f"<div class='card'><h3>API calls made (audit trail)</h3>"
                     f"<table><tr><th>Endpoint</th><th>Status</th><th>Detail</th></tr>"
                     f"{rows}</table></div>")
    if memo.warnings:
        parts.append("<div class='card'><h3>Warnings / limits</h3><ul>" +
                     "".join(f"<li>{html.escape(w)}</li>" for w in memo.warnings) +
                     "</ul></div>")
    parts.append("<p><a href='/'>← Run another token</a> · "
                 "<a href='/monitor'>Monitor</a></p>")
    parts.append(PAGE_FOOT)
    return "".join(parts)


def home_html():
    return PAGE_TOP.format(css=CSS) + """
<div class="card"><h2>1 · Due diligence</h2>
<p>Enter a ticker (<code>SOL</code>, <code>BONK</code>) or a Solana token
address. The memo is rendered below as cards — price, venues, comparables,
onchain, security flags, holder concentration — with UNKNOWN sections
highlighted, not hidden.</p>
<form method="get" action="/memo">
<label>Ticker or Solana address
<input type="text" name="token" placeholder="BONK" required></label>
<label>CoinGecko API key (optional — unlocks onchain pools &amp; security
flags; used for this request only, never stored)
<input type="text" name="key" placeholder="Demo key (optional)"></label>
<button type="submit">Run due diligence</button></form>
<p class="muted">Free keyless tier: price, market, 7d chart, venues,
comparables. With a free Demo key: + Solana pools, liquidity, mint/freeze
authority. Top-holders needs an Analyst plan.</p></div>

<div class="card"><h2>2 · Monitor — let it watch on its own</h2>
<p>Polls the live CoinGecko API on a schedule and appends a timestamped
alert to a log file when a threshold is crossed. A failed poll is logged
and never turned into a fabricated alert. Runs in the background once
started; check the log from the link on the status page.</p>
<form method="get" action="/monitor-start">
<label>Ticker or Solana address
<input type="text" name="token" placeholder="BONK" required></label>
<div class="grid">
<label>Interval (seconds, ≥ 10)
<input type="number" name="interval" value="300" min="10"></label>
<label>Polls (0 = run until stopped)
<input type="number" name="polls" value="4" min="0"></label>
<label>Alert when price above (USD, optional)
<input type="text" name="price_above" placeholder="e.g. 0.000002"></label>
<label>Alert when price below (USD, optional)
<input type="text" name="price_below" placeholder="e.g. 0.000001"></label>
<label>Alert when 24h change above % (optional)
<input type="text" name="chg24_above" placeholder="e.g. 5"></label>
<label>Alert when 24h change below % (optional)
<input type="text" name="chg24_below" placeholder="e.g. -10"></label>
</div>
<label>Alerts log file (saved in this project folder)
<input type="text" name="alerts" value="monitor.log"></label>
<button type="submit">Start monitor</button></form>
<p class="muted">Endpoints used: <code>GET /search</code> or
<code>GET /coins/list</code> once to resolve the token, then
<code>GET /coins/{id}</code> once per poll. Or run the same thing from
the terminal: <code>python3 agent.py monitor --token BONK --interval 300
--alerts monitor.log --chg24-below -10</code></p></div>
""" + PAGE_FOOT


def _safe_alerts_name(name):
    name = (name or "monitor.log").strip()
    name = os.path.basename(name)
    if not name.endswith(".log"):
        name += ".log"
    return name


def _float_or_none(v):
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            self._send(200, "text/html; charset=utf-8", home_html().encode())
            return
        if u.path == "/memo":
            q = parse_qs(u.query)
            token = (q.get("token") or [""])[0].strip()
            key = (q.get("key") or [""])[0].strip() or None
            if not token:
                self._send(400, "text/plain", b"missing token")
                return
            try:
                memo = run(token, api_key=key)
            except ValueError as e:
                self._send(400, "text/html; charset=utf-8",
                           (PAGE_TOP.format(css=CSS) +
                            f"<div class='card'><h2>Error</h2><p>{html.escape(str(e))}</p>"
                            f"<p><a href='/'>← Back</a></p></div>" + PAGE_FOOT).encode())
                return
            self._send(200, "text/html; charset=utf-8",
                       render_memo_html(memo).encode())
            return
        if u.path == "/monitor-start":
            q = parse_qs(u.query)
            token = (q.get("token") or [""])[0].strip()
            if not token:
                self._send(400, "text/plain", b"missing token")
                return
            interval = int((q.get("interval") or ["300"])[0] or 300)
            polls = int((q.get("polls") or ["4"])[0] or 4)
            alerts = _safe_alerts_name((q.get("alerts") or ["monitor.log"])[0])
            thresholds = {
                k: _float_or_none((q.get(k) or [""])[0])
                for k in ("price_above", "price_below",
                          "chg24_above", "chg24_below")}
            thresholds = {k: v for k, v in thresholds.items() if v is not None}
            path = os.path.join(BASE_DIR, alerts)
            t = threading.Thread(
                target=run_monitor,
                kwargs={"token": token, "interval": max(10, interval),
                        "polls": polls, "alerts_path": path,
                        "thresholds": thresholds,
                        "log_fn": lambda *a: None},
                daemon=True)
            t.start()
            body = (PAGE_TOP.format(css=CSS) +
                    f"<div class='card'><h2>Monitor started</h2>"
                    f"<p>Watching <code>{html.escape(token)}</code> every "
                    f"{max(10, interval)}s, {polls if polls else 'until stopped'} "
                    f"poll(s). Thresholds: "
                    f"{html.escape(str(thresholds) or 'none — polls are logged, no alerts fire')}.</p>"
                    f"<p>Alerts go to <code>{html.escape(alerts)}</code>. "
                    f"<a href='/alerts?file={html.escape(alerts)}'>View the log</a> "
                    f"· <a href='/'>← Back</a></p></div>" + PAGE_FOOT)
            self._send(200, "text/html; charset=utf-8", body.encode())
            return
        if u.path == "/alerts":
            q = parse_qs(u.query)
            name = _safe_alerts_name((q.get("file") or ["monitor.log"])[0])
            path = os.path.join(BASE_DIR, name)
            try:
                with open(path, encoding="utf-8") as f:
                    content = f.read()
            except FileNotFoundError:
                content = "(no alerts yet — the log file does not exist yet)"
            body = (PAGE_TOP.format(css=CSS) +
                    f"<div class='card'><h2>Alerts — {html.escape(name)}</h2>"
                    f"<div class='alertlog'>{html.escape(content)}</div>"
                    f"<p><a href='/'>← Back</a></p></div>" + PAGE_FOOT)
            self._send(200, "text/html; charset=utf-8", body.encode())
            return
        self._send(404, "text/plain", b"not found")

    def _send(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"Token Due-Diligence Agent UI at http://localhost:{PORT}/")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
