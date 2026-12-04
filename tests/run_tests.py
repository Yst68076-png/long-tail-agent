#!/usr/bin/env python3
"""Test run: 3 real Solana tokens, live CoinGecko API, no key.

Saves, per token:
  tests/raw/<slug>_<endpoint>.json   raw API responses (no keys involved)
  tests/memos/<slug>.md              the memo produced

Tokens:
  1. SOL    — ticker, native asset (wrapped mint So111...)
  2. JUP    — Jupiter, by address JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN
  3. BONK   — by address DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 (long-tail)

Run:  python3 tests/run_tests.py
Expected: all three memos produced from live data; onchain sections
marked UNKNOWN (keyless tier 401s on /onchain/*, verified 2026-12-04).
"""

import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dd_agent import CoinGecko, build_memo

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
MEMOS = os.path.join(HERE, "memos")
TOKENS = [
    ("sol", "SOL"),
    ("jup", "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN"),
    ("bonk", "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"),
]


def raw_get(client, path, params, slug, name):
    data = client.get(path, params)
    if data is not None:
        with open(os.path.join(RAW, f"{slug}_{name}.json"), "w") as f:
            json.dump(data, f, indent=2)
    return data


def main():
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(MEMOS, exist_ok=True)
    log = []
    for slug, token in TOKENS:
        print(f"=== {slug}: {token}", flush=True)
        client = CoinGecko()  # no key on purpose: free-tier test
        try:
            memo = build_memo(client, token)
        except Exception as e:
            log.append(f"{slug}: MEMO FAILED — {e}")
            print(f"  FAILED: {e}", flush=True)
            continue
        with open(os.path.join(MEMOS, f"{slug}.md"), "w") as f:
            f.write(memo.to_markdown())
        # Save raw responses for the main free endpoints (audit trail).
        raw_get(client, f"/coins/{memo.coin_id}",
                {"localization": "false", "tickers": "false",
                 "market_data": "true", "community_data": "false",
                 "developer_data": "false"}, slug, "coin")
        raw_get(client, f"/coins/{memo.coin_id}/market_chart",
                {"vs_currency": "usd", "days": "7"}, slug, "market_chart_7d")
        raw_get(client, f"/coins/{memo.coin_id}/tickers",
                {"order": "volume_desc"}, slug, "tickers")
        raw_get(client, "/coins/markets",
                {"vs_currency": "usd", "ids": memo.coin_id,
                 "price_change_percentage": "24h,7d"}, slug, "markets")
        # Onchain attempt is recorded inside the memo's call list; save it too.
        raw_get(client, "/onchain/networks/solana/tokens/"
                + (memo.solana_address or "So11111111111111111111111111111111111111112"),
                None, slug, "onchain_token_attempt")
        ok = [c for c in memo.calls if c.status == "ok"]
        failed = [c for c in memo.calls if c.status != "ok"]
        line = (f"{slug}: verdict={memo.verdict} | calls ok={len(ok)} "
                f"failed/skipped={len(failed)} | "
                f"failed: {'; '.join(c.endpoint + ' ' + c.detail[:80] for c in failed) or 'none'}")
        log.append(line)
        print("  " + line, flush=True)
    with open(os.path.join(HERE, "test_log.md"), "w") as f:
        f.write("# Test log — live CoinGecko API, no key\n\n")
        f.write("Run: `python3 tests/run_tests.py`, 2026-12-04, keyless tier.\n\n")
        for line in log:
            f.write(f"- {line}\n")
        f.write("\nRaw responses in `tests/raw/`, memos in `tests/memos/`.\n")
    print("Done. See tests/test_log.md")


if __name__ == "__main__":
    main()
