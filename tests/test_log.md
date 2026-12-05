# Test log — live CoinGecko API, no key

Run: `python3 tests/run_tests.py`, 2026-12-04, keyless tier.

- sol: verdict=LOW RISK (on fetched data only) | calls ok=5 failed/skipped=4 | failed: /onchain/networks/solana/tokens/So11111111111111111111111111111111111111112 No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/pools No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/info No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/top_holders?holders=10 No COINGECKO_API_KEY set
- jup: verdict=MEDIUM RISK | calls ok=6 failed/skipped=4 | failed: /onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN/pools No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN/info No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN/top_holders?holders=10 No COINGECKO_API_KEY set
- bonk: verdict=MEDIUM RISK | calls ok=6 failed/skipped=4 | failed: /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/pools No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/info No COINGECKO_API_KEY set; /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/top_holders?holders=10 No COINGECKO_API_KEY set

Raw responses in `tests/raw/`, memos in `tests/memos/`.

## Analyst run — 2026-12-05

Run against the CoinGecko Pro API with the hackathon Analyst access stored
outside the project. No API key was written to the project, memos, or logs.

- sol: verdict=LOW RISK (on fetched data only) | calls ok=9 failed/skipped=0 | top-10 holders=60.18%
- jup: verdict=LOW RISK (on fetched data only) | calls ok=10 failed/skipped=0 | top-10 holders=64.66%
- bonk: verdict=LOW RISK (on fetched data only) | calls ok=10 failed/skipped=0 | top-10 holders=40.75%

All onchain token, pools, token-info, and top-holders calls returned HTTP 200.
The only `UNKNOWN` text in each memo is the header explanation of the marker;
no fetched-data section was left unknown. Analyst memos are in
`tests/memos-analyst/`.
