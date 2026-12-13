# Token Due-Diligence Agent

**Long Tail: AI Agents with CoinGecko Data** — Superteam Earn / CoinGecko hackathon, built 2026-12-04 (build window 1–15 Dec 2026).

Give it a ticker or a Solana token address. It gathers live market and
onchain data from the CoinGecko API and writes a short due-diligence memo
in which **every figure is traced to the API response it came from**.
Figures it cannot fetch are marked UNKNOWN — never guessed.

```bash
python3 agent.py SOL
python3 agent.py BONK
python3 agent.py DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 --out memo.md
```

## Demo

- **Live demo**: https://muse.ai/s/token-due-diligence-agent-demo-ixe6rxmxpaxdh1xg/nddao-92W_Vk1fpjy9q5sl7bzEXXz8_ESnLtIqmplaQ
  Type a ticker (SOL, BONK, JUP) or a Solana token address and get a
  due-diligence memo generated live in the browser from the public
  CoinGecko API. Figures the API does not return are shown as UNKNOWN,
  never invented.
- **Demo video** (2:10): https://youtu.be/B65kFMLsjEc
  Live BONK/JUP/SOL memos with Analyst access, the web UI, and a real
  two-poll monitor alert run.

## v2 — monitor mode (new)

The agent now also acts on its own: poll a token on a schedule and
alert when it crosses your thresholds. Keyless tier only — one
`GET /coins/{id}` call per poll.

```bash
python3 agent.py monitor --token BONK --interval 300 --polls 4 \
    --alerts monitor.log --price-above 0.000002 --chg24-below -10
python3 agent.py monitor --token SOL --interval 60 --polls 2 \
    --alerts tests/monitor_test.log --price-above 1
```

Thresholds: `--price-above`, `--price-below`, `--chg24-above`,
`--chg24-below`, `--volume-above`. `--polls 0` runs until stopped.
Alerts are timestamped lines appended to the log file, plus a short
alert memo printed on each trigger. A failed poll is logged and never
turned into a fabricated alert; HTTP 429 backs off inside the client.
Tested 2026-12-04: BONK, 2 polls 60 s apart, 2 alerts fired on live
data ($0.00000198, 24h −0.45% → −0.48%) — log in
`tests/monitor_test.log`. See `monitor.py` and `CHANGELOG.md`.

![CLI run — BONK, real output](screenshots/cli-bonk.png)
![BONK memo — real test output](screenshots/memo-bonk.png)

## What it does

Input: a ticker (`SOL`, `BONK`, `JUP`) or a Solana contract address.
Output: a Markdown memo with

- price, 24h / 7d / 30d change, market cap, FDV, 24h volume, ATH, supply
- 7-day price history (first-to-last move, low/high, point count)
- top trading venues by 24h volume
- same-category comparables (informative category, nearest 5 peers by market cap; stablecoins excluded unless the subject is a stablecoin)
- onchain Solana data: token price, total reserve (liquidity), 24h volume, top pools, pool age
- security flags: mint authority, freeze authority, GeckoTerminal score, holder distribution
- holder concentration (top-10 share)
- a rule-based risk verdict — LOW / MEDIUM / HIGH — with every reason citing a fetched figure
- a full audit trail: every API call, its status, and a sources table mapping each figure to its endpoint

> **Not financial advice.** The memo is a data summary for research. It
> cannot see off-chain facts (team, audits, private agreements).

## Quick start

No installs. Python 3.10+ standard library only.

```bash
python3 agent.py BONK
```

With a CoinGecko API key, onchain data unlocks. Use `demo` for a free
Demo key or `pro` for an Analyst/Pro key:

```bash
COINGECKO_API_KEY=<your key> COINGECKO_API_KEY_TYPE=pro python3 agent.py BONK
```

Minimal web UI (same agent, memo rendered as cards with a verdict
badge and amber UNKNOWN callouts; a second form starts a background
monitor and lets you view its alerts log):

```bash
python3 serve.py        # http://localhost:8000
```

Rendered samples from the live test run are in
`screenshots/ui-home.html` and `screenshots/ui-memo-sol.html`.

## Setup

| Step | What |
|---|---|
| 1. Python | 3.10+ (`python3 --version`). No pip packages needed — see `requirements.txt` (stdlib only). |
| 2. (Optional) CoinGecko API key | Create a free account at coingecko.com and copy a **Demo** API key, or use an Analyst/Pro key with `COINGECKO_API_KEY_TYPE=pro`. Put the key in `.env` (see `.env.example`). Without a key the agent still runs on the free keyless tier; onchain sections are marked UNKNOWN. |
| 3. Run | `python3 agent.py <ticker-or-address>` |

`.env.example`:

```
COINGECKO_API_KEY=
COINGECKO_API_KEY_TYPE=demo
```

Never commit a real key. The agent never writes a key to disk, to a memo, or to a log.

## How CoinGecko API is used

Base URL `https://api.coingecko.com/api/v3` (Demo key) or
`https://pro-api.coingecko.com/api/v3` (Pro key, `COINGECKO_API_KEY_TYPE=pro`).

| Endpoint | What it feeds | Tier |
|---|---|---|
| `GET /search?query=` | Ticker → coin id | Keyless |
| `GET /coins/list?include_platform=true` | Solana address → coin id | Keyless |
| `GET /coins/{id}` | Price, market cap, FDV, volume, changes, categories, Solana contract address (`platforms.solana`) | Keyless |
| `GET /coins/{id}/market_chart?days=7` | 7-day price history | Keyless |
| `GET /coins/{id}/tickers?order=volume_desc` | Top trading venues by 24h volume | Keyless |
| `GET /coins/categories` + `GET /coins/markets?category=` | Same-category comparables | Keyless |
| `GET /simple/token_price/solana?contract_addresses=` | Price check by contract address (1 address/call on the free tier) | Keyless |
| `GET /onchain/networks/solana/tokens/{address}` | Onchain price, total reserve (liquidity), 24h volume, FDV | Needs key (Demo works) |
| `GET /onchain/networks/solana/tokens/{address}/pools` | Top Solana pools, reserve, volume, pool age | Needs key (Demo works) |
| `GET /onchain/networks/solana/tokens/{address}/info` | Mint authority, freeze authority, GT score, holder distribution | Needs key (Demo works) |
| `GET /onchain/networks/solana/tokens/{address}/top_holders` | Top-10 holders share | **Analyst plan and above only** |

Verified 2026-12-04: **every `/onchain/*` endpoint returns HTTP 401
without any key** on the public host — including for BONK and JUP. (One
single call for Wrapped SOL returned 200 once, then 401 on every retry;
treated as a transient anomaly, not as access.) The agent therefore
degrades gracefully: without a key it still produces a full memo from the
keyless endpoints and marks the onchain sections UNKNOWN with the exact
reason. The free Demo key is the intended upgrade path for token, pool, and
token-info data. The hackathon Analyst access was claimed and verified live
on 2026-12-05; it also unlocks `top_holders`.

Attribution: every screen and memo carries "Data by CoinGecko API", and
the memo's Sources table names the endpoint behind each figure.

## How Solana is used

- **Network id `solana`** on every onchain call.
- The token is resolved to its Solana contract address (`platforms.solana`
  from `/coins/{id}`, or the address the user pasted, validated as base58,
  32–44 chars, and matched against `/coins/list?include_platform=true`).
- Pool data, liquidity (`total_reserve_in_usd`), pool age and security
  flags all come from Solana pools/tokens via the onchain endpoints above.
- Native SOL is special-cased: it has no SPL contract address, so it
  resolves to the Wrapped SOL mint
  (`So11111111111111111111111111111111111111112`) and the memo notes that
  mint/freeze authority does not apply to the native asset.
- No wallet connection, no transaction, no real money is involved at any
  point. The agent only reads public market/onchain data.

## Verdict rules (transparent, in `dd_agent.py`)

Risk points are tallied from fetched figures only:

- 24h volume < 2% of market cap → +2 (thin turnover)
- |7d move| > 30% → +1
- Mint authority live → +2; freeze authority live → +2
- Mint/freeze unverifiable (no key, SPL token) → +1
- Holder concentration unverifiable (Analyst+ endpoint) → +1
- Onchain liquidity < $100k → +2

0–1 points: LOW RISK (on fetched data only). 2–3: MEDIUM RISK. 4+: HIGH RISK.
The memo always lists the reasons and the point total, and states its limits.

## Test log

`python3 tests/run_tests.py` — 2026-12-04, keyless tier, 3 real tokens.
Raw responses in `tests/raw/`, memos in `tests/memos/`, summary in
`tests/test_log.md`.

| Token | Input | Verdict | Notes |
|---|---|---|---|
| SOL | `SOL` | LOW RISK | $66.79, mkt cap ~$39.6B, 7d −9.6%. Native asset; mint/freeze n/a. |
| JUP | `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN` | MEDIUM RISK | Address resolved via `/coins/list`. +2 points: mint/freeze + holders unverifiable without a key. |
| BONK | `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263` | MEDIUM RISK | $0.00000199, mkt cap ~$175M, 7d −9.6%, −96.6% from ATH. Same +2 unknown-data points. |

All three memos were produced from live data. No endpoint returned
unexpected data on the keyless tier except the comparables lookup, which
first 404'd because `/coins/markets` needs a category **id**, not the
display name — fixed by mapping names via `/coins/categories`. The
`/onchain/*` 401s without a key are expected and recorded, not failures
of the agent.

### Analyst verification — 2026-12-05

The same three tokens were re-run against the CoinGecko Pro API with the
hackathon Analyst access. Every API call succeeded, including all onchain
token, pools, token-info, and top-holders calls. Full memos are in
`tests/memos-analyst/`; the summary is appended to `tests/test_log.md`.

| Token | Calls OK | Failed/skipped | Verdict | Top-10 holders |
|---|---:|---:|---|---:|
| SOL | 9 | 0 | LOW RISK | 60.18% |
| JUP | 10 | 0 | LOW RISK | 64.66% |
| BONK | 10 | 0 | LOW RISK | 40.75% |

## Project structure

```
agent.py            CLI entry point (memo + `monitor` subcommand)
dd_agent.py         API client, resolution, memo builder, verdict rules
monitor.py          Monitor mode (v2): scheduled polling + threshold alerts
serve.py            Web UI (v2): memo as HTML cards + monitor form + alerts view
requirements.txt    Stdlib only — nothing to install
.env.example        Optional API key config (no real key)
README.md           This file
CHANGELOG.md        v1 → v2 changes, test evidence, remaining gaps
DEMO_SCRIPT.md      Shot-by-shot demo video script (<= 3 min)
ASSESSMENT.md       Honest assessment vs the judging lens
tests/run_tests.py  Live test runner (3 tokens)
tests/test_comparables.py  Offline comparables-selection tests
tests/test_log.md   Test summary
tests/monitor_test.log      Monitor test: BONK, 2 polls, 2 alerts (live)
tests/monitor_ui_test.log   Monitor via the web UI: BONK, 2 polls, 2 alerts
tests/raw/          Raw API responses from the test run
tests/memos/        Keyless-tier memos produced in the test run
tests/memos-analyst/ Analyst-access memos verified 2026-12-05
screenshots/        Real output screenshots (CLI + memo) and rendered UI samples
```

## Submission status

Prepared for the CoinGecko Long Tail AI Agents track on Superteam Earn
(deadline 15 Dec 2026, 23:59 UTC). The CoinGecko Analyst access, the
public GitHub repo, the live demo, and the demo video above are all in
place. See `ASSESSMENT.md` for an honest assessment against the judging
lens.
