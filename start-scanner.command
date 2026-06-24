#!/bin/zsh
# Pattern Scanner launcher — double-click to start the server and open the app window.
DIR="$(dirname "$0")"
python3 "$DIR/serve.py"          # daemonizes itself; returns immediately
sleep 1
open -na "Google Chrome" --args --app=http://localhost:8642/ 2>/dev/null || open http://localhost:8642/
