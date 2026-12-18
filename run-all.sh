#!/usr/bin/env bash
# OpenDoter — Python API in the background + Python site in the foreground.
set -euo pipefail
cd "$(dirname "$0")"

"./run-api.sh" &
API_PID=$!
trap 'kill "$API_PID" 2>/dev/null || true' EXIT INT TERM

# Wait briefly for the API health endpoint before starting the site.
python3 - <<'PY'
import time
import urllib.request
url = 'http://127.0.0.1:8080/health'
for _ in range(40):
    try:
        with urllib.request.urlopen(url, timeout=1) as response:
            if response.status == 200:
                break
    except Exception:
        time.sleep(0.25)
else:
    raise SystemExit('OpenDoter API did not become ready on port 8080')
PY

"./run-site.sh" --open-browser
