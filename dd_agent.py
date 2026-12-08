"""Token Due-Diligence Agent — Long Tail: AI Agents with CoinGecko Data.

Builds a short due-diligence memo for a Solana token from LIVE CoinGecko
API data. Every figure in the memo comes from an API response made during
the run; nothing is invented. If a figure cannot be fetched, the memo says
so explicitly instead of guessing.

Python 3.10+ standard library only — no pip installs, no API keys required
to run the free-tier path.

API tiers (see README.md for the full table):
  * No key (keyless / public API): /search, /coins/{id}, /coins/markets,
    /coins/{id}/market_chart, /coins/{id}/tickers, /simple/token_price,
    /coins/list?include_platform=true. These all worked on 2026-12-04.
  * With COINGECKO_API_KEY (free Demo key, header x-cg-demo-api-key):
    the /onchain/* endpoints unlock: token data, top pools, token info
    (mint/freeze authority, GT score, holder distribution).
  * Analyst plan and above only: /onchain/.../top_holders.
    Attempted and recorded; if the key does not cover it the memo says
    "holder concentration: UNKNOWN (needs Analyst+)".

Solana: network id "solana" on every onchain call; the token's Solana
contract address is taken from the coin's `platforms.solana` field or from
the user's input address and validated as base58, 32-44 chars.
No wallet, no transaction, no real money is ever involved.
"""

from __future__ import annotations

import json
import math
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone

PUBLIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"
USER_AGENT = "long-tail-due-diligence-agent/0.1 (Superteam Earn Long Tail hackathon)"
# Keyless public API is rate-limited; 2 s between calls keeps us under it.
FREE_DELAY = 2.0
KEYED_DELAY = 0.6

BASE58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")

# Known native/wrapped SOL handling: SOL has no Solana contract address
# in CoinGecko's `platforms` map (it IS the native asset). Its wrapped
# form is the well-known SPL mint below.
WRAPPED_SOL = "So11111111111111111111111111111111111111112"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def is_solana_address(s: str) -> bool:
    return 32 <= len(s) <= 44 and all(c in BASE58 for c in s)


@dataclass
class CallRecord:
    endpoint: str
    status: str  # "ok" | "failed" | "skipped (needs key)" | "skipped (needs Analyst+)"
    detail: str = ""
    value_summary: str = ""


@dataclass
class Memo:
    coin_id: str
    name: str
    symbol: str
    solana_address: str | None
    input_raw: str
    generated_at: str
    sections: list = field(default_factory=list)  # (heading, body markdown)
    sources: list = field(default_factory=list)  # (figure, endpoint, value)
    calls: list = field(default_factory=list)  # CallRecord
    warnings: list = field(default_factory=list)
    verdict: str = "UNKNOWN"
    verdict_reasons: list = field(default_factory=list)

    def to_markdown(self) -> str:
        out = [f"# Due-Diligence Memo: {self.name} ({self.symbol})",
               "",
               f"_Generated {self.generated_at} by the Token Due-Diligence Agent. "
               "Every figure below was read from a live CoinGecko API response "
               "during this run. Figures that could not be fetched are marked "
               "UNKNOWN — never guessed._",
               "",
               f"- CoinGecko coin id: `{self.coin_id}`",
               f"- Solana contract address: `{self.solana_address or 'n/a (native SOL)'}`",
               f"- Input: `{self.input_raw}`",
               "",
               f"## Verdict: {self.verdict}",
               ""]
        for r in self.verdict_reasons:
            out.append(f"- {r}")
        out.append("")
        out.append("> **Not financial advice.** This memo is a data summary for "
                  "research. It does not recommend buying, selling or holding "
                  "anything, and it cannot see off-chain facts (team, audits, "
                  "private agreements) that also matter.")
        out.append("")
        for heading, body in self.sections:
            out.append(f"## {heading}")
            out.append("")
            out.append(body)
            out.append("")
        out.append("## Sources — every figure traced")
        out.append("")
        out.append("| Figure | Endpoint | Value as returned |")
        out.append("|---|---|---|")
        for fig, ep, val in self.sources:
            out.append(f"| {fig} | `{ep}` | {val} |")
        out.append("")
        out.append("## API calls made (audit trail)")
        out.append("")
        for c in self.calls:
            out.append(f"- `{c.endpoint}` — {c.status}"
                       + (f" — {c.detail}" if c.detail else ""))
        out.append("")
        if self.warnings:
            out.append("## Warnings / limits")
            out.append("")
            for w in self.warnings:
                out.append(f"- {w}")
            out.append("")
        out.append("_Data by CoinGecko API._")
        return "\n".join(out)


class CoinGecko:
    """Minimal CoinGecko API client. Stdlib only."""

    def __init__(self, api_key: str | None = None, key_type: str = "demo",
                 delay: float | None = None):
        self.api_key = (api_key or "").strip() or None
        self.key_type = key_type.lower()
        if self.api_key and self.key_type == "pro":
            self.base = PRO_BASE
            self.header = "x-cg-pro-api-key"
        else:
            self.base = PUBLIC_BASE
            self.header = "x-cg-demo-api-key"
        self.delay = delay if delay is not None else (
            KEYED_DELAY if self.api_key else FREE_DELAY)
        self.calls: list[CallRecord] = []
        self._last = 0.0

    def _throttle(self):
        wait = self.delay - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()

    def get(self, path: str, params: dict | None = None,
            needs_key: bool = False, needs_analyst: bool = False):
        """Returns parsed JSON, or None on failure. Records every attempt."""
        label = path + ("?" + urllib.parse.urlencode(params) if params else "")
        if needs_key and not self.api_key:
            self.calls.append(CallRecord(label, "skipped (needs key)",
                                         "No COINGECKO_API_KEY set"))
            return None
        if needs_analyst and not self.api_key:
            self.calls.append(CallRecord(label, "skipped (needs Analyst+)",
                                         "Top-holders needs Analyst plan or above"))
            return None
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if self.api_key:
            headers[self.header] = self.api_key
        for attempt in range(3):
            self._throttle()
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.loads(r.read().decode())
                self.calls.append(CallRecord(label, "ok",
                                             f"HTTP {r.status}"))
                return data
            except urllib.error.HTTPError as e:
                body = e.read().decode()[:300]
                if e.code == 429 and attempt < 2:
                    time.sleep(30 * (attempt + 1))
                    continue
                self.calls.append(CallRecord(
                    label, "failed",
                    f"HTTP {e.code}: {body[:200]}"))
                return None
            except Exception as e:  # network / JSON errors
                self.calls.append(CallRecord(label, "failed", str(e)[:200]))
                return None
        return None

    def category_id(self, display_name: str):
        """Map a category display name to its /coins/markets id.

        /coins/{id} returns display names ("Decentralized Exchange (DEX)")
        while /coins/markets needs the id ("decentralized-exchange").
        Fetched once per client from /coins/categories and cached.
        Returns None if the name is not in the list.
        """
        if not hasattr(self, "_cat_map"):
            data = self.get("/coins/categories", {"order": "market_cap_desc"})
            self._cat_map = {}
            if data:
                for c in data:
                    self._cat_map[c.get("name", "")] = c.get("id")
        return self._cat_map.get(display_name)


# ---------------------------------------------------------------- resolution

def resolve_input(client: CoinGecko, raw: str, cache_dir: str = ".cache"):
    """Resolve a ticker or a Solana address to (coin_id, solana_address).

    Returns (coin_id, solana_address, notes list). Raises ValueError if
    it cannot be resolved from live data.
    """
    raw = raw.strip()
    notes = []
    if raw.lower() in ("sol", "solana") or raw == WRAPPED_SOL:
        return "solana", WRAPPED_SOL, [
            "Native asset SOL (wrapped mint So111...). No SPL contract "
            "authority applies — mint/freeze checks are not applicable."]
    if is_solana_address(raw):
        if raw == WRAPPED_SOL:
            return "solana", WRAPPED_SOL, ["Wrapped SOL mint; native asset is SOL."]
        # Address -> coin id via /coins/list?include_platform=true (free).
        data = client.get("/coins/list", {"include_platform": "true"})
        if data:
            for c in data:
                if c.get("platforms", {}).get("solana") == raw:
                    return c["id"], raw, [
                        f"Address matched coin id `{c['id']}` via "
                        "/coins/list?include_platform=true."]
            raise ValueError(
                f"Solana address {raw} is not in CoinGecko's coin list "
                "(unknown / unlisted token). Try the ticker instead.")
        raise ValueError("Could not fetch /coins/list to resolve the address.")
    # Ticker / name: /search, prefer an exact symbol match.
    data = client.get("/search", {"query": raw})
    if not data or not data.get("coins"):
        raise ValueError(f"No CoinGecko coin found for '{raw}'.")
    want = raw.lower()
    exact = [c for c in data["coins"]
             if c.get("symbol", "").lower() == want]
    pick = exact[0] if exact else data["coins"][0]
    if not exact:
        notes.append(f"No exact symbol match for '{raw}'; using top search "
                     f"result {pick['name']} ({pick['symbol']}). Verify this "
                     "is the token you meant.")
    coin_id = pick["id"]
    # Solana address from the coin record.
    coin = client.get(f"/coins/{coin_id}",
                      {"localization": "false", "tickers": "false",
                       "market_data": "false", "community_data": "false",
                       "developer_data": "false"})
    addr = None
    if coin:
        addr = (coin.get("platforms") or {}).get("solana") or None
        if addr:
            notes.append(f"Solana contract address from /coins/{coin_id}: {addr}.")
        else:
            notes.append(f"Coin `{coin_id}` has no Solana contract address in "
                         "CoinGecko (it may not be a Solana token).")
    return coin_id, addr, notes


# ---------------------------------------------------------------- comparables

_STABLECOIN_IDS = {
    "tether", "usd-coin", "dai", "usds", "ethena-usde", "first-digital-usd",
    "paypal-usd", "true-usd", "usdd", "frax", "liquity-usd", "gho",
    "mountain-protocol-usdm", "usual-usd", "resolv-usd",
}
_STABLECOIN_SYMBOLS = {
    "USDT", "USDC", "DAI", "USDS", "USDE", "FDUSD", "PYUSD", "TUSD",
    "USDD", "FRAX", "LUSD", "GHO", "USDM", "USD0", "USR",
}


def _is_stablecoin(row: dict) -> bool:
    """Conservative stablecoin check for comparable filtering.

    Known ids/symbols always count. A USD-looking symbol trading within
    five cents of $1 also counts; price alone never does, so an ordinary
    token that happens to trade near $1 is not silently removed.
    """
    if row.get("id") in _STABLECOIN_IDS:
        return True
    symbol = str(row.get("symbol") or "").upper()
    if symbol in _STABLECOIN_SYMBOLS:
        return True
    price = row.get("current_price")
    return ("USD" in symbol and isinstance(price, (int, float))
            and 0.95 <= float(price) <= 1.05)


def choose_comparable_category(categories: list[str]) -> str | None:
    """Pick the most informative category for peer comparison.

    Broad ecosystem/index/portfolio buckets make nearly every Solana token
    compare against USDT, USDC, and SOL. Prefer a functional or thematic
    category (DEX, Solana Meme, Layer 1, ...), while keeping Solana
    Ecosystem as a fallback when nothing more specific is listed.
    """
    if not categories:
        return None

    def score(name: str) -> int:
        low = name.lower()
        value = 0
        if name == "Solana Meme":
            value += 100
        if "dex aggregator" in low:
            value += 85
        if "decentralized exchange" in low or low.endswith("(dex)"):
            value += 80
        if "smart contract platform" in low:
            value += 75
        if "layer 1" in low:
            value += 70
        if "perpetual" in low:
            value += 65
        if "meme" in low:
            value += 60
        if "dog-themed" in low or "cat-themed" in low:
            value += 55
        if "decentralized finance" in low or "(defi)" in low:
            value += 50
        if "launchpad" in low:
            value += 45
        if "stablecoin" in low:
            value += 90
        if "ecosystem" in low:
            value -= 25 if name == "Solana Ecosystem" else 80
        if "index" in low or "holdings" in low or "portfolio" in low:
            value -= 100
        if name == "Made in USA":
            value -= 60
        if "exchange-based" in low:
            value -= 10
        return value

    # max() keeps the first category on ties, preserving CoinGecko order.
    return max(categories, key=score)


def select_comparables(rows: list[dict], coin_id: str,
                       subject_market_cap, category_name: str,
                       limit: int = 5) -> list[dict]:
    """Select same-category peers closest in market cap to the subject.

    Stablecoins are removed unless the subject itself is in a stablecoin
    category. When the subject market cap is unavailable, fall back to the
    API's market-cap-descending order rather than inventing a ranking.
    """
    subject_is_stablecoin = "stablecoin" in category_name.lower()
    peers = [row for row in rows
             if row.get("id") != coin_id
             and (subject_is_stablecoin or not _is_stablecoin(row))]
    try:
        subject_cap = float(subject_market_cap)
    except (TypeError, ValueError):
        subject_cap = 0.0
    if subject_cap > 0:
        def distance(row):
            cap = row.get("market_cap")
            if not isinstance(cap, (int, float)) or cap <= 0:
                return float("inf")
            return abs(math.log(float(cap) / subject_cap))
        peers.sort(key=distance)
    return peers[:limit]


# ---------------------------------------------------------------- memo build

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
    # Small prices: plain decimals, never scientific notation.
    s = f"{x:.10f}".rstrip("0").rstrip(".")
    return f"${s}"


def _pct(x):
    if x is None:
        return "unknown"
    try:
        return f"{float(x):+.2f}%"
    except (TypeError, ValueError):
        return "unknown"


def build_memo(client: CoinGecko, raw_input: str) -> Memo:
    memo_calls_before = len(client.calls)
    coin_id, sol_addr, notes = resolve_input(client, raw_input)
    memo = Memo(coin_id=coin_id, name=coin_id, symbol="",
                solana_address=sol_addr, input_raw=raw_input,
                generated_at=now_utc())
    memo.warnings.extend(notes)

    # --- core coin record + markets (free tier) -------------------------
    coin = client.get(f"/coins/{coin_id}",
                      {"localization": "false", "tickers": "false",
                       "market_data": "true", "community_data": "false",
                       "developer_data": "false"})
    if not coin:
        raise ValueError(f"Could not fetch /coins/{coin_id}.")
    memo.name = coin.get("name", coin_id)
    memo.symbol = (coin.get("symbol") or "").upper()
    md = coin.get("market_data") or {}
    cats = coin.get("categories") or []
    price = md.get("current_price", {}).get("usd")
    mcap = md.get("market_cap", {}).get("usd")
    fdv = md.get("fully_diluted_valuation", {}).get("usd")
    vol24 = md.get("total_volume", {}).get("usd")
    chg24 = md.get("price_change_percentage_24h")
    chg7 = md.get("price_change_percentage_7d")
    chg30 = md.get("price_change_percentage_30d")
    ath = md.get("ath", {}).get("usd")
    ath_chg = md.get("ath_change_percentage", {}).get("usd")
    supply_circ = md.get("circulating_supply")
    supply_total = md.get("total_supply")
    memo.sources += [
        ("Current price (USD)", f"GET /coins/{coin_id} (market_data.current_price.usd)",
         _fmt_usd(price)),
        ("Market cap", f"GET /coins/{coin_id} (market_data.market_cap.usd)", _fmt_usd(mcap)),
        ("Fully diluted valuation", f"GET /coins/{coin_id} (market_data.fully_diluted_valuation.usd)", _fmt_usd(fdv)),
        ("24h volume", f"GET /coins/{coin_id} (market_data.total_volume.usd)", _fmt_usd(vol24)),
        ("24h change", f"GET /coins/{coin_id} (market_data.price_change_percentage_24h)", _pct(chg24)),
        ("7d change", f"GET /coins/{coin_id} (market_data.price_change_percentage_7d)", _pct(chg7)),
        ("Categories", f"GET /coins/{coin_id} (categories)", ", ".join(cats) or "none listed"),
    ]
    memo.sections.append(("Price & market", (
        f"- **Price:** {_fmt_usd(price)}  |  **24h:** {_pct(chg24)}  |  "
        f"**7d:** {_pct(chg7)}  |  **30d:** {_pct(chg30)}\n"
        f"- **Market cap:** {_fmt_usd(mcap)}  |  **FDV:** {_fmt_usd(fdv)}\n"
        f"- **24h volume:** {_fmt_usd(vol24)}\n"
        f"- **All-time high:** {_fmt_usd(ath)} ({_pct(ath_chg)} from ATH)\n"
        f"- **Circulating supply:** "
        f"{f'{float(supply_circ):,.0f}' if supply_circ else 'unknown'}  |  "
        f"**Total supply:** {f'{float(supply_total):,.0f}' if supply_total else 'unknown'}\n"
        f"- **Categories:** {', '.join(cats) if cats else 'none listed'}"
    )))

    # --- 7-day price history (free tier) --------------------------------
    chart = client.get(f"/coins/{coin_id}/market_chart",
                       {"vs_currency": "usd", "days": "7"})
    if chart and chart.get("prices"):
        pts = chart["prices"]
        first, last = pts[0][1], pts[-1][1]
        hi = max(p[1] for p in pts)
        lo = min(p[1] for p in pts)
        chg = (last - first) / first * 100 if first else None
        memo.sources.append(
            ("7d price range", f"GET /coins/{coin_id}/market_chart?days=7",
             f"low {_fmt_usd(lo)}, high {_fmt_usd(hi)}, {len(pts)} points"))
        memo.sections.append(("7-day price history", (
            f"- 7d move (first to last chart point): {_pct(chg)}\n"
            f"- 7d low: {_fmt_usd(lo)}  |  7d high: {_fmt_usd(hi)}\n"
            f"- Chart points returned: {len(pts)} (hourly, USD)"
        )))
    else:
        memo.sections.append(("7-day price history",
                              "- UNKNOWN — /market_chart returned no data."))
        memo.warnings.append("7-day chart unavailable in this run.")

    # --- top trading venues / DEX tickers (free tier) --------------------
    tick = client.get(f"/coins/{coin_id}/tickers",
                      {"order": "volume_desc"})
    dex_rows = []
    if tick and tick.get("tickers"):
        for t in tick["tickers"][:10]:
            mkt = (t.get("market") or {}).get("name", "?")
            base, tgt = t.get("base", "?"), t.get("target", "?")
            vol = (t.get("converted_volume") or {}).get("usd")
            dex_rows.append((mkt, base, tgt, vol))
        memo.sources.append(
            ("Top venue by 24h volume",
             f"GET /coins/{coin_id}/tickers?order=volume_desc",
             f"{dex_rows[0][0]} {dex_rows[0][1]}/{dex_rows[0][2]} "
             f"({_fmt_usd(dex_rows[0][3])})" if dex_rows else "none"))
        body = "\n".join(
            f"- {m} — {b}/{t}: 24h volume {_fmt_usd(v)}"
            for m, b, t, v in dex_rows[:5])
        memo.sections.append(("Where it trades (top venues by 24h volume)", body))
    else:
        memo.sections.append(("Where it trades (top venues by 24h volume)",
                              "- UNKNOWN — /tickers returned no data."))
        memo.warnings.append("Ticker/venue data unavailable in this run.")

    # --- comparables: informative category, nearest-size peers -----------
    # /coins/markets takes a category *id* (slug), while /coins/{id} returns
    # display names. Broad ecosystem buckets are dominated by stablecoins
    # and SOL, so choose a functional/thematic category when one exists and
    # rank peers by market-cap proximity instead of raw size.
    comp_body = "- No category listed, so no comparables could be pulled."
    if cats:
        cat_name = choose_comparable_category(cats)
        cat_slug = client.category_id(cat_name)
        if not cat_slug:
            comp_body = (f"- UNKNOWN — category `{cat_name}` has no id in "
                         "/coins/categories, so comparables could not be pulled.")
            memo.warnings.append(f"Category id not found for '{cat_name}'.")
        else:
            mk = client.get("/coins/markets",
                            {"vs_currency": "usd", "category": cat_slug,
                             "order": "market_cap_desc", "per_page": "50",
                             "price_change_percentage": "24h"})
            if mk:
                rows = select_comparables(mk, coin_id, mcap, cat_name)
                memo.sources.append(
                    ("Comparables category",
                     "GET /coins/markets?category=<selected category>&per_page=50",
                     f"{cat_name} (id {cat_slug}): " + ", ".join(
                         f"{c['symbol'].upper()} ({_fmt_usd(c.get('current_price'))})"
                         for c in rows) if rows else "none"))
                if rows:
                    def peer_line(c):
                        ratio = ""
                        cap = c.get("market_cap")
                        if (isinstance(cap, (int, float)) and cap > 0
                                and isinstance(mcap, (int, float)) and mcap > 0):
                            ratio = f" ({float(cap) / float(mcap):.2f}x this token)"
                        return (
                            f"- **{c['name']} ({c['symbol'].upper()})** — "
                            f"price {_fmt_usd(c.get('current_price'))}, "
                            f"mkt cap {_fmt_usd(cap)}{ratio}, "
                            f"24h {_pct(c.get('price_change_percentage_24h'))}")
                    comp_body = (
                        f"Same category (`{cat_name}`), nearest peers by "
                        "market cap (stablecoins excluded unless this is a "
                        "stablecoin category):\n"
                        + "\n".join(peer_line(c) for c in rows))
                else:
                    comp_body = (
                        f"- UNKNOWN — category `{cat_name}` returned no "
                        "non-stablecoin peers in the first 50 rows.")
                    memo.warnings.append(
                        f"No usable comparables returned for '{cat_name}'.")
            else:
                comp_body = (f"- UNKNOWN — comparables lookup failed for category "
                             f"`{cat_name}` (id `{cat_slug}`); the markets call "
                             "returned an error. See API calls below.")
    memo.sections.append(("Same-category comparables", comp_body))

    # --- onchain: Solana pools, token data, token info (needs key) ------
    onchain = {"token": None, "pools": None, "info": None, "holders": None}
    if sol_addr:
        onchain["token"] = client.get(
            f"/onchain/networks/solana/tokens/{sol_addr}", needs_key=True)
        onchain["pools"] = client.get(
            f"/onchain/networks/solana/tokens/{sol_addr}/pools",
            needs_key=True)
        onchain["info"] = client.get(
            f"/onchain/networks/solana/tokens/{sol_addr}/info",
            needs_key=True)
        onchain["holders"] = client.get(
            f"/onchain/networks/solana/tokens/{sol_addr}/top_holders",
            {"holders": "10"}, needs_key=True, needs_analyst=True)
    else:
        memo.warnings.append(
            "No Solana contract address, so onchain (Solana) lookups were "
            "not attempted. This is expected for native SOL.")

    tok = (onchain["token"] or {}).get("data", {}).get("attributes") if onchain["token"] else None
    if tok:
        memo.sources += [
            ("Onchain price (USD)", "GET /onchain/networks/solana/tokens/{address}",
             _fmt_usd(tok.get("price_usd"))),
            ("Onchain total reserve (liquidity, USD)",
             "GET /onchain/networks/solana/tokens/{address}",
             _fmt_usd(tok.get("total_reserve_in_usd"))),
            ("Onchain 24h volume (USD)",
             "GET /onchain/networks/solana/tokens/{address}",
             _fmt_usd((tok.get("volume_usd") or {}).get("h24"))),
            ("Onchain FDV (USD)", "GET /onchain/networks/solana/tokens/{address}",
             _fmt_usd(tok.get("fdv_usd"))),
        ]
        memo.sections.append(("Onchain — Solana (CoinGecko onchain API)", (
            f"- **Onchain price:** {_fmt_usd(tok.get('price_usd'))}\n"
            f"- **Total reserve across pools (liquidity):** {_fmt_usd(tok.get('total_reserve_in_usd'))}\n"
            f"- **24h onchain volume:** {_fmt_usd((tok.get('volume_usd') or {}).get('h24'))}\n"
            f"- **FDV (onchain):** {_fmt_usd(tok.get('fdv_usd'))}  |  "
            f"**Market cap (onchain):** {_fmt_usd(tok.get('market_cap_usd'))}\n"
            f"- **Total supply (onchain):** {tok.get('normalized_total_supply') or 'unknown'}"
        )))
    else:
        memo.sections.append(("Onchain — Solana (CoinGecko onchain API)", (
            "- UNKNOWN — onchain token data needs a CoinGecko API key "
            "(free Demo key works; see README). Without a key the endpoint "
            "returns HTTP 401, verified 2026-12-04. Free-tier figures above "
            "still apply; pool-level liquidity is the gap."
        )))
        memo.warnings.append("Onchain token data unavailable without an API key.")

    pools = onchain["pools"]
    pool_rows = []
    if pools and pools.get("data"):
        for p in pools["data"][:5]:
            a = p.get("attributes", {})
            pool_rows.append(a)
        memo.sources.append(
            ("Top Solana pool",
             "GET /onchain/networks/solana/tokens/{address}/pools",
             f"{pool_rows[0].get('name', '?')} — reserve "
             f"{_fmt_usd(pool_rows[0].get('reserve_in_usd'))}" if pool_rows else "none"))
        memo.sections.append(("Top Solana pools", "\n".join(
            f"- **{a.get('name', '?')}** ({a.get('dex_id', '?')}) — "
            f"reserve {_fmt_usd(a.get('reserve_in_usd'))}, "
            f"24h volume {_fmt_usd((a.get('volume_usd') or {}).get('h24'))}, "
            f"created {str(a.get('pool_created_at', '?'))[:10]}"
            for a in pool_rows)))
    else:
        memo.sections.append(("Top Solana pools", (
            "- UNKNOWN — top-pools endpoint needs a CoinGecko API key "
            "(free Demo key works). Pool age and per-pool liquidity are the gap."
        )))

    info = (onchain["info"] or {}).get("data", {}).get("attributes") if onchain["info"] else None
    if info:
        mint = info.get("mint_authority")
        freeze = info.get("freeze_authority")
        gt = info.get("gt_score")
        holders = info.get("holders") or {}
        memo.sources += [
            ("Mint authority", "GET /onchain/.../tokens/{address}/info", str(mint)),
            ("Freeze authority", "GET /onchain/.../tokens/{address}/info", str(freeze)),
            ("GT score", "GET /onchain/.../tokens/{address}/info", str(gt)),
        ]
        memo.sections.append(("Security flags (Token Info)", (
            f"- **Mint authority:** {mint}\n"
            f"- **Freeze authority:** {freeze}\n"
            f"- **GeckoTerminal score:** {gt}\n"
            f"- **Holder snapshot (from Token Info):** {json.dumps(holders)[:400] if holders else 'not returned'}"
        )))
    else:
        memo.sections.append(("Security flags (Token Info)", (
            "- UNKNOWN — Token Info needs a CoinGecko API key. "
            "Mint authority, freeze authority and GT score cannot be "
            "verified on the free keyless tier. Do not assume they are safe."
        )))
        if sol_addr and sol_addr != WRAPPED_SOL:
            memo.warnings.append(
                "Mint/freeze authority UNKNOWN without an API key — "
                "treat as an open risk, not as a pass.")

    holders = onchain["holders"]
    if holders and (holders.get("data") or {}).get("attributes", {}).get("holders"):
        hs = holders["data"]["attributes"]["holders"]
        top10 = sum(float(h.get("percentage", 0) or 0) for h in hs[:10])
        memo.sources.append(
            ("Top-10 holders share", "GET /onchain/.../tokens/{address}/top_holders",
             f"{top10:.2f}% across {len(hs)} holders returned"))
        body = (f"- **Top-10 holders own:** {top10:.2f}% of supply\n"
                + "\n".join(
                    f"  - #{h.get('rank')} `{str(h.get('address', ''))[:12]}…` — "
                    f"{h.get('percentage')}%"
                    for h in hs[:5]))
        memo.sections.append(("Holder concentration (top holders)", body))
    else:
        memo.sections.append(("Holder concentration (top holders)", (
            "- UNKNOWN — the top-holders endpoint needs an Analyst plan or "
            "above (verified in CoinGecko docs, 2026-12-04). A free Demo key "
            "does not unlock it. Holder concentration is therefore the "
            "biggest open gap in this memo."
        )))
        if sol_addr and sol_addr != WRAPPED_SOL:
            memo.warnings.append(
                "Holder concentration UNKNOWN (Analyst+ endpoint).")

    # --- verdict: rule-based, every reason cites a fetched figure --------
    reasons, risk = [], 0
    if mcap and vol24:
        ratio = vol24 / mcap if mcap else 0
        reasons.append(f"24h volume is {ratio:.1%} of market cap "
                       f"({ _fmt_usd(vol24)} / {_fmt_usd(mcap)}).")
        if ratio < 0.02:
            risk += 2
            reasons.append("Thin turnover for its size — exiting a position "
                           "may move the price.")
    if chg7 is not None and abs(float(chg7)) > 30:
        risk += 1
        reasons.append(f"7d move of {_pct(chg7)} is large — momentum cuts both ways.")
    is_spl_token = bool(sol_addr and sol_addr != WRAPPED_SOL)
    if info:
        if str(info.get("mint_authority")).lower() not in ("no", "none", "null", ""):
            risk += 2
            reasons.append(f"Mint authority is live ({info.get('mint_authority')}) — "
                           "new supply can be created.")
        if str(info.get("freeze_authority")).lower() not in ("no", "none", "null", ""):
            risk += 2
            reasons.append(f"Freeze authority is live ({info.get('freeze_authority')}) — "
                           "accounts can be frozen.")
        if info.get("mint_authority") in ("no", None) and info.get("freeze_authority") in ("no", None):
            reasons.append("Mint and freeze authorities are reported as revoked "
                           "('no') by Token Info — a positive, not a guarantee.")
    elif is_spl_token:
        risk += 1
        reasons.append("Mint/freeze authority could not be verified "
                       "(needs API key) — open risk, not a pass.")
    else:
        reasons.append("Native SOL: no SPL mint/freeze authority applies, so "
                       "that check is skipped (not a pass or a fail).")
    if not onchain["holders"] and is_spl_token:
        risk += 1
        reasons.append("Holder concentration could not be verified "
                       "(Analyst+ endpoint) — a whale-heavy supply would not show here.")
    elif not onchain["holders"]:
        reasons.append("Holder concentration not checked for native SOL "
                       "(top-holders is an SPL-token endpoint).")
    if tok and tok.get("total_reserve_in_usd"):
        liq = float(tok["total_reserve_in_usd"])
        reasons.append(f"Onchain liquidity (total reserve): {_fmt_usd(liq)}.")
        if liq < 100_000:
            risk += 2
            reasons.append("Onchain liquidity under $100k — high slippage risk.")
    if not reasons:
        reasons.append("No strong signals either way from the data fetched.")
    memo.verdict_reasons = reasons
    memo.verdict = ("HIGH RISK" if risk >= 4 else
                    "MEDIUM RISK" if risk >= 2 else "LOW RISK (on fetched data only)")
    memo.verdict_reasons.append(
        f"Risk points: {risk} (rule-based tally; see README for the rules). "
        "This verdict only covers what the fetched data shows.")
    memo.calls = client.calls[memo_calls_before:]
    return memo


def run(raw_input: str, api_key: str | None = None, key_type: str = "demo"):
    client = CoinGecko(api_key=api_key, key_type=key_type)
    return build_memo(client, raw_input)
