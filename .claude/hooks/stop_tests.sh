#!/bin/bash
# Stop hook (SHAHID Phase 2): run the leak, number and hygiene tests; block the stop when they fail.
# Skips quickly when the working tree is unchanged since the last passing run.
# Exit 0 = allow stop. Exit 2 = block, with the failure on stderr for Claude to fix.
input=$(cat)
ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}"
PROJ="$ROOT"
[ -d "$PROJ/tests" ] || exit 0
PY="$PROJ/.venv/Scripts/python.exe"; [ -x "$PY" ] || PY="$PROJ/.venv/bin/python"; [ -x "$PY" ] || PY=python
# loop guard: if this stop was already blocked once, let it through with a warning
case "$input" in *'"stop_hook_active":true'*|*'"stop_hook_active": true'*)
  echo '{"systemMessage":"Stop hook: tests were already reported failing once; stopping anyway. Fix before merging."}'; exit 0;; esac
GITDIR=$(git -C "$ROOT" rev-parse --git-dir 2>/dev/null) || exit 0
case "$GITDIR" in /*|?:*) ;; *) GITDIR="$ROOT/$GITDIR";; esac
STATE="$GITDIR/shahid_stophook_ok"
sig=$( { git -C "$ROOT" rev-parse HEAD; git -C "$ROOT" status --porcelain; git -C "$ROOT" diff; } 2>/dev/null | sha1sum | cut -c1-40)
[ -f "$STATE" ] && [ "$(cat "$STATE")" = "$sig" ] && exit 0
cd "$PROJ" || exit 0
# own --basetemp: concurrent pytest runs (queued verifications) prune each other's shared pytest-of-<user> dirs
out=$(PYTHONIOENCODING=utf8 PYTHONDONTWRITEBYTECODE=1 "$PY" -m pytest -q -x -p no:cacheprovider \
      --basetemp="$(mktemp -d)/pt" --disable-warnings --tb=short \
      tests/test_no_leak.py tests/test_numbers.py tests/test_hygiene.py 2>&1)
rc=$?
if [ $rc -eq 0 ]; then echo "$sig" > "$STATE"; exit 0; fi
{ echo "Stop hook: invariant tests failed (pytest exit $rc). Fix before stopping:"; echo "$out" | tail -15; } >&2
exit 2
