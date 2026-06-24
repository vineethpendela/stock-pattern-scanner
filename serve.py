#!/usr/bin/env python3
"""Daemonizing static file server for the Pattern Scanner — http://127.0.0.1:8642.

The launchers (the AppleScript .app and the .command) need to start this server
without blocking. A plain `python3 -m http.server ... &` hangs AppleScript's
`do shell script`, which waits on the whole process session no matter how the
job is backgrounded. So this script double-forks into a detached daemon: the
process the launcher invokes exits immediately, while the real server keeps
running in its own session, serving this folder.

It also keeps the bundled stock list fresh: on launch (in the background) it
rebuilds `stocks.json` from the live NSE + BSE master lists if the file is more
than ~12h old. The local server can reach NSE/BSE directly (no browser CORS),
so this picks up new listings/IPOs automatically — the next page load uses it.
"""
import csv
import http.server
import io
import json
import os
import re
import socket
import socketserver
import sys
import threading
import time
import urllib.request

HOST, PORT = "127.0.0.1", 8642
ROOT = os.path.dirname(os.path.abspath(__file__))
STOCKS_PATH = os.path.join(ROOT, "stocks.json")
REFRESH_MAX_AGE = 12 * 3600        # rebuild the list if it's older than this

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
NSE_CSV = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"
BSE_API = ("https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w"
           "?Group=&Scripcode=&industry=&segment=Equity&status=Active")


def _get(url, headers, timeout=25):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def build_stocks():
    """Return the combined NSE+BSE stock list, or None if NSE can't be fetched."""
    stocks = []
    # ── NSE: official EQUITY_L master list (EQ series) ──
    try:
        text = _get(NSE_CSV, {"User-Agent": UA, "Referer": "https://www.nseindia.com/",
                              "Accept": "*/*"}).decode("utf-8", "ignore")
        for row in csv.reader(io.StringIO(text)):
            if len(row) < 3 or row[0].strip() == "SYMBOL":
                continue
            sym, name, series = row[0].strip(), row[1].strip(), row[2].strip()
            if series != "EQ" or not re.match(r"^[A-Z0-9&-]+$", sym):
                continue
            stocks.append({"s": sym + ".NS", "t": sym, "n": name})
    except Exception:
        return None                 # NSE is the backbone — abort rather than ship a partial list
    if len(stocks) < 500:
        return None

    # ── BSE: active equity scrips, ranked by market cap (best-effort) ──
    try:
        data = json.loads(_get(BSE_API, {"User-Agent": UA, "Referer": "https://www.bseindia.com/",
                                         "Origin": "https://www.bseindia.com", "Accept": "application/json"}))
        rows = [x for x in data if x.get("Status") == "Active"
                and (x.get("Segment") or "Equity") == "Equity"
                and x.get("SCRIP_CD") and x.get("scrip_id")]

        def mc(x):
            try:
                return float(x.get("Mktcap") or 0)
            except Exception:
                return 0.0
        rows.sort(key=mc, reverse=True)
        for x in rows:
            code = str(x["SCRIP_CD"]).strip()
            if not code.isdigit():
                continue
            stocks.append({"s": code + ".BO", "t": str(x["scrip_id"]).strip(),
                           "n": (x.get("Scrip_Name") or x.get("Issuer_Name") or x["scrip_id"]).strip()})
    except Exception:
        pass                        # BSE optional; NSE-only list is still useful

    return stocks


def refresh_stocks_if_stale():
    try:
        if os.path.exists(STOCKS_PATH) and (time.time() - os.path.getmtime(STOCKS_PATH)) < REFRESH_MAX_AGE:
            return                  # still fresh
    except Exception:
        pass
    stocks = build_stocks()
    if not stocks:
        return                      # fetch failed — keep whatever's already on disk
    try:
        tmp = STOCKS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(stocks, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, STOCKS_PATH)   # atomic swap so the server never serves a half-written file
    except Exception:
        pass


# If a server is already listening, there is nothing to do.
probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    probe.connect((HOST, PORT))
    probe.close()
    sys.exit(0)
except OSError:
    probe.close()

# Double-fork into a fully detached daemon so the launcher's call returns at once.
if os.fork() > 0:
    sys.exit(0)            # original process returns to the launcher immediately
os.setsid()
if os.fork() > 0:
    os._exit(0)           # give up session leadership so we can never reacquire a tty
devnull = os.open(os.devnull, os.O_RDWR)
for fd in (0, 1, 2):
    os.dup2(devnull, fd)


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    """Serve the folder but forbid caching, so a reload always gets the latest
    index.html (no more 'I'm still seeing the old version' after edits)."""
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)
    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()


# Refresh the stock list in the background — never blocks startup or serving.
threading.Thread(target=refresh_stocks_if_stale, daemon=True).start()

socketserver.TCPServer.allow_reuse_address = True
try:
    with socketserver.TCPServer((HOST, PORT), NoCacheHandler) as httpd:
        httpd.serve_forever()
except OSError:
    os._exit(0)           # lost a race to bind — another instance won, that's fine
