#!/usr/bin/env bash
# V2 numbers: check_numbers LEVEL 1-3 clean, LEVEL 4 missing commits a subset of level4_baseline.txt,
# check_tables exit 0.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
py_ok
"$PY" -m shahid.check_numbers > "$LOGDIR/v2_check_numbers.log" 2>&1
"$PY" "$VHELP" numbers "$LOGDIR/v2_check_numbers.log" >> "$OUT"; part_rc $?
"$PY" "$VHELP" level4 >> "$OUT"; part_rc $?
"$PY" -m shahid.check_tables > "$LOGDIR/v2_check_tables.log" 2>&1
"$PY" "$VHELP" tables "$LOGDIR/v2_check_tables.log" $? >> "$OUT"; part_rc $?
finish
