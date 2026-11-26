#!/usr/bin/env bash
# V6 authority: escalation table never automates outage, crew, disconnect or integrity actions and
# defaults to HUMAN; no dispatch/disconnect code in shahid/ or ui/; the UI tests pass.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
py_ok
"$PY" "$VHELP" v6 >> "$OUT"; part_rc $?
ui=(tests/test_ui_*.py)
if [ ! -e "${ui[0]}" ]; then part_rc 1; note "FAIL tests/ | no tests/test_ui_*.py found"
elif ! "$PY" -c "import streamlit" >/dev/null 2>&1; then part_rc 2; note "BLOCKED | streamlit not importable: UI tests not run"
else
  "$PY" -m pytest -q -p no:cacheprovider --basetemp="$LOGDIR/pt_v6" "${ui[@]}" > "$LOGDIR/v6_ui.log" 2>&1
  rc=$?
  last="$(grep . "$LOGDIR/v6_ui.log" | tail -n 1)"
  if [ "$rc" -eq 0 ]; then note "ok UI tests: $last"
  elif [ "$rc" -le 2 ] || [ "$rc" -eq 5 ]; then part_rc 1; note "FAIL tests/test_ui_*.py | $last"
  else part_rc 2; note "BLOCKED | UI tests exit $rc: $last"; fi
fi
finish
