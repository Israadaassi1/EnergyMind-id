# Sourced by every check. Sets VERIFY_DIR, PROJ, PY, BASE, TASK, MANIFEST, LOGDIR and the
# output helpers. Exit codes of every check: 0 = pass, 1 = fail, 2 = blocked (could not run).
# Evidence lines: "FAIL <where> | <what>", "BLOCKED | <why>" or "ok ..."; at most 3 are printed.
set -u
VERIFY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ="$(cd "$VERIFY_DIR/../.." && pwd)"
cd "$PROJ" || exit 2
export PYTHONIOENCODING=utf8 PYTHONDONTWRITEBYTECODE=1
export SHAHID_WORKERS="${SHAHID_WORKERS:-4}"

resolve_py() {
  if [ -n "${SHAHID_PY:-}" ]; then echo "$SHAHID_PY"; return; fi
  local c common prefix main
  for c in "$PROJ/.venv/Scripts/python.exe" "$PROJ/.venv/bin/python"; do
    [ -x "$c" ] && { echo "$c"; return; }
  done
  # a worktree: the main checkout's venv, next to the common .git directory
  common="$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)"
  prefix="$(git rev-parse --show-prefix 2>/dev/null)"
  if [ -n "$common" ]; then
    main="$(dirname "$common")/${prefix:-shahid-tsyp14-main/}"
    for c in "$main.venv/Scripts/python.exe" "$main.venv/bin/python"; do
      [ -x "$c" ] && { echo "$c"; return; }
    done
  fi
  echo python
}

resolve_base() {
  if [ -n "${VERIFY_BASE:-}" ]; then git rev-parse --verify -q "${VERIFY_BASE}^{commit}"; return; fi
  local b
  for b in phase2 origin/phase2; do
    if git rev-parse --verify -q "$b^{commit}" >/dev/null; then git merge-base HEAD "$b"; return; fi
  done
}

PY="$(resolve_py)"; export PY
BASE="$(resolve_base)"; export BASE
TASK="${1:-${VERIFY_TASK:-baseline}}"
MANIFEST=""
[ -f "$VERIFY_DIR/tasks/$TASK.yaml" ] && MANIFEST="$VERIFY_DIR/tasks/$TASK.yaml"
export TASK MANIFEST
LOGDIR="${VERIFY_LOGDIR:-$(mktemp -d)}"; mkdir -p "$LOGDIR"
VHELP="$VERIFY_DIR/vhelp.py"

OUT="$(mktemp)"; WORST=0
note() { echo "$*" >> "$OUT"; }
part_rc() {  # record a sub-check's exit code: any 1 -> fail; otherwise any non-zero -> blocked
  if [ "$1" -eq 1 ]; then WORST=1; elif [ "$1" -ne 0 ] && [ "$WORST" -ne 1 ]; then WORST=2; fi
}
blocked() { echo "BLOCKED | $*"; rm -f "$OUT"; exit 2; }
py_ok() { "$PY" -c "import yaml" >/dev/null 2>&1 || blocked "python with pyyaml not runnable: $PY"; }
need_base() { [ -n "$BASE" ] || blocked "no base commit: set VERIFY_BASE or create branch phase2"; }
finish() {  # print at most 3 evidence lines and exit with the worst sub-check code
  local lines n
  if [ "$WORST" -eq 1 ]; then lines="$(grep '^FAIL' "$OUT")"
  elif [ "$WORST" -eq 2 ]; then lines="$(grep '^BLOCKED' "$OUT")"
  else lines="$(grep . "$OUT")"; fi
  [ -n "$lines" ] || lines="$(tail -n 3 "$OUT")"
  n="$(printf '%s\n' "$lines" | grep -c .)"
  if [ "$n" -gt 3 ]; then
    printf '%s\n' "$lines" | head -n 2
    if [ "$WORST" -eq 1 ]; then echo "FAIL - | $((n - 2)) more failures not shown"; else echo "... $((n - 2)) more lines"; fi
  else
    printf '%s\n' "$lines"
  fi
  rm -f "$OUT"; exit "$WORST"
}
