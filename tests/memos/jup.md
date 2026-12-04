# Due-Diligence Memo: Jupiter (JUP)

_Generated 2026-12-04 09:59 UTC by the Token Due-Diligence Agent. Every figure below was read from a live CoinGecko API response during this run. Figures that could not be fetched are marked UNKNOWN — never guessed._

- CoinGecko coin id: `jupiter-exchange-solana`
- Solana contract address: `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN`
- Input: `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN`

## Verdict: MEDIUM RISK

- 24h volume is 9.0% of market cap ($67,569,252.00 / $751,558,402.00).
- Mint/freeze authority could not be verified (needs API key) — open risk, not a pass.
- Holder concentration could not be verified (Analyst+ endpoint) — a whale-heavy supply would not show here.
- Risk points: 2 (rule-based tally; see README for the rules). This verdict only covers what the fetched data shows.

> **Not financial advice.** This memo is a data summary for research. It does not recommend buying, selling or holding anything, and it cannot see off-chain facts (team, audits, private agreements) that also matter.

## Price & market

- **Price:** $0.226433  |  **24h:** +6.09%  |  **7d:** -8.99%  |  **30d:** -10.90%
- **Market cap:** $751,558,402.00  |  **FDV:** $1,553,550,313.00
- **24h volume:** $67,569,252.00
- **All-time high:** $2.00 (-88.68% from ATH)
- **Circulating supply:** 3,319,369,204  |  **Total supply:** 6,861,485,487
- **Categories:** Decentralized Exchange (DEX), Exchange-based Tokens, Decentralized Finance (DeFi), Perpetuals, Solana Ecosystem, Launchpad, GMCI DeFi Index, Dex Aggregator, GMCI Index, Made in USA, Unichain Ecosystem

## 7-day price history

- 7d move (first to last chart point): -9.09%
- 7d low: $0.2106700193  |  7d high: $0.2529209838
- Chart points returned: 169 (hourly, USD)

## Where it trades (top venues by 24h volume)

- BitDelta — JUP/USDT: 24h volume $20,365,905.00
- Binance — JUP/USDT: 24h volume $4,661,125.00
- BloFin — JUP/USDT: 24h volume $4,462,906.00
- Meteora — JUPYIWRYJFSKUPIHA7HKER8VUTAEFOSYBKEDZNSDVCN/SO11111111111111111111111111111111111111112: 24h volume $2,597,596.00
- BTCC — JUP/USDT: 24h volume $2,333,494.00

## Same-category comparables

Same category (`Solana Ecosystem`), top 5 by market cap excluding this token:
- **Tether (USDT)** — price $0.998807, mkt cap $172,468,390,602.00, 24h +0.04%
- **USDC (USDC)** — price $0.999197, mkt cap $68,195,451,734.00, 24h +0.02%
- **Solana (SOL)** — price $66.46, mkt cap $39,399,689,983.00, 24h +2.17%
- **USDS (USDS)** — price $1.00, mkt cap $6,925,234,383.00, 24h +0.05%
- **Chainlink (LINK)** — price $8.42, mkt cap $6,453,861,117.00, 24h +1.44%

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
| Current price (USD) | `GET /coins/jupiter-exchange-solana (market_data.current_price.usd)` | $0.226433 |
| Market cap | `GET /coins/jupiter-exchange-solana (market_data.market_cap.usd)` | $751,558,402.00 |
| Fully diluted valuation | `GET /coins/jupiter-exchange-solana (market_data.fully_diluted_valuation.usd)` | $1,553,550,313.00 |
| 24h volume | `GET /coins/jupiter-exchange-solana (market_data.total_volume.usd)` | $67,569,252.00 |
| 24h change | `GET /coins/jupiter-exchange-solana (market_data.price_change_percentage_24h)` | +6.09% |
| 7d change | `GET /coins/jupiter-exchange-solana (market_data.price_change_percentage_7d)` | -8.99% |
| Categories | `GET /coins/jupiter-exchange-solana (categories)` | Decentralized Exchange (DEX), Exchange-based Tokens, Decentralized Finance (DeFi), Perpetuals, Solana Ecosystem, Launchpad, GMCI DeFi Index, Dex Aggregator, GMCI Index, Made in USA, Unichain Ecosystem |
| 7d price range | `GET /coins/jupiter-exchange-solana/market_chart?days=7` | low $0.2106700193, high $0.2529209838, 169 points |
| Top venue by 24h volume | `GET /coins/jupiter-exchange-solana/tickers?order=volume_desc` | BitDelta JUP/USDT ($20,365,905.00) |
| Comparables category | `GET /coins/markets?category=<first category>` | Solana Ecosystem (id solana-ecosystem): USDT ($0.998807), USDC ($0.999197), SOL ($66.46), USDS ($1.00), LINK ($8.42) |

## API calls made (audit trail)

- `/coins/list?include_platform=true` — ok — HTTP 200
- `/coins/jupiter-exchange-solana?localization=false&tickers=false&market_data=true&community_data=false&developer_data=false` — ok — HTTP 200
- `/coins/jupiter-exchange-solana/market_chart?vs_currency=usd&days=7` — ok — HTTP 200
- `/coins/jupiter-exchange-solana/tickers?order=volume_desc` — ok — HTTP 200
- `/coins/categories?order=market_cap_desc` — ok — HTTP 200
- `/coins/markets?vs_currency=usd&category=solana-ecosystem&order=market_cap_desc&per_page=6&price_change_percentage=24h` — ok — HTTP 200
- `/onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN` — skipped (needs key) — No COINGECKO_API_KEY set
- `/onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN/pools` — skipped (needs key) — No COINGECKO_API_KEY set
- `/onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN/info` — skipped (needs key) — No COINGECKO_API_KEY set
- `/onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN/top_holders?holders=10` — skipped (needs key) — No COINGECKO_API_KEY set

## Warnings / limits

- Address matched coin id `jupiter-exchange-solana` via /coins/list?include_platform=true.
- Onchain token data unavailable without an API key.
- Mint/freeze authority UNKNOWN without an API key — treat as an open risk, not as a pass.
- Holder concentration UNKNOWN (Analyst+ endpoint).

_Data by CoinGecko API._