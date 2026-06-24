# Stock Pattern Scanner — Context Handoff

> Distilled from the "Cup & Handle stock pattern scanner" session (Trading View Automizer),
> last active 2026-06-18. This is a compact carry-over — see that session via `/resume` for full history.

## What this project is
Single-page **NSE/BSE stock pattern scanner**. Pure HTML + vanilla JS + CSS, **no build step**.
Detects **Cup & Handle** and **Double Bottom** patterns from Yahoo Finance free API data.

- Main app: `index.html` (single file, ~48KB) — detection, Chart.js candlesticks, UI, watchlists, CSV export
- Launchers: `Pattern Scanner.app` (AppleScript) and `start-scanner.command` — start Python `http.server` on **localhost:8642**, open in Chrome app-window mode
- Design docs: `design/QUIET-ACCUMULATION.md`, `design/screener-redesign-quiet-accumulation.png` (concept only)
- Sample output: `scan-2026-06-12-near-breakout.csv` (31 near-rim setups)

## Detection logic
- **Cup & Handle** (`detectCupHandle()`): prior high → ≥15% drop → U-shaped recovery within 5% of rim → 5–15% handle pullback → breakout above rim. Smoothed mid-section scoring rejects V-shapes.
- **Double Bottom** (`detectDoubleBottom()`): requires prior downtrend (≥12% decline), two matching lows (≤3%), distinct W shape, 8%+ neckline, failed-breakout rejection, lighter volume on 2nd bottom.
- **Stage tags**: ⚡ Imminent (within 3% of trigger) · Forming · Breakout.
- **Confidence score**: weighted blend of depth, U-shape, handle quality, breakout strength, volume.
- Timeframes: daily 40/60/90/130/180/252d · weekly 26/40/52/78/104w.
- Data fetch: multi-proxy CORS — **corsproxy.io primary** (228ms), allorigins.win fallback (3.3s).
- Scan resumability: localStorage checkpoints every 5 stocks. NSE equity list cached 24h from official CSV (~2,106 stocks).

## Key constraints / gotchas
- **Port 8642 is required** (not random) — profiles/watchlists live in `localStorage` keyed to `localhost:8642` origin. `.claude/launch.json` has `"autoPort": false` on the `observatory` config.
- TATAMOTORS.NS removed post-2025 demerger → use **TMPV.NS**.
- Design PNG concept was **never integrated** into `index.html` — still the original dark UI.

## In-flight threads (where it left off)
- **Last action**: freed port 8642 (old `serve.py` daemon was holding it), restarted preview — running clean on 8642 with the latest "single-clean-U / NTPC-rejection" detector change.
- **Light mode**: requested but toggle reportedly still not working — open item.
- **UI overhaul**: user wants a "complete finished product" / more user-friendly screener (tried `/canvas-design`, `/web-artifacts-builder`, `/emil-design-eng` for animations).
- **Accounts/watchlists**: user wants login + multiple per-user watchlists + type-ahead stock search *inside watchlist creation* (not just home screen).
- **POCL case**: clean cup-handle from Jan 2026 daily/weekly; detector now finds it but confidence only ~44 — tuning "clean cup = one lowest low, no deep dips on path to rim".
- **6-month rule**: don't consider patterns older than ~6 months; window is flexible (3–5 weeks up to 6 months), not fixed.
