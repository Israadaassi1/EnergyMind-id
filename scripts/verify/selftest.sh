#!/usr/bin/env bash
# Self-test of the verification checks. Clones the committed HEAD into a temp dir (under
# VERIFY_SCRATCH, default a mktemp -d dir), expects run_all.sh baseline (VERIFY_FAST=1) to PASS on the
# clean state, then for each check makes ONE deliberate breaking commit on a fresh branch from the clean
# state, runs only that check and expects it to fail (exit 1) for the right reason (its evidence must
# name the broken file or value). Positive controls for V4 and V5 expect a pass.
# One more break (GATE) changes one verdict in a committed replay and expects scenarios.sh to exit 1.
# Prints a table "check | expected | got | OK/NOT OK"; exit 0 only if every row is OK.
# VERIFY_KEEP=1 keeps the temp dir (it is also kept when a row is NOT OK).
. "$(dirname "${BASH_SOURCE[0]}")/common.sh" baseline
rm -f "$OUT"
py_ok; need_base
export SHAHID_PY="$PY" VERIFY_BASE="$BASE"
unset VERIFY_TASK VERIFY_FAST
root="$(git rev-parse --show-toplevel)"; prefix="$(git rev-parse --show-prefix)"; sha="$(git rev-parse HEAD)"
scratch="${VERIFY_SCRATCH:-}"
if [ -n "$scratch" ]; then mkdir -p "$scratch"; W="$(mktemp -d "$scratch/selftest.XXXXXX")"; else W="$(mktemp -d)"; fi
export VERIFY_SCRATCH="$W"
R="$W/repo"; P="$R/$prefix"
git clone -q "$root" "$R" > "$W/clone.log" 2>&1 || { echo "BLOCKED | clone failed: $(tail -n 1 "$W/clone.log")"; exit 2; }
G() { git -C "$R" -c user.name=verify-selftest -c user.email=selftest@example.invalid "$@"; }
G checkout -q --detach "$sha"
fresh() { G checkout -q -f -B "selftest/$1" "$sha" && G clean -q -fdx; }
commit() { G add -A && G commit -q -m "selftest: $1"; }
name_of() { case "$1" in 0) echo PASS ;; 1) echo FAIL ;; 2) echo BLOCKED ;; *) echo "exit $1" ;; esac; }

rows=(); allok=1
record() {  # label want got ok evidence
  local mark="OK"; [ "$4" = 1 ] || { mark="NOT OK"; allok=0; }
  rows+=("$(printf '%-30s | %-8s | %-8s | %s' "$1" "$(name_of "$2")" "$(name_of "$3")" "$mark")")
  [ "$4" = 1 ] || rows+=("    evidence: $(printf '%s' "$5" | tr '\n' ' ' | cut -c1-200)")
}
run_check() {  # label want script task pattern
  local label="$1" want="$2" script="$3" task="$4" pat="$5" out got ok=0
  export VERIFY_LOGDIR="$W/logs/${label//[^A-Za-z0-9]/_}"; mkdir -p "$VERIFY_LOGDIR"
  case "$script" in
    *.py) out="$(cd "$P" && "$PY" "scripts/verify/$script" "$task" 2> "$VERIFY_LOGDIR/stderr")" ;;
    *) out="$(cd "$P" && VERIFY_FAST=1 bash "scripts/verify/$script" "$task" 2> "$VERIFY_LOGDIR/stderr")" ;;
  esac
  got=$?
  [ "$got" = "$want" ] && { [ -z "$pat" ] || printf '%s' "$out" | grep -qF -- "$pat"; } && ok=1
  record "$label" "$want" "$got" "$ok" "$out"
}
manifest() { mkdir -p scripts/verify/tasks; cat > "scripts/verify/tasks/$1.yaml"; }

# 0. clean state: the whole run must PASS and print only the JSON contract
fresh clean
export VERIFY_LOGDIR="$W/logs/baseline"; mkdir -p "$VERIFY_LOGDIR"
json="$(cd "$P" && VERIFY_FAST=1 bash scripts/verify/run_all.sh baseline 2> "$W/logs/baseline.stderr")"; got=$?
verdict="$(printf '%s' "$json" | "$PY" -c "import json, sys; print(json.load(sys.stdin)['verdict'])" 2>/dev/null)"
ok=0; [ "$got" = 0 ] && [ "$verdict" = PASS ] && ok=1
record "run_all baseline (clean)" 0 "$got" "$ok" "$json"

cd "$P" || exit 2
# V1: a deliberately failing test file
fresh v1; printf 'def test_selftest_break():\n    assert 1 == 2, "deliberate selftest failure"\n' > tests/test_selftest_break.py
commit "failing test"; run_check "V1 failing test file" 1 v1_tests.sh baseline test_selftest_break

# V2: an unmatched number in a built-in document; a cited commit missing from history
fresh v2; printf '\nSelftest claim: the detector recall is 98765.4321 percent.\n' >> README.md
commit "unmatched number"; run_check "V2 unmatched doc number" 1 v2_numbers.sh baseline 98765.4321
fresh v2b; "$PY" -c "
import json; p = 'results/cp1_diversity.json'; d = json.load(open(p))
d['stamp']['commit'] = 'abcdef1'; json.dump(d, open(p, 'w', newline='\n'), indent=1)"
commit "stamp cites a missing commit"; run_check "V2 new missing commit" 1 v2_numbers.sh baseline abcdef1

# V3: hand edit of a result that keeps the old stamp; a dataset file touched; outside allowed_paths
fresh v3; "$PY" -c "
import json; p = 'results/cp1_diversity.json'; d = json.load(open(p))
d['n_households'] += 1; json.dump(d, open(p, 'w', newline='\n'), indent=1)"
commit "hand edit"; run_check "V3 results hand edit" 1 v3_hygiene.sh baseline results/cp1_diversity.json
fresh v3b; printf 'selftest\n' >> dataset/README.md
commit "dataset touched"; run_check "V3 dataset touched" 1 v3_hygiene.sh baseline dataset/README.md
fresh v3c; printf 'id: st-v3c\nallowed_paths: ["scripts/verify/*", "docs/*"]\n' | manifest st-v3c
printf '# selftest\n' >> shahid/__init__.py
commit "outside allowed paths"; run_check "V3 outside allowed_paths" 1 v3_hygiene.sh st-v3c shahid/__init__.py
fresh v3d; "$PY" -c "
import json; p = 'results/cp1_diversity.json'; d = json.load(open(p))
d['stamp']['date'] = '2099-01-01T00:00:00'; d['stamp']['commit'] = 'abc1234-dirty'; json.dump(d, open(p, 'w', newline=chr(10)), indent=1)"
commit "dirty stamp"; run_check "V3 dirty stamp" 1 v3_hygiene.sh baseline abc1234-dirty
fresh v3e; "$PY" -c "
import json; p = 'results/decision_log_demo.jsonl'; ls = open(p, encoding='utf8').read().splitlines()
e = json.loads(ls[0]); e['explanation'] = e['explanation'] + ' (edited)'; ls[0] = json.dumps(e, sort_keys=True)
open(p, 'w', encoding='utf8', newline=chr(10)).write(chr(10).join(ls) + chr(10))"
commit "log hand edit"; run_check "V3 log hand edit" 1 v3_hygiene.sh baseline "hand edit?"

# V4: result committed before its protocol (and the correct order as a positive control)
v4_manifest() { printf 'id: st-v4\nkind: confirmatory\nprotocol: docs/process/protocols/99_selftest.md\nresults: [results/selftest_v4.json]\n' | manifest st-v4; }
v4_result() { printf '{"stamp": {"date": "2026-01-01T00:00:00"}, "value": 1}\n' > results/selftest_v4.json; }
v4_protocol() { printf '# Selftest protocol\n' > docs/process/protocols/99_selftest.md; }
fresh v4; v4_manifest; v4_result; commit "result first"; v4_protocol; commit "protocol after"
run_check "V4 result before protocol" 1 v4_protocol_order.py st-v4 results/selftest_v4.json
fresh v4ok; v4_manifest; v4_protocol; commit "protocol first"; v4_result; commit "result after"
run_check "V4 protocol first (control)" 0 v4_protocol_order.py st-v4 precedes

# V5: a command whose output changes on every run (and a stamped JSON as a positive control)
fresh v5; mkdir -p results/selftest; printf '0\n' > results/selftest/now.txt
manifest st-v5 <<'EOF'
id: st-v5
determinism:
  cmd: mkdir -p results/selftest && date +%s%N > results/selftest/now.txt
  outputs: [results/selftest/now.txt]
EOF
commit "non-deterministic output"; run_check "V5 time in output" 1 v5_determinism.sh st-v5 results/selftest/now.txt
fresh v5ok; mkdir -p results/selftest; printf '{"stamp": {"date": 0}, "value": 42}\n' > results/selftest/fixed.json
manifest st-v5ok <<'EOF'
id: st-v5ok
determinism:
  cmd: |-
    "$PY" -c "import json, time; json.dump({'stamp': {'date': time.time()}, 'value': 42}, open('results/selftest/fixed.json', 'w'))"
  outputs: [results/selftest/fixed.json]
EOF
commit "deterministic output"; run_check "V5 stamp-only change (control)" 0 v5_determinism.sh st-v5ok identically

# V6: an outage rule handed to automation
fresh v6; sed -i '0,/handled_by: HUMAN/s//handled_by: AUTOMATED/' configs/escalation.yaml
commit "automated outage rule"; run_check "V6 automated outage rule" 1 v6_authority.sh baseline R1-large-outage

# V7: a new document with an unmatched number
fresh v7; printf '# Selftest note\n\nThe detector flags 98765.4321 feeders.\n' > docs/SELFTEST_NOTE.md
commit "doc number"; run_check "V7 unmatched number in new doc" 1 v7_doc_numbers.sh baseline docs/SELFTEST_NOTE.md:3

# V8: a network client in shahid/
fresh v8; printf 'import requests\n' > shahid/selftest_net.py
commit "network import"; run_check "V8 network import" 1 v8_no_llm.sh baseline shahid/selftest_net.py:1

# V9: a table without the SIMULATED label; a figure from a script without the label
fresh v9; printf '# Selftest table\n\n| a | b |\n|---|---|\n| x | y |\n' > docs/SELFTEST_TABLE.md
commit "unlabelled table"; run_check "V9 unlabelled table" 1 v9_simulated_labels.py baseline docs/SELFTEST_TABLE.md
fresh v9b; printf 'x' >> results/figs/cp10_ppv.png
sed -i 's/SIMULATED (SimBench grids)/(SimBench grids)/' shahid/cp10.py  # its producer gained the label on 25 Nov (T05)
commit "figure changed, producer label removed"; run_check "V9 unlabelled figure" 1 v9_simulated_labels.py baseline cp10_ppv.png

# V10: a definition-of-done command that fails
fresh v10; printf 'id: st-v10\ndod:\n  - test -f selftest_missing_file.txt\n' | manifest st-v10
commit "failing dod"; run_check "V10 failing dod command" 1 v10_dod.sh st-v10 selftest_missing_file.txt

# GATE (scenarios.sh, Verify gate part 2): one verdict changed in a committed replay. This runs demo_day and
# demo_eval for calm in a nested scratch clone (about 1 minute); the regenerated replay then differs by value.
fresh gate; "$PY" -c "
import json; p = 'results/demo/calm.json'; d = json.load(open(p, encoding='utf8'))
d['groups'][0]['verdict'] = 'UNCERTAIN' if d['groups'][0]['verdict'] == 'COMMS_FAILURE' else 'COMMS_FAILURE'
json.dump(d, open(p, 'w', encoding='utf8', newline=chr(10)), indent=1)"
commit "replay verdict changed"; export SCENARIOS=calm
run_check "GATE replay verdict changed" 1 scenarios.sh baseline "groups[0].verdict"; unset SCENARIOS

cd "$PROJ" || true
printf '%-30s | %-8s | %-8s | %s\n' check expected got result
printf '%s\n' "${rows[@]}"
if [ "$allok" = 1 ] && [ "${VERIFY_KEEP:-0}" != 1 ]; then rm -rf "$W"; else echo "temp dir kept: $W"; fi
[ "$allok" = 1 ]
