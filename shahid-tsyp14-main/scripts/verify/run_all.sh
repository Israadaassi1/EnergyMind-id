#!/usr/bin/env bash
# Run V1..V10 for a task and print ONLY the JSON verdict contract on stdout:
#   {"task","commit","verdict":"PASS|FAIL|BLOCKED","checks":[{id,cmd,exit,evidence}],"failures":[{id,what,where}]}
# Exit 0 = PASS, 1 = FAIL, 2 = BLOCKED. VERIFY_FAST=1 runs the fast V1 subset.
# Usage: bash scripts/verify/run_all.sh <task-id>   (manifest: scripts/verify/tasks/<task-id>.yaml, optional)
TASK_ID="${1:?usage: run_all.sh <task-id>}"
. "$(dirname "${BASH_SOURCE[0]}")/common.sh" "$TASK_ID"
rm -f "$OUT"
VERIFY_LOGDIR="$LOGDIR"; export VERIFY_LOGDIR
fast=""; [ "${VERIFY_FAST:-0}" = 1 ] && fast="VERIFY_FAST=1 "
ids=(V1 V2 V3 V4 V5 V6 V7 V8 V9 V10)
scripts=(v1_tests.sh v2_numbers.sh v3_hygiene.sh v4_protocol_order.py v5_determinism.sh v6_authority.sh
         v7_doc_numbers.sh v8_no_llm.sh v9_simulated_labels.py v10_dod.sh)
for k in "${!ids[@]}"; do
  id="${ids[$k]}"; s="${scripts[$k]}"
  case "$s" in
    *.py) runner=("$PY"); shown="python scripts/verify/$s $TASK_ID" ;;
    *) runner=(bash); shown="bash scripts/verify/$s $TASK_ID" ;;
  esac
  [ "$id" = V1 ] && shown="$fast$shown"
  printf '%s\n' "$shown" > "$LOGDIR/$id.cmd"
  "${runner[@]}" "$VERIFY_DIR/$s" "$TASK_ID" > "$LOGDIR/$id.out" 2> "$LOGDIR/$id.err" < /dev/null
  echo $? > "$LOGDIR/$id.rc"
done
if ! "$PY" -c "import json" >/dev/null 2>&1; then
  printf '{"task":"%s","commit":"%s","verdict":"BLOCKED","checks":[],"failures":[]}\n' \
    "$TASK_ID" "$(git rev-parse --short HEAD)"
  exit 2
fi
"$PY" "$VHELP" runall "$TASK_ID" "$LOGDIR" "${ids[@]}"
