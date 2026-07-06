#!/usr/bin/env bash
#
# Option B (LOCAL DEV ONLY): shorten the SUT's simulated async delays so tests
# iterate fast. This edits the SUT source in place; it is fully reversible.
#
#   bash patch-sut-delays.sh apply     # scan 5-10s -> 0.5-1.5s, remediation 10-50s -> 1-2s
#   bash patch-sut-delays.sh restore   # revert to the original delivered delays
#   bash patch-sut-delays.sh status    # show current values
#
# NEVER commit the patched SUT / never use it for CI or final validation:
# framework poll timeouts stay sized for the REAL delays, so the suite must
# pass against the pristine SUT.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SUT_SRC="${SUT_SRC:-$SCRIPT_DIR/../../../platform-home-assignment/apps/api/src}"
SCAN="$SUT_SRC/services/scan.service.ts"
ALERTS="$SUT_SRC/routes/alerts.routes.ts"

# Original (delivered) -> patched (fast)
SCAN_ORIG='(10000 - 5000 + 1)) + 5000'
SCAN_FAST='(1500 - 500 + 1)) + 500'
DELAY_ORIG='(50000 - 10000 + 1)) + 10000'
DELAY_FAST='(2000 - 1000 + 1)) + 1000'

sed_inplace() { sed -i '' "$1" "$2"; }

case "${1:-}" in
  apply)
    sed_inplace "s/$SCAN_ORIG/$SCAN_FAST/" "$SCAN"
    sed_inplace "s/$DELAY_ORIG/$DELAY_FAST/g" "$SCAN"
    sed_inplace "s/$DELAY_ORIG/$DELAY_FAST/g" "$ALERTS"
    echo "[patch] Applied fast delays (scan ~0.5-1.5s, remediation ~1-2s)."
    echo "[patch] Restart the SUT api (tsx watch auto-reloads)."
    ;;
  restore)
    sed_inplace "s/$SCAN_FAST/$SCAN_ORIG/" "$SCAN"
    sed_inplace "s/$DELAY_FAST/$DELAY_ORIG/g" "$SCAN"
    sed_inplace "s/$DELAY_FAST/$DELAY_ORIG/g" "$ALERTS"
    echo "[patch] Restored original delivered delays."
    ;;
  status)
    grep -nE 'Math\.random\(\) \* \(' "$SCAN" "$ALERTS" || true
    ;;
  *)
    echo "usage: $0 {apply|restore|status}" >&2
    exit 1
    ;;
esac
