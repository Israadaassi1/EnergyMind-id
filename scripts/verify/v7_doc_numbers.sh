#!/usr/bin/env bash
# V7 doc numbers: every changed .md/.tex outside check_numbers' built-in DOCS (covered by V2) and
# outside docs/process/ and docs/phase2/ passes `python -m shahid.check_numbers --doc <file>`.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
py_ok; need_base
"$PY" "$VHELP" v7 >> "$OUT"; part_rc $?
finish
