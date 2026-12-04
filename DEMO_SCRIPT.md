# Demo script — Token Due-Diligence Agent (up to 3 minutes)

Target: 2 min 50 s. English voiceover + on-screen text. Only real
recorded output — no mockups, no invented numbers. Record the CLI and the
web UI live; read the figures off the screen as they appear.

| Time | On screen | Voiceover (English) |
|---|---|---|
| 0:00–0:15 | Terminal. Type `python3 agent.py BONK`. | "Every week, a hundred new tokens launch on Solana. Most of them you should ignore. The problem is knowing which ones — before you ape in. I built an agent that reads the data and tells you, with receipts." |
| 0:15–0:40 | Memo scrolls: price, 24h/7d change, market cap, FDV, volume. | "Give it a ticker or a contract address. It pulls live data from the CoinGecko API — price, market cap, volume, seven days of history — and writes a memo. Every number in that memo links back to the API call it came from." |
| 0:40–1:05 | Memo: venues, comparables, onchain section marked UNKNOWN, then re-run with a Demo key — pools, liquidity, mint/freeze appear. | "On the free tier you get the market picture. Add a free Demo key and it goes onchain: top Solana pools, real liquidity, pool age — and the security flags that matter: is the mint authority still live? Can accounts be frozen? If it can't verify something, it says UNKNOWN. It never guesses." |
| 1:05–1:30 | Second token: paste JUP address, memo builds. Then SOL. | "Same flow for any token. Jupiter by address, SOL by ticker. The agent resolves the address, checks it's really a Solana token, and builds the same memo — same format, same sources table, every time." |
| 1:30–2:00 | **Monitor mode (new in v2).** Terminal: `python3 agent.py monitor --token BONK --interval 60 --polls 2 --alerts monitor.log --price-above 0.0000001`. Two polls tick by; both fire an alert; the log file opens showing the two timestamped lines. | "And it doesn't just answer when you ask. Tell it to watch a token and it polls on its own — price, 24-hour change, volume — and alerts you when it crosses a line you set. Here it is watching BONK: two polls, one minute apart, both live, both logged. A failed poll is logged too — it never invents a price." |
| 2:00–2:25 | Web UI at localhost:8000 — type BONK in the form, memo renders as cards with a verdict badge and amber UNKNOWN callouts; monitor form with threshold inputs; alerts log view. | "There's also a web UI — same agent, no install beyond Python itself. The memo renders as cards, UNKNOWN sections are highlighted instead of hidden, and you can start a monitor and read its alerts right there." |
| 2:25–2:50 | README on screen: verdict rules, test log, "Data by CoinGecko API". | "The verdict is rule-based and transparent — volume, volatility, mint and freeze authority, holder concentration. The rules are in the README, the test log shows three real tokens run against the live API, and nothing in this demo was staged. Data by CoinGecko API." |

Recording notes:
- Record the CLI runs live against the real API; do not reuse old output if prices moved — re-run and read the fresh numbers.
- The Demo-key segment requires a real key: use the user's claimed key, keep it out of frame (type it in `.env`, never on screen).
- The monitor segment uses the real test run (BONK, 2 polls 60 s apart, log in `tests/monitor_test.log`). Re-record live if you want fresher numbers, but keep the interval at 60 s so the segment stays short; do not fake a poll.
- Export 1920x1080 or 1080x1920, <= 3 minutes, English subtitles on.
