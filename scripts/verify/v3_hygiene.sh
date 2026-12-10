#!/usr/bin/env bash
# V3 hygiene: leak test; in BASE...HEAD no protected path changed, every changed results JSON has a
# fresh stamp, every other changed result has a freshly stamped JSON beside or above it, the diff stays
# inside the manifest's allowed_paths (if given), and no tracked file has uncommitted changes.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
py_ok; need_base
if [ ! -f tests/test_no_leak.py ]; then part_rc 1; note "FAIL tests/test_no_leak.py | leak test missing"
else
  "$PY" -m pytest -q -p no:cacheprovider --basetemp="$LOGDIR/pt_v3" tests/test_no_leak.py > "$LOGDIR/v3_no_leak.log" 2>&1
  rc=$?
  last="$(grep . "$LOGDIR/v3_no_leak.log" | tail -n 1)"
  case "$rc" in
    0) note "ok test_no_leak: $last" ;;
    1|2|5) part_rc 1; note "FAIL tests/test_no_leak.py | $last" ;;
    *) part_rc 2; note "BLOCKED | test_no_leak exit $rc: $last" ;;
  esac
fi
"$PY" "$VHELP" v3 "$TASK" >> "$OUT"; part_rc $?
finish
