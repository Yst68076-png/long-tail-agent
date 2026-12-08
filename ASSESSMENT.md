# Honest assessment — Token Due-Diligence Agent

Built 2026-12-04, tested live against the CoinGecko API (keyless tier).
No key, no repo, no submission was made by this build.

## Analyst update (2026-12-05)

- The hackathon Analyst access was claimed, stored outside the project, and
  verified against the CoinGecko Pro API.
- SOL, JUP, and BONK were re-run end to end with no failed or skipped calls.
  All three verdicts were LOW RISK on fetched data.
- The previously missing onchain liquidity, pool, mint/freeze authority, GT
  score, and top-10 holder concentration sections now contain live data.
  Full memos are in `tests/memos-analyst/`.
- The public GitHub repo now exists. Remaining work is final polish, the
  demo video, deployment/demo access, and the Superteam Earn submission.
- Comparables were polished later on 2026-12-05: the agent now prefers an
  informative category over Solana Ecosystem, excludes stablecoins for
  non-stablecoin subjects, and ranks peers by market-cap proximity. A live
  BONK check returned Solana Meme peers instead of USDT/USDC/SOL. Gap #4
  below is therefore closed; the older wording is retained as history.
- The older keyless-tier analysis below is retained as the build record; its
  statements about the missing Analyst key and repo are superseded by this
  update.

## v2 update (2026-12-04, same day — see CHANGELOG.md)

- **Monitor mode added.** The agent now polls on its own and alerts on
  thresholds (tested live: BONK, 2 polls 60 s apart, 2 alerts, log in
  `tests/monitor_test.log`; also via the web UI, log in
  `tests/monitor_ui_test.log`). Gap #6 below is now *partly* closed:
  it monitors and alerts, but it still does not post a brief or block a
  trade — no messaging/trading integration was added, deliberately.
- **Web UI rebuilt.** Memo renders as cards with a verdict badge and
  amber UNKNOWN callouts; monitor form + alerts view included. Gap #5
  is closed for demo purposes. Rendered samples in
  `screenshots/ui-home.html` and `screenshots/ui-memo-sol.html`.
- **Re-score:** Execution stays the strongest suit (stdlib only, one
  command, monitor included). Groundedness unchanged (every figure
  traced, unknowns admitted). The binding constraint is now clearly the
  Analyst key: without it, onchain pools/security and holder
  concentration stay UNKNOWN, and SPL verdicts cap at MEDIUM RISK.
  With the key, the entry is a credible Top-3 contender; without it,
  Top-5 (API plan only) is still the honest ceiling — the monitor
  improves the "acts on its own" lens, but it cannot fix missing data.
- **Regression check passed.** `tests/run_tests.py` re-run 2026-12-04:
  same verdicts as v1 (SOL LOW, JUP MEDIUM, BONK MEDIUM). CLI SOL
  re-run: $66.46, LOW RISK. Nothing regressed.

## What works

- **End to end, from one command.** `python3 agent.py BONK` produces a
  complete memo from live data. Verified on 3 real tokens (SOL, JUP, BONK)
  — raw responses in `tests/raw/`, memos in `tests/memos/`.
- **Every figure traced.** The memo's Sources table maps each number to
  its endpoint, and the audit trail lists every API call and its status.
  Nothing in the memos is invented; unknowable figures say UNKNOWN.
- **Graceful degradation is real, not a claim.** All `/onchain/*`
  endpoints 401 without a key (verified repeatedly 2026-12-04). The agent
  still produces a useful memo on the free tier and says exactly what is
  missing and which key unlocks it.
- **Solana integration is genuine.** Network `solana` on all onchain calls,
  address resolution via `platforms.solana` / `/coins/list`, native SOL
  handled as a special case instead of faked as an SPL token.
- **Zero dependencies.** Python stdlib only — a judge can run it with no
  installs, which directly serves the Execution criterion.
- **Web UI works.** Smoke-tested 2026-12-04: form → live SOL memo over HTTP.

## What is still weak vs the judging lens

1. **Usefulness — good, not proven.** The memo answers a real question
   ("should I look closer at this token?"), but no real user has used it
   yet. There is no saved-watchlist, no alerting, no scheduled re-check —
   the agent is one-shot. A "watch this token and re-check daily" mode
   would make the "use it next week" case much stronger.
2. **CoinGecko data at work — partial on the free tier.** Without a key,
   the two sections judges will care most about — Solana pool liquidity
   and mint/freeze authority — are UNKNOWN. The product's core is
   demonstrably better with a Demo key, and the demo video must show that
   path, not hide it.
3. **Holder concentration — the biggest gap.** Top-holders needs an
   Analyst plan or above. A free Demo key does *not* unlock it. Until the
   hackathon Analyst key is claimed (form closes 12 Dec 2026, 23:59 UTC),
   the memo cannot answer the single most important long-tail question:
   who holds the supply. The verdict therefore caps SPL tokens at MEDIUM
   RISK on the free tier — honest, but it makes every small token look the
   same on that dimension.
4. **Comparables are category-based and blunt.** The "Solana Ecosystem"
   category is dominated by USDT/USDC/SOL, so BONK's comparables are
   stablecoins — technically correct, not very insightful. Filtering out
   stablecoins, or comparing against same-cap peers, would be better.
5. **Design/demo — improved in v2, still not a dashboard.** The web UI
   now renders the memo as cards with a verdict badge, amber UNKNOWN
   callouts, a monitor form and an alerts view (samples in
   `screenshots/ui-home.html`, `screenshots/ui-memo-sol.html`). It is
   presentable, but it is still a tool page, not a polished dashboard —
   and the CLI remains the stronger demo.
6. **Autonomous action — partly closed in v2.** The track lens asks
   "does it act reliably on its own". The agent now monitors and alerts
   on its own (monitor mode, tested live). What it still does not do:
   post a brief anywhere, or act on a trade (e.g. block a bad swap).
   Those would need a messaging/trading integration and a key; not
   added, deliberately, in the time left.
7. **Rate limits.** Keyless calls are throttled to ~1 call / 2 s inside the
   agent; a full memo takes ~20–30 s. Acceptable, but a judge running
   several tokens back-to-back will notice.

## What the Analyst key would unlock

- `/onchain/.../tokens/{address}` — pool-level liquidity, FDV, volume.
- `/onchain/.../tokens/{address}/pools` — top pools + pool age.
- `/onchain/.../tokens/{address}/info` — mint/freeze authority, GT score,
  holder distribution.
- `/onchain/.../tokens/{address}/top_holders` — top-10 share (the verdict's
  missing piece).
- Higher limits (500k calls, 500 RPM) for the monitor mode in (6).

## What the user still must do

1. **CoinGecko account + free Analyst access form** — fill in by
   12 Dec 2026, 23:59 UTC (tally.so form linked from the track listing).
   The key is emailed to the user's CoinGecko account; put it in `.env`
   as `COINGECKO_API_KEY` and re-run `python3 tests/run_tests.py` to
   capture the onchain sections for real.
2. **Public GitHub repo** — under the user's account (Yst68076-png, per
   the user's message 2026-12-04), created from this directory. No repo
   was created by this build. Do not commit any key; `.env` is not in the
   file list and there is no `.env` file here.
3. **Demo video** — record from `DEMO_SCRIPT.md` (<= 3 min), publish to
   YouTube / Loom / X, keep the key out of frame.
4. **Superteam Earn submission** — track listing "Long Tail: AI Agents
   with Coingecko Data", before 15 Dec 2026, 23:59 UTC: live app/demo
   link (or repo link), GitHub URL, demo video, README as submitted here.
5. **Solana payout address** — the user said it was already sent to the
   parent agent; it is not stored in this project and is not needed to
   build or test. It is needed only at submission/payout time.

## Verdict on winning

Realistic, not hyped: a solid execution entry. It is most competitive on
Execution (runs from README, stdlib only, monitor included) and on
groundedness (every figure traced, unknowns admitted). It is weakest on
the holder-concentration gap and on missing onchain data without a key.
With the Analyst key claimed and the onchain sections filled in with
real data, it is a credible Top-3 contender in the AI Agents track;
without the key, Top-5 (API plan only) is the honest ceiling — v2's
monitor mode improves the "acts on its own" lens, but no amount of
polish can substitute for data the free tier will not return.
