#!/usr/bin/env bash
# Judge-view check: clone HEAD of this repository into a temp folder and run the README quickstart
# commands exactly as written there (the first code block under "## Quickstart").
#   QUICKSTART_PY=<python>   reuse this interpreter instead of the network install; the install line is
#                            skipped and `python` is replaced by it. Without it, a fresh venv is built.
#   QUICKSTART_PORT=<port>   console port (default: a free one; --server.port is the only change made to
#                            the README console command, so a console that is already running does not clash).
# Runs the FULL test suite in the clone (minutes): run it once, at the end of a task.
# Exit 0 only if every command passes and the console answers HTTP 200 on localhost.
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
SERVER_PID=""
cleanup() {
  [ -n "$SERVER_PID" ] && { kill "$SERVER_PID" 2>/dev/null; taskkill //F //T //PID "$SERVER_PID" >/dev/null 2>&1; }
  rm -rf "$WORK" 2>/dev/null
}
trap cleanup EXIT
export PYTHONIOENCODING=utf8 SHAHID_WORKERS="${SHAHID_WORKERS:-2}"

git clone -q --no-hardlinks "$SRC" "$WORK/clone" || { echo "FAIL clone"; exit 1; }
cd "$WORK/clone" || exit 1
echo "clone of $(git rev-parse --short HEAD) in $WORK/clone"

PY="${QUICKSTART_PY:-}"
if [ -z "$PY" ]; then
  python -m venv "$WORK/venv" || { echo "FAIL venv"; exit 1; }
  PY="$WORK/venv/Scripts/python.exe"; [ -x "$PY" ] || PY="$WORK/venv/bin/python"
  INSTALL=1
else
  INSTALL=0
fi

# the commands of the README quickstart block, trailing "# comment" removed
mapfile -t CMDS < <(awk '/^## Quickstart/{q=1} q&&/^```/{if(b){exit}b=1;next} q&&b{sub(/[ \t]+#.*$/,""); if($0!="")print}' README.md)
[ "${#CMDS[@]}" -ge 4 ] || { echo "FAIL could not read the quickstart block from README.md"; exit 1; }

PORT="${QUICKSTART_PORT:-$("$PY" -c "import socket;s=socket.socket();s.bind(('127.0.0.1',0));print(s.getsockname()[1])")}"
rc_all=0
for c in "${CMDS[@]}"; do
  run="${c/#python /\"$PY\" }"
  case "$c" in
    *"pip install"*)
      if [ "$INSTALL" = 0 ]; then echo "SKIP  $c  (QUICKSTART_PY given)"; continue; fi ;;
    *"streamlit run"*)
      echo "RUN   $c  (port $PORT)"
      eval "$run --server.port $PORT" > "$WORK/streamlit.log" 2>&1 &
      SERVER_PID=$!
      code=000
      for _ in $(seq 1 60); do
        code="$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:$PORT/" 2>/dev/null)"
        [ "$code" = 200 ] && break
        sleep 1
      done
      echo "      console HTTP $code"
      if [ "$code" != 200 ]; then rc_all=1; tail -5 "$WORK/streamlit.log"; fi
      kill "$SERVER_PID" 2>/dev/null; taskkill //F //T //PID "$SERVER_PID" >/dev/null 2>&1; SERVER_PID=""
      continue ;;
  esac
  echo "RUN   $c"
  eval "$run" > "$WORK/out.log" 2>&1; rc=$?
  tail -3 "$WORK/out.log" | sed 's/^/      /'
  echo "      exit $rc"
  [ "$rc" = 0 ] || rc_all=1
done
[ "$rc_all" = 0 ] && echo "QUICKSTART PASS" || echo "QUICKSTART FAIL"
exit "$rc_all"
