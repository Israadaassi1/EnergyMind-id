#!/usr/bin/env bash
# Verify gate part 2 in one command (CLAUDE.md "Verify gate", PLAN.md task T1 GATE).
#   bash scripts/verify/scenarios.sh
# Clones the committed HEAD into a scratch folder OUTSIDE the repository (VERIFY_SCRATCH if set, else mktemp -d),
# runs `python -m shahid.demo_day <name>` and `python -m shahid.demo_eval <name>` for calm, feeder_outage,
# feeder_outage_morning, concentrator_comms and both_at_once, and compares each regenerated
# results/demo/<name>.json, <name>_log.jsonl and <name>_eval.json with the committed file by value
# (shahid.restamp.same: stamps and hash chain ignored; groups[].record.detector_version also dropped from the
# replay JSON), then runs shahid.explain.verify_log on each regenerated log.
# Prints ONE JSON line on stdout (per scenario and per file: equal or not, with the first differing leaves);
# progress and messages go to stderr. Exit 0 = all values reproduce; 1 = something differs or a command
# failed; 2 = BLOCKED (not enough disk, clone failed). It proves that nothing changed against the committed
# replays, NOT that a verdict is right (feeder_outage and both_at_once are documented failures that must stay
# reproducible, DECISIONS W4). Only the commit HEAD is tested: uncommitted changes are ignored.
# demo_day rewrites tracked stamped files, so it runs ONLY in the clone (I7), never in this checkout.
# Takes about 5 minutes. Needs 7 GB free in the scratch folder (VERIFY_MIN_FREE_GB overrides the limit).
# Env: SCENARIOS="calm ..." limits the run (the JSON then says "partial":true); VERIFY_KEEP=1 keeps the clone.
had_logdir="${VERIFY_LOGDIR:-}"
. "$(dirname "${BASH_SOURCE[0]}")/common.sh" scenarios
rm -f "$OUT"; [ -n "$had_logdir" ] || rm -rf "$LOGDIR"
export SHAHID_PY="$PY"
all="calm feeder_outage feeder_outage_morning concentrator_comms both_at_once"
names="${SCENARIOS:-$all}"; partial=""; [ "$names" = "$all" ] || partial="--partial"
min_gb="${VERIFY_MIN_FREE_GB:-7}"

stop() {  # BLOCKED: one JSON line on stdout, the reason on stderr, exit 2
  echo "BLOCKED: $*" >&2
  printf '{"check":"scenarios","verdict":"BLOCKED","reason":"%s"}\n' "$(printf '%s' "$*" | tr -d '"\\')"
  exit 2
}

sd="${VERIFY_SCRATCH:-${TMPDIR:-/tmp}}"; mkdir -p "$sd" || stop "cannot create the scratch folder $sd"
free_gb="$(df -Pk "$sd" 2>/dev/null | awk 'NR==2 && $4 ~ /^[0-9]+$/ {printf "%.1f", $4/1048576}')"
if [ -z "$free_gb" ]; then echo "warning: free space of $sd unknown, not checked" >&2; free_gb=0.0
elif awk -v f="$free_gb" -v m="$min_gb" 'BEGIN{exit !(f < m)}'; then
  stop "only $free_gb GB free in $sd (need $min_gb GB): free some disk or set VERIFY_SCRATCH to another drive"
fi

root="$(git rev-parse --show-toplevel)"; prefix="$(git rev-parse --show-prefix)"; sha="$(git rev-parse HEAD)"
if [ -n "$(git status --porcelain --untracked-files=no | head -n 1)" ]; then
  echo "note: uncommitted changes are ignored; testing the commit ${sha:0:7}" >&2
fi
W="$(mktemp -d "$sd/scenarios.XXXXXX")" || stop "mktemp failed in $sd"
cleanup() { cd "$PROJ" 2>/dev/null; [ "${VERIFY_KEEP:-0}" = 1 ] && echo "clone kept: $W" >&2 || rm -rf "$W"; }
trap cleanup EXIT
R="$W/repo"; P="$R/$prefix"
echo "scenarios: cloning ${sha:0:7} into $W" >&2
git clone -q "$root" "$R" > "$W/clone.log" 2>&1 || stop "clone failed: $(tail -n 1 "$W/clone.log")"
git -C "$R" checkout -q --detach "$sha" || stop "checkout of $sha failed in the clone"

# keep the committed files, then delete them in the clone: a command that wrote nothing cannot look equal
mkdir -p "$W/committed/results/demo" "$W/logs"
for n in $names; do
  for s in .json _log.jsonl _eval.json; do
    cp "$P/results/demo/$n$s" "$W/committed/results/demo/" 2>/dev/null || stop "results/demo/$n$s is not committed at ${sha:0:7}"
  done
  rm -f "$P/results/demo/$n.json" "$P/results/demo/${n}_log.jsonl" "$P/results/demo/${n}_log.jsonl.anchor" "$P/results/demo/${n}_eval.json"
done

cd "$P" || stop "no project folder in the clone"
t_all="$(date +%s)"; : > "$W/exits.tsv"
for n in $names; do
  for step in demo_day demo_eval; do
    t0="$(date +%s)"
    "$PY" -m "shahid.$step" "$n" > "$W/logs/${n}_$step.log" 2>&1; rc=$?
    echo "$n $step $rc $(( $(date +%s) - t0 ))" >> "$W/exits.tsv"
    echo "scenarios: $n $step exit $rc" >&2
  done
done

PYTHONPATH=. "$PY" "$VERIFY_DIR/scenarios_compare.py" --committed "$W/committed" --exits "$W/exits.tsv" \
  --logs "$W/logs" --names "${names// /,}" --commit "${sha:0:7}" --seconds "$(( $(date +%s) - t_all ))" \
  --free-gb "$free_gb" $partial
exit $?
