# Changelog

## Comparables polish — 2026-12-05

- Comparable selection no longer defaults to the broad Solana Ecosystem
  bucket, whose largest rows are stablecoins and SOL. It now prefers an
  informative functional/thematic category (for example Solana Meme for
  BONK, Dex Aggregator for JUP, Smart Contract Platform for SOL), fetches
  50 category rows, excludes stablecoins unless the subject is itself a
  stablecoin, and ranks peers by market-cap proximity to the subject.
- Added offline regression tests in `tests/test_comparables.py`.
- Live keyless BONK check on 2026-12-05 selected `Solana Meme`
  (`solana-meme-coins`) and returned WIF, TRUMP, PENGU, USELESS, and DOG
  as nearest-size peers; the markets call returned HTTP 200.

## Analyst verification — 2026-12-05

- Claimed the hackathon Analyst access and verified it against the CoinGecko
  Pro API without writing the key to the project.
- Re-ran SOL, JUP, and BONK end to end. SOL completed 9/9 calls; JUP and BONK
  completed 10/10 calls. No call failed or was skipped.
- All three verdicts were LOW RISK on fetched data. Top-10 holder shares were
  SOL 60.18%, JUP 64.66%, and BONK 40.75%.
- Saved the full Analyst memos in `tests/memos-analyst/` and appended the run
  summary to `tests/test_log.md`.

## v2 — 2026-12-04 (monitor mode + web UI rebuild)

### Added
- **Monitor mode** (`monitor.py`, wired as `python3 agent.py monitor`).
  Polls the live CoinGecko API on a schedule (`--interval`, `--polls`)
  and alerts on user-set thresholds (`--price-above/--price-below`,
  `--chg24-above/--chg24-below`, `--volume-above`). One
  `GET /coins/{id}` call per poll, keyless tier. Alerts are timestamped
  lines appended to a log file plus a short alert memo printed per
  trigger. Failed polls are logged and never fabricated; HTTP 429
  backs off inside the existing client.
- **Web UI rebuild** (`serve.py`). Memo now renders as HTML cards with
  a verdict badge and amber UNKNOWN callouts instead of a `<pre>` dump.
  New monitor form (token, interval, polls, thresholds, log file) that
  starts a background monitor and links to a live alerts-log view
  (`/alerts`). Still stdlib only; no key is stored.

### Test evidence (all live, 2026-12-04, keyless tier)
- Monitor, CLI: `python3 agent.py monitor --token BONK --interval 60
  --polls 2 --alerts tests/monitor_test.log --price-above 0.0000001` —
  2 polls, 2 alerts. Poll 1: BONK $0.00000198, 24h −0.45%, volume
  $28,948,203. Poll 2 (60 s later): $0.00000198, 24h −0.48%, volume
  $27,252,633 — figures moved between polls, proving live data.
  Log: `tests/monitor_test.log`.
- Monitor, web UI: started from the form (BONK, interval 10 s, 2 polls,
  same threshold) — 2 alerts, visible at `/alerts`. Log:
  `tests/monitor_ui_test.log`. Rendered UI samples:
  `screenshots/ui-home.html`, `screenshots/ui-memo-sol.html`.
- Regression: `python3 tests/run_tests.py` re-run 2026-12-04 10:00 UTC —
  same verdicts as v1 (SOL LOW RISK, JUP MEDIUM RISK, BONK MEDIUM RISK),
  same onchain UNKNOWN pattern (keyless 401s). CLI `python3 agent.py SOL`
  re-run: $66.46, 24h +2.17%, LOW RISK, no regression.
- No keys in code, history, or files: no `.env` file exists; the only
  key reference is the `COINGECKO_API_KEY` environment-variable name.

### What improved vs v1 (see ASSESSMENT.md for the re-score)
- Gap #6 (no autonomous action) is now partly closed: the agent
  monitors and alerts on its own. It still does not post a brief or
  block a trade — that would need a messaging/trading integration and
  was deliberately not added.
- Gap #5 (plain UI) is closed for the demo: cards, badge, UNKNOWN
  callouts, monitor form, alerts view.

### Remaining gaps (unchanged — blocked on the Analyst key)
- Onchain pools / security flags UNKNOWN without any key (401 keyless);
  a free Demo key unlocks them, but no key is available to this build.
- Holder concentration (top-holders) needs an Analyst plan or above;
  a Demo key does not unlock it. This is still the biggest gap and the
  reason SPL-token verdicts cap at MEDIUM RISK on the free tier.
- No real user has used the agent yet; usefulness is still unproven
  beyond the test runs.

## v1 — 2026-12-04

- Token Due-Diligence Agent: CLI memo from live CoinGecko data, web UI
  (plain form + `<pre>`), README, demo script, assessment.
- Tested on SOL / JUP / BONK, keyless tier; onchain sections UNKNOWN
  (401 without a key). See `tests/test_log.md` and `ASSESSMENT.md`.
