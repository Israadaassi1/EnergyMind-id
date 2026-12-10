#!/usr/bin/env bash
# V8 no LLM / network: no import or call of LLM, HTTP or socket clients in shahid/ or ui/
# (tests/ and video/ excluded). Hits are printed as file:line.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
py_ok
"$PY" "$VHELP" v8 >> "$OUT"; part_rc $?
finish
