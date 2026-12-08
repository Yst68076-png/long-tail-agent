#!/usr/bin/env python3
"""Offline tests for comparable-category and peer selection.

Run: python3 tests/test_comparables.py
No network and no API key are used.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dd_agent import choose_comparable_category, select_comparables


def row(coin_id, symbol, market_cap, price=1.0):
    return {
        "id": coin_id,
        "symbol": symbol,
        "name": coin_id,
        "market_cap": market_cap,
        "current_price": price,
        "price_change_percentage_24h": 0.0,
    }


def main():
    bonk_categories = [
        "BNB Chain Ecosystem", "Solana Ecosystem", "Meme", "Dog-Themed",
        "Solana Meme", "GMCI Meme Index",
    ]
    assert choose_comparable_category(bonk_categories) == "Solana Meme"

    jup_categories = [
        "Decentralized Exchange (DEX)", "Exchange-based Tokens",
        "Decentralized Finance (DeFi)", "Perpetuals", "Solana Ecosystem",
        "Dex Aggregator",
    ]
    assert choose_comparable_category(jup_categories) == "Dex Aggregator"

    sol_categories = [
        "Smart Contract Platform", "Solana Ecosystem", "Layer 1 (L1)",
        "Coinbase 50 Index",
    ]
    assert choose_comparable_category(sol_categories) == "Smart Contract Platform"
    assert choose_comparable_category(["Solana Ecosystem"]) == "Solana Ecosystem"
    assert choose_comparable_category([]) is None

    rows = [
        row("bonk", "bonk", 100),
        row("tether", "usdt", 10_000, 1.0),
        row("usd-coin", "usdc", 9_000, 1.0),
        row("huge", "huge", 5_000, 20.0),
        row("near-high", "near", 130, 2.0),
        row("near-low", "low", 80, 0.5),
        row("ordinary-one-dollar", "one", 110, 1.0),
    ]
    peers = select_comparables(rows, "bonk", 100, "Solana Meme", limit=3)
    assert [peer["id"] for peer in peers] == [
        "ordinary-one-dollar", "near-low", "near-high"
    ], peers

    stable_peers = select_comparables(
        rows, "tether", 10_000, "Stablecoins", limit=2)
    assert [peer["id"] for peer in stable_peers] == ["usd-coin", "huge"]

    fallback = select_comparables(rows, "bonk", None, "Solana Meme", limit=2)
    assert [peer["id"] for peer in fallback] == ["huge", "near-high"]

    print("comparables tests passed")


if __name__ == "__main__":
    main()
