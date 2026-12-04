#!/usr/bin/env python3
"""CLI for the Token Due-Diligence Agent.

Usage:
    python3 agent.py SOL
    python3 agent.py bonk
    python3 agent.py DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
    python3 agent.py JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN --out memo.md
    python3 agent.py SOL --json --out memo.json

Monitor mode — poll on a schedule and alert on thresholds (v2):
    python3 agent.py monitor --token BONK --interval 300 --polls 4 \
        --alerts monitor.log --price-above 0.000002 --chg24-below -10
    python3 agent.py monitor --token SOL --interval 60 --polls 2 \
        --alerts tests/monitor_test.log --price-above 1
    See monitor.py for the full threshold list. A failed poll is logged
    and never turned into a fabricated alert.

With a CoinGecko API key (free Demo key), onchain data unlocks:
    COINGECKO_API_KEY=<demo key> python3 agent.py BONK
    COINGECKO_API_KEY=<pro key> COINGECKO_API_KEY_TYPE=pro python3 agent.py BONK

No key is ever written to disk by this tool. Never put a key in a memo,
a log file, or a commit.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dd_agent import run


def main():
    # Monitor subcommand: `python3 agent.py monitor --token BONK ...`
    if len(sys.argv) > 1 and sys.argv[1] == "monitor":
        import monitor as monitor_mod
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        return monitor_mod.main()
    p = argparse.ArgumentParser(
        description="Token Due-Diligence Agent — memo for a Solana token "
                    "from live CoinGecko API data.")
    p.add_argument("token", help="Ticker (e.g. SOL, BONK) or Solana token address")
    p.add_argument("--out", help="Write the memo to this file (default: stdout)")
    p.add_argument("--json", action="store_true",
                   help="Also print the raw structured result as JSON "
                        "(figures only, no keys)")
    args = p.parse_args()

    key = os.environ.get("COINGECKO_API_KEY")
    key_type = os.environ.get("COINGECKO_API_KEY_TYPE", "demo")
    if key:
        print(f"[info] CoinGecko API key present ({key_type}); "
              "onchain endpoints enabled.", file=sys.stderr)
    else:
        print("[info] No COINGECKO_API_KEY — free keyless tier only. "
              "Onchain pools / security flags will be UNKNOWN; "
              "see README for how to add a free Demo key.",
              file=sys.stderr)
    try:
        memo = run(args.token, api_key=key, key_type=key_type)
    except ValueError as e:
        print(f"[error] {e}", file=sys.stderr)
        return 2

    text = memo.to_markdown()
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"[info] Memo written to {args.out}", file=sys.stderr)
    else:
        print(text)
    if args.json:
        print(json.dumps({
            "coin_id": memo.coin_id, "name": memo.name,
            "symbol": memo.symbol, "solana_address": memo.solana_address,
            "verdict": memo.verdict, "verdict_reasons": memo.verdict_reasons,
            "warnings": memo.warnings,
            "sources": memo.sources,
        }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
