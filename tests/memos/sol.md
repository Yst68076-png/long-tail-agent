# Due-Diligence Memo: Solana (SOL)

_Generated 2026-12-04 09:59 UTC by the Token Due-Diligence Agent. Every figure below was read from a live CoinGecko API response during this run. Figures that could not be fetched are marked UNKNOWN — never guessed._

- CoinGecko coin id: `solana`
- Solana contract address: `So11111111111111111111111111111111111111112`
- Input: `SOL`

## Verdict: LOW RISK (on fetched data only)

- 24h volume is 20.3% of market cap ($7,983,252,682.00 / $39,406,995,013.00).
- Native SOL: no SPL mint/freeze authority applies, so that check is skipped (not a pass or a fail).
- Holder concentration not checked for native SOL (top-holders is an SPL-token endpoint).
- Risk points: 0 (rule-based tally; see README for the rules). This verdict only covers what the fetched data shows.

> **Not financial advice.** This memo is a data summary for research. It does not recommend buying, selling or holding anything, and it cannot see off-chain facts (team, audits, private agreements) that also matter.

## Price & market

- **Price:** $66.45  |  **24h:** +2.38%  |  **7d:** -9.33%  |  **30d:** -28.68%
- **Market cap:** $39,406,995,013.00  |  **FDV:** $42,444,361,190.00
- **24h volume:** $7,983,252,682.00
- **All-time high:** $293.31 (-77.34% from ATH)
- **Circulating supply:** 592,947,293  |  **Total supply:** 638,649,789
- **Categories:** Smart Contract Platform, Solana Ecosystem, Layer 1 (L1), FTX Holdings, Multicoin Capital Portfolio, Proof of Stake (PoS), Alameda Research Portfolio, Andreessen Horowitz (a16z) Portfolio, GMCI Layer 1 Index, GMCI 30 Index, Delphi Ventures Portfolio, GMCI Index, Polychain Capital Portfolio, Made in USA, Coinbase 50 Index, CoinList Launchpad

## 7-day price history

- 7d move (first to last chart point): -9.62%
- 7d low: $63.20  |  7d high: $73.87
- Chart points returned: 169 (hourly, USD)

## Where it trades (top venues by 24h volume)

- FameEX — SOL/USDT: 24h volume $637,621,110.00
- Binance — SOL/USDT: 24h volume $564,308,086.00
- Bitazza — SOL/THB: 24h volume $532,081,378.00
- BVOX — SOL/USDT: 24h volume $463,979,069.00
- Deepcoin — SOL/USDT: 24h volume $451,713,844.00

## Same-category comparables

Same category (`Solana Ecosystem`), top 5 by market cap excluding this token:
- **Tether (USDT)** — price $0.998787, mkt cap $172,468,468,362.00, 24h +0.04%
- **USDC (USDC)** — price $0.999176, mkt cap $68,195,486,673.00, 24h +0.01%
- **USDS (USDS)** — price $1.00, mkt cap $6,925,221,667.00, 24h +0.05%
- **Chainlink (LINK)** — price $8.42, mkt cap $6,456,079,954.00, 24h +1.71%
- **Wrapped Bitcoin (WBTC)** — price $50,673.00, mkt cap $5,942,967,274.00, 24h -3.02%

## Onchain — Solana (CoinGecko onchain API)

- UNKNOWN — onchain token data needs a CoinGecko API key (free Demo key works; see README). Without a key the endpoint returns HTTP 401, verified 2026-12-04. Free-tier figures above still apply; pool-level liquidity is the gap.

## Top Solana pools

- UNKNOWN — top-pools endpoint needs a CoinGecko API key (free Demo key works). Pool age and per-pool liquidity are the gap.

## Security flags (Token Info)

- UNKNOWN — Token Info needs a CoinGecko API key. Mint authority, freeze authority and GT score cannot be verified on the free keyless tier. Do not assume they are safe.

## Holder concentration (top holders)

- UNKNOWN — the top-holders endpoint needs an Analyst plan or above (verified in CoinGecko docs, 2026-12-04). A free Demo key does not unlock it. Holder concentration is therefore the biggest open gap in this memo.

## Sources — every figure traced

| Figure | Endpoint | Value as returned |
|---|---|---|
| Current price (USD) | `GET /coins/solana (market_data.current_price.usd)` | $66.45 |
| Market cap | `GET /coins/solana (market_data.market_cap.usd)` | $39,406,995,013.00 |
| Fully diluted valuation | `GET /coins/solana (market_data.fully_diluted_valuation.usd)` | $42,444,361,190.00 |
| 24h volume | `GET /coins/solana (market_data.total_volume.usd)` | $7,983,252,682.00 |
| 24h change | `GET /coins/solana (market_data.price_change_percentage_24h)` | +2.38% |
| 7d change | `GET /coins/solana (market_data.price_change_percentage_7d)` | -9.33% |
| Categories | `GET /coins/solana (categories)` | Smart Contract Platform, Solana Ecosystem, Layer 1 (L1), FTX Holdings, Multicoin Capital Portfolio, Proof of Stake (PoS), Alameda Research Portfolio, Andreessen Horowitz (a16z) Portfolio, GMCI Layer 1 Index, GMCI 30 Index, Delphi Ventures Portfolio, GMCI Index, Polychain Capital Portfolio, Made in USA, Coinbase 50 Index, CoinList Launchpad |
| 7d price range | `GET /coins/solana/market_chart?days=7` | low $63.20, high $73.87, 169 points |
| Top venue by 24h volume | `GET /coins/solana/tickers?order=volume_desc` | FameEX SOL/USDT ($637,621,110.00) |
| Comparables category | `GET /coins/markets?category=<first category>` | Solana Ecosystem (id solana-ecosystem): USDT ($0.998787), USDC ($0.999176), USDS ($1.00), LINK ($8.42), WBTC ($50,673.00) |

## API calls made (audit trail)

- `/coins/solana?localization=false&tickers=false&market_data=true&community_data=false&developer_data=false` — ok — HTTP 200
- `/coins/solana/market_chart?vs_currency=usd&days=7` — ok — HTTP 200
- `/coins/solana/tickers?order=volume_desc` — ok — HTTP 200
- `/coins/categories?order=market_cap_desc` — ok — HTTP 200
- `/coins/markets?vs_currency=usd&category=solana-ecosystem&order=market_cap_desc&per_page=6&price_change_percentage=24h` — ok — HTTP 200
- `/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112` — skipped (needs key) — No COINGECKO_API_KEY set
- `/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/pools` — skipped (needs key) — No COINGECKO_API_KEY set
- `/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/info` — skipped (needs key) — No COINGECKO_API_KEY set
- `/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/top_holders?holders=10` — skipped (needs key) — No COINGECKO_API_KEY set

## Warnings / limits

- Native asset SOL (wrapped mint So111...). No SPL contract authority applies — mint/freeze checks are not applicable.
- Onchain token data unavailable without an API key.

_Data by CoinGecko API._