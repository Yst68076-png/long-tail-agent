#!/usr/bin/env python3
"""Monitor mode for the Token Due-Diligence Agent (stdlib only).

Polls the live CoinGecko API on a schedule and alerts when a token
crosses user-set thresholds. It acts on its own between polls — that is
the point of this mode — but it never fabricates a figure: if a poll
fails, it logs the failure, retries at the next interval, and alerts
on nothing.

Usage:
    python3 agent.py monitor --token BONK --interval 300 --polls 4 \
        --alerts monitor.log --price-above 0.000002 --chg24-below -10
    python3 monitor.py --token SOL --interval 60 --polls 2 \
        --alerts tests/monitor_test.log --price-above 1

Thresholds (all optional; an alert fires when ANY of them is true):
    --price-above USD   alert when price > value
    --price-below USD   alert when price < value
    --chg24-above PCT   alert when 24h change > value (e.g. 5 = +5%)
    --chg24-below PCT   alert when 24h change < value (e.g. -10 = -10%)
    --volume-above USD  alert when 24h volume > value

Endpoints used (keyless tier, logged on every poll):
    GET /search or GET /coins/list  — resolve the token once, at start
    GET /coins/{id}                 — one call per poll: price, 24h
                                     change, 7d change, volume, market cap

No key is needed. With COINGECKO_API_KEY set, the same calls run
faster (shorter throttle) but the monitor still only uses the keyless
endpoints above — onchain data is NOT polled here, so a key changes
nothing about what is alerted on. Rate limits (HTTP 429) are handled
inside dd_agent.CoinGecko.get with backoff; a failed poll is logged
and never turned into an alert.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dd_agent import CoinGecko, now_utc, resolve_input

ENDPOINTS_USED = (
    "GET /search (or GET /coins/list?include_platform=true) — resolve once; "
    "GET /coins/{id} — one call per poll"
)


def _fmt_usd(x):
    if x is None:
        return "unknown"
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "unknown"
    if x == 0:
        return "$0"
    if abs(x) >= 1:
        return f"${x:,.2f}"
    return f"${x:.10f}".rstrip("0").rstrip(".")


def _pct(x):
    if x is None:
        return "unknown"
    try:
        return f"{float(x):+.2f}%"
    except (TypeError, ValueError):
        return "unknown"


def check_thresholds(price, chg24, vol24, thresholds):
    """Return a list of human-readable trigger descriptions (empty = no alert)."""
    triggers = []
    if thresholds.get("price_above") is not None and price is not None:
        if price > thresholds["price_above"]:
            triggers.append(
                f"price {_fmt_usd(price)} is above "
                f"{_fmt_usd(thresholds['price_above'])}")
    if thresholds.get("price_below") is not None and price is not None:
        if price < thresholds["price_below"]:
            triggers.append(
                f"price {_fmt_usd(price)} is below "
                f"{_fmt_usd(thresholds['price_below'])}")
    if thresholds.get("chg24_above") is not None and chg24 is not None:
        if chg24 > thresholds["chg24_above"]:
            triggers.append(
                f"24h change {_pct(chg24)} is above "
                f"{thresholds['chg24_above']:+.2f}%")
    if thresholds.get("chg24_below") is not None and chg24 is not None:
        if chg24 < thresholds["chg24_below"]:
            triggers.append(
                f"24h change {_pct(chg24)} is below "
                f"{thresholds['chg24_below']:+.2f}%")
    if thresholds.get("volume_above") is not None and vol24 is not None:
        if vol24 > thresholds["volume_above"]:
            triggers.append(
                f"24h volume {_fmt_usd(vol24)} is above "
                f"{_fmt_usd(thresholds['volume_above'])}")
    return triggers


def _fetch_snapshot(client, coin_id):
    """One poll: a single GET /coins/{id}. Returns dict or None on failure."""
    data = client.get(
        f"/coins/{coin_id}",
        {"localization": "false", "tickers": "false",
         "market_data": "true", "community_data": "false",
         "developer_data": "false"})
    if not data:
        return None
    md = data.get("market_data") or {}
    return {
        "name": data.get("name", coin_id),
        "symbol": (data.get("symbol") or "").upper(),
        "price": (md.get("current_price") or {}).get("usd"),
        "chg24": md.get("price_change_percentage_24h"),
        "chg7": md.get("price_change_percentage_7d"),
        "vol24": (md.get("total_volume") or {}).get("usd"),
        "mcap": (md.get("market_cap") or {}).get("usd"),
    }


def run_monitor(token, interval=300, polls=0, alerts_path="monitor.log",
                thresholds=None, api_key=None, key_type="demo",
                log_fn=print):
    """Run the monitor. polls=0 means run forever (until Ctrl-C).

    Returns the number of alerts written. Every alert is appended to
    alerts_path as a timestamped line; every poll (alert or not) is
    printed as a short alert memo / status line.
    """
    thresholds = thresholds or {}
    client = CoinGecko(api_key=api_key, key_type=key_type)
    try:
        coin_id, sol_addr, notes = resolve_input(client, token)
    except ValueError as e:
        log_fn(f"[monitor error] {e}")
        return 0

    log_fn(f"[monitor] Watching {token} (CoinGecko id: {coin_id}, "
           f"Solana address: {sol_addr or 'n/a'})")
    log_fn(f"[monitor] Interval: {interval}s, polls: "
           f"{polls if polls else 'unlimited'}, alerts file: {alerts_path}")
    log_fn(f"[monitor] Thresholds: {thresholds or 'none set — '
           'every poll is logged, no alerts will fire'}")
    log_fn(f"[monitor] Endpoints used: {ENDPOINTS_USED}")
    for n in notes:
        log_fn(f"[monitor] resolve note: {n}")

    alerts_written = 0
    prev_price = None
    poll_no = 0
    try:
        while polls == 0 or poll_no < polls:
            poll_no += 1
            ts = now_utc()
            snap = _fetch_snapshot(client, coin_id)
            if snap is None:
                # Never fabricate: log the failure, alert on nothing.
                line = (f"[{ts}] poll {poll_no} {token}: FAILED — "
                        "GET /coins/{id} returned no data "
                        "(rate limit / network). No alert fabricated; "
                        "retrying at the next interval.")
                log_fn(line)
                with open(alerts_path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            else:
                triggers = check_thresholds(
                    snap["price"], snap["chg24"], snap["vol24"], thresholds)
                delta = ""
                if prev_price is not None and snap["price"] is not None:
                    d = (snap["price"] - prev_price) / prev_price * 100 \
                        if prev_price else 0
                    delta = f" | change since last poll: {d:+.2f}%"
                prev_price = snap["price"]
                status = "ALERT" if triggers else "ok"
                line = (f"[{ts}] poll {poll_no} {token} ({snap['name']}): "
                        f"price {_fmt_usd(snap['price'])}, "
                        f"24h {_pct(snap['chg24'])}, "
                        f"7d {_pct(snap['chg7'])}, "
                        f"24h volume {_fmt_usd(snap['vol24'])}, "
                        f"mkt cap {_fmt_usd(snap['mcap'])}{delta} — {status}"
                        + (f" — TRIGGERED: {'; '.join(triggers)}"
                           if triggers else ""))
                log_fn(line)
                if triggers:
                    with open(alerts_path, "a", encoding="utf-8") as f:
                        f.write(line + "\n")
                    alerts_written += 1
                    # Short alert memo, printed for the user.
                    log_fn("--- alert memo ---")
                    log_fn(f"{snap['name']} ({snap['symbol']}) — {ts}")
                    for t in triggers:
                        log_fn(f"  ! {t}")
                    log_fn(f"  price {_fmt_usd(snap['price'])}, "
                           f"24h {_pct(snap['chg24'])}, "
                           f"volume {_fmt_usd(snap['vol24'])}")
                    log_fn("  Source: GET /coins/{id} (live CoinGecko API). "
                           "Not financial advice.")
                    log_fn("------------------")
            if polls == 0 or poll_no < polls:
                time.sleep(interval)
    except KeyboardInterrupt:
        log_fn("[monitor] Stopped by user.")
    log_fn(f"[monitor] Done: {poll_no} poll(s), {alerts_written} alert(s) "
           f"written to {alerts_path}.")
    return alerts_written


def main():
    p = argparse.ArgumentParser(
        description="Monitor mode — poll a Solana token and alert on "
                    "price / change / volume thresholds.")
    p.add_argument("--token", required=True,
                   help="Ticker (e.g. BONK) or Solana token address")
    p.add_argument("--interval", type=int, default=300,
                   help="Seconds between polls (default 300)")
    p.add_argument("--polls", type=int, default=0,
                   help="Number of polls; 0 = run forever (default 0)")
    p.add_argument("--alerts", default="monitor.log",
                   help="File alerts are appended to (default monitor.log)")
    p.add_argument("--price-above", type=float, default=None)
    p.add_argument("--price-below", type=float, default=None)
    p.add_argument("--chg24-above", type=float, default=None)
    p.add_argument("--chg24-below", type=float, default=None)
    p.add_argument("--volume-above", type=float, default=None)
    args = p.parse_args()
    if args.interval < 10:
        print("[monitor error] --interval must be at least 10 seconds "
              "(CoinGecko keyless rate limits).", file=sys.stderr)
        return 2
    if args.polls < 0:
        print("[monitor error] --polls must be >= 0.", file=sys.stderr)
        return 2
    thresholds = {
        "price_above": args.price_above,
        "price_below": args.price_below,
        "chg24_above": args.chg24_above,
        "chg24_below": args.chg24_below,
        "volume_above": args.volume_above,
    }
    thresholds = {k: v for k, v in thresholds.items() if v is not None}
    key = os.environ.get("COINGECKO_API_KEY")
    key_type = os.environ.get("COINGECKO_API_KEY_TYPE", "demo")
    return 0 if run_monitor(
        args.token, interval=args.interval, polls=args.polls,
        alerts_path=args.alerts, thresholds=thresholds,
        api_key=key, key_type=key_type) >= 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
