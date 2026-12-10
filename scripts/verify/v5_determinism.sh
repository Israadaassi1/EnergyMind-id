#!/usr/bin/env bash
# V5 determinism: re-run the manifest's determinism.cmd in a throwaway clone of HEAD (its declared
# outputs deleted first) and compare each output with the committed one: JSON and JSONL with
# shahid.verify_repro.strip() semantics (stamps and wall-clock fields ignored), parquet by value,
# other files by sha256 (CRLF read as LF). The clone goes under VERIFY_SCRATCH, else a mktemp dir.
. "$(dirname "${BASH_SOURCE[0]}")/common.sh"
py_ok
[ -n "$MANIFEST" ] || { echo "ok no manifest for task $TASK: no determinism command declared"; exit 0; }
cmd="$("$PY" "$VHELP" get "$MANIFEST" determinism.cmd)" || blocked "manifest unreadable: $MANIFEST"
[ -n "$cmd" ] || { echo "ok task $TASK: no determinism command declared"; exit 0; }
"$PY" "$VHELP" get "$MANIFEST" determinism.outputs > "$LOGDIR/v5_outputs.list" || blocked "manifest unreadable"
outs=()
while IFS= read -r -d '' o; do outs+=("$o"); done < "$LOGDIR/v5_outputs.list"
[ "${#outs[@]}" -gt 0 ] || { echo "FAIL $MANIFEST | determinism.cmd declared without outputs"; exit 1; }
root="$(git rev-parse --show-toplevel)"; prefix="$(git rev-parse --show-prefix)"; sha="$(git rev-parse HEAD)"
scratch="${VERIFY_SCRATCH:-}"
if [ -n "$scratch" ]; then mkdir -p "$scratch"; tmp="$(mktemp -d "$scratch/v5.XXXXXX")"; else tmp="$(mktemp -d)"; fi
cleanup() { [ "${VERIFY_KEEP:-0}" = 1 ] || rm -rf "$tmp"; }
trap cleanup EXIT
git clone -q --no-checkout "$root" "$tmp/repo" > "$LOGDIR/v5_clone.log" 2>&1 \
  && git -C "$tmp/repo" checkout -q --detach "$sha" >> "$LOGDIR/v5_clone.log" 2>&1 \
  || { echo "BLOCKED | could not clone HEAD into $tmp: $(tail -n 1 "$LOGDIR/v5_clone.log")"; exit 2; }
work="$tmp/repo/$prefix"
for o in "${outs[@]}"; do
  mkdir -p "$tmp/ref/$(dirname "$o")"
  git -C "$work" show "HEAD:./$o" > "$tmp/ref/$o" 2>/dev/null || { echo "FAIL $o | declared output is not committed at HEAD"; exit 1; }
  rm -f "$work/$o"
done
(cd "$work" && bash -c "$cmd") < /dev/null > "$LOGDIR/v5_cmd.log" 2>&1
rc=$?
[ "$rc" -eq 0 ] || { echo "FAIL determinism.cmd | '$cmd' exited $rc: $(grep . "$LOGDIR/v5_cmd.log" | tail -n 1 | cut -c1-100)"; exit 1; }
"$PY" "$VHELP" compare "$tmp/ref" "$work" "${outs[@]}" >> "$OUT"; part_rc $?
finish
