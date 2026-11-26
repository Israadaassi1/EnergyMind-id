#!/usr/bin/env bash
# V1 tests: full pytest. VERIFY_FAST=1 runs only the leak, numbers and hygiene tests plus any test
# file changed in BASE...HEAD (so a new or edited test is never skipped).
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
py_ok
"$PY" -c "import pytest" >/dev/null 2>&1 || blocked "pytest not importable in $PY"
files=()
if [ "${VERIFY_FAST:-0}" = 1 ]; then
  files=(tests/test_no_leak.py tests/test_numbers.py tests/test_hygiene.py)
  if [ -n "$BASE" ]; then
    while IFS= read -r -d '' f; do
      case "$f" in tests/test_*.py) [ -f "$f" ] && files+=("$f") ;; esac
    done < <(git diff -z --name-only --no-renames --diff-filter=d --relative "$BASE...HEAD")
  fi
fi
log="$LOGDIR/v1_pytest.log"
"$PY" -m pytest -q -p no:cacheprovider --basetemp="$LOGDIR/pt_v1" "${files[@]}" > "$log" 2>&1
rc=$?
summary="$(grep -E '(passed|failed|error|errors|no tests ran|skipped|deselected).* in [0-9.]+s' "$log" | tail -n 1 | sed 's/=//g; s/^ *//; s/ *$//')"
[ -n "$summary" ] || summary="$(grep . "$log" | tail -n 1)"
case "$rc" in
  0) if [ "${#files[@]}" -gt 0 ]; then note "ok pytest fast subset (${#files[@]} files): $summary"; else note "ok pytest full suite: $summary"; fi ;;
  1|2|5)
    part_rc 1
    note "FAIL pytest | $summary"
    grep -E '^(FAILED|ERROR) ' "$log" | while IFS= read -r l; do
      id="${l#* }"; id="${id%% - *}"; what="${l#* - }"; [ "$what" = "$l" ] && what="${l%% *}"
      note "FAIL $id | $what"
    done ;;
  *) part_rc 2; note "BLOCKED | pytest exit $rc: $summary" ;;
esac
finish
