#!/usr/bin/env bash
# V10 definition of done: every command in the manifest's dod: list exits 0 (bash, cwd = project).
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
py_ok
[ -n "$MANIFEST" ] || { echo "ok no manifest for task $TASK: no dod commands"; exit 0; }
"$PY" "$VHELP" get "$MANIFEST" dod > "$LOGDIR/v10_dod.list" || blocked "manifest unreadable: $MANIFEST"
i=0
while IFS= read -r -d '' c; do
  i=$((i + 1))
  (cd "$PROJ" && bash -c "$c") < /dev/null > "$LOGDIR/v10_dod_$i.log" 2>&1
  rc=$?
  if [ "$rc" -eq 0 ]; then note "ok dod[$i] $c"
  else part_rc 1; note "FAIL dod[$i] | '$c' exited $rc: $(grep . "$LOGDIR/v10_dod_$i.log" | tail -n 1 | cut -c1-100)"; fi
done < "$LOGDIR/v10_dod.list"
[ "$WORST" -ne 0 ] || { echo "ok $i dod commands exit 0"; rm -f "$OUT"; exit 0; }
finish
