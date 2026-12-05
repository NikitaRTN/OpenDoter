#!/usr/bin/env bash
# Compare PHP (reference) and Python renders of one page from a fixture.
# Usage: tools/check_port.sh <fixture.json> <kind> [tab]    (PHP binary: $PHP, default "php")
set -u
cd "$(dirname "$0")/.."
PHP="${PHP:-php}"; F="$1"; K="$2"; T="${3:-overview}"
mkdir -p "${TMPDIR:-/tmp}" 2>/dev/null; OUT="${TMPDIR:-/tmp}/port_${K}_${T}"
"$PHP" tools/render_fixture.php "$F" "$K" "$T" > "$OUT.php.html" 2> "$OUT.php.err"
python3 tools/render_py.py "$F" "$K" "$T" > "$OUT.py.html" 2> "$OUT.py.err" || { echo "PYTHON ERROR:"; tail -15 "$OUT.py.err"; exit 2; }
grep -E "Warning|Fatal|Deprecated|Notice" "$OUT.php.html" "$OUT.php.err" | head -3
python3 tools/htmlcompare.py "$OUT.php.html" "$OUT.py.html" "${MAXD:-6}"
