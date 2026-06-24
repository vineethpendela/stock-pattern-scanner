# 📈 Stock Pattern Scanner — Cup & Handle + Double Bottom (NSE/BSE)

A standalone, browser-based screener for Indian stocks. Scans a configurable
watchlist (90 NSE large/mid caps by default) and detects:

- **Cup & Handle** — rounded (U-shaped) base → small handle pullback → breakout above the rim
- **Double Bottom** — two matching lows → neckline recovery → breakout above the neckline

## Run it

**Easiest: double-click `Pattern Scanner.app`.** It starts the local server
(if not already running) and opens the scanner in its own Chrome app window —
no terminal, no browser tabs. `start-scanner.command` does the same thing as a
plain shell script if you prefer.

Manual alternative:

```sh
python3 -m http.server 8642 --bind 127.0.0.1
# then open http://localhost:8642
```

Hit **▶ Scan**. Data comes live from Yahoo Finance via a public CORS proxy
(corsproxy.io, falling back to allorigins.win — which is also why the app must
be served from localhost rather than opened as a file).

No API keys, nothing leaves your machine except the Yahoo Finance requests.
Long scans checkpoint to localStorage and auto-resume if the page is closed
mid-scan. Includes a **dark / light theme toggle** (persisted per browser).

## Editing the app (React source)

The shipped `index.html` is a **self-contained, pre-built bundle** — you can run
it as-is with no toolchain. The UI is a React + TypeScript app whose source
lives in [`observatory-src/`](observatory-src/) (Vite + Tailwind + shadcn/ui,
Chart.js for the candlesticks). The pattern-detection engine is in
[`observatory-src/src/lib/scanner.ts`](observatory-src/src/lib/scanner.ts).

To change anything and re-ship:

```sh
cd observatory-src
# ...edit src/...
./node_modules/.bin/parcel build index.html --dist-dir dist --no-source-maps --no-autoinstall
./node_modules/.bin/html-inline dist/index.html > bundle.html
cp bundle.html ../index.html        # the launcher serves ../index.html
```

The previous single-file vanilla builds are kept as `index-original.html` and
`index-vanilla-redesign.html.bak` for reference.

## Features

- **Two scan universes** — your watchlist (90 NSE large/mid caps by default) or
  **all NSE equities (~2,100 EQ-series stocks)**, pulled live from NSE's
  official equity master list (`EQUITY_L.csv`) and cached for 24h. A full-NSE
  scan makes ~4,200 requests and shows a live ETA (expect 20–40 minutes)
- **Multi-timeframe scan** — daily windows of 40/60/90/130/180/252 days and
  weekly windows of 26/40/52/78/104 weeks per symbol (2 API requests/symbol,
  batched 5 symbols at a time with a progress bar)
- **Candlestick chart** — real OHLC candles (teal up / red down) with wicks,
  OHLC tooltips, and pattern overlays drawn on top
- **Confidence score (0–100%)** — weighted blend of depth, U-shape quality,
  handle quality, breakout strength, and volume confirmation
- **Pattern overlays** — rim / neckline lines, handle box, bottom markers,
  breakout label drawn directly on the chart
- **Volume sub-chart** — up/down colored bars under the price chart
- **Breakout strength indicator** — % above rim/neckline on every result card
  and in the info panel
- **CSV export** — download the current (filtered) result set
- **Editable watchlist** — add/remove symbols, persisted in `localStorage`;
  `.NS` is appended automatically (use `.BO` explicitly for BSE)
- **Filters & sorting** — All / Cup / Double Bottom; by confidence, symbol, or
  pattern type

## Detection criteria (summary)

Tightened to analyst-grade rules; reported pivot levels are snapped to the
standard **₹0.05 NSE tick size**.

**Cup & Handle** (per scan window): an **established prior uptrend** (≥ 10%
run-up) into the left rim → drop ≥ 15% (≤ 55%) → recovery to within 5% of the
rim → handle that retraces **no more than 50% of the cup depth** (holding the
upper half) → volume **dries up through the cup/handle and expands on the
breakout**. The cup must be a smooth **U-shape** verified on a smoothed
mid-section (V-shaped cups are rejected).

**Double Bottom**: a **prior downtrend** (≥ 12% decline) into the first trough →
a reaction-high neckline ≥ 10% above the lows → a second trough matching the
first **within ±1.5%** (and not breaking meaningfully below it) → price
**recovering off the second trough toward the neckline**, pattern intact,
lighter volume on the second trough confirming.

## Notes

- Yahoo Finance data is delayed; the free proxy can occasionally be slow or
  rate-limited (the scanner retries through a fallback proxy automatically).
- Heuristic pattern detection — for research/education only, **not investment
  advice**.
