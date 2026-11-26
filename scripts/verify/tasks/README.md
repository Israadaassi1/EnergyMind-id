# Task manifests for scripts/verify

`bash scripts/verify/run_all.sh <task-id>` reads `scripts/verify/tasks/<task-id>.yaml` if it exists.
Without a manifest the task has no results, no determinism command and no definition-of-done
commands, so V4, V5 and V10 pass with a note and the other checks run as usual.

## Schema

Every key is optional except `id`.

- `id`: the task id; the file name without `.yaml`.
- `title`: one line, for people.
- `protocol`: path (relative to the project folder) of the pre-registered protocol the results follow.
- `kind`: `confirmatory`, `registered`, `development-only` or `none`.
  - `confirmatory`: V4 checks that the protocol was committed before every result.
  - `development-only`: V4 skips the order check and says so in its evidence.
  - `registered`: the protocol is registered before its runs and V4 checks that order, but the task
    makes no confirmatory claim (no untouched grid is left in Phase 2; the protocol states its data
    roles: development, post hoc, or "partly new" scenario-1 variants).
  - `none`: the task produces no results; if it lists results anyway, V4 checks them as confirmatory.
- `results`: list of result paths (files or folders) the task produces. V4 finds the first commit in
  BASE..HEAD that added or changed each one; the first commit that added `protocol` must be a proper
  ancestor of it and not dated later. A listed result not yet changed in BASE..HEAD passes with a note.
- `determinism`: a mapping with
  - `cmd`: one bash command, run by V5 in a throwaway clone of HEAD with the project folder as working
    directory; `$PY` is the resolved Python. The declared outputs are deleted before it runs.
  - `outputs`: list of files the command writes. Each must be committed; V5 compares the regenerated
    file with the committed one (JSON and JSONL ignoring stamps and wall-clock fields as
    `shahid.verify_repro.strip` does, parquet by value, anything else by sha256 with CRLF read as LF).
- `dod`: list of bash commands (the definition of done), run by V10 from the project folder; each must
  exit 0.
- `allowed_paths`: list of globs relative to the project folder (`*` also matches `/`, so `shahid/*`
  covers sub-folders). When given, V3 fails on any file changed in BASE...HEAD that matches none of
  them; the task's own manifest is always allowed, and files outside the project folder show as `../`.

BASE is the merge-base of HEAD with branch `phase2` (or `origin/phase2`); set `VERIFY_BASE` to override.

## Example

```yaml
id: p2-example
title: Confirmatory run of an example protocol
protocol: docs/process/protocols/99_example.md
kind: confirmatory
results: [results/p2/example.json]
determinism:
  cmd: $PY -m shahid.example --seed 1
  outputs: [results/p2/example.json]
dod:
  - $PY -m pytest -q -p no:cacheprovider tests/test_example.py
allowed_paths: [shahid/example.py, tests/test_example.py, results/p2/*, docs/process/protocols/99_example.md]
```

## Output contract

`run_all.sh` prints only one JSON object on stdout with the keys `task`, `commit`, `verdict` (PASS,
FAIL or BLOCKED), `checks` (`id`, `cmd`, `exit`, `evidence`: the last 3 evidence lines) and
`failures` (`id`, `what`, `where`, from the checks' `FAIL <where> | <what>` lines). The exit code is
0 for PASS, 1 for FAIL and 2 for BLOCKED. A single check can be run on its own, for example
`bash scripts/verify/v7_doc_numbers.sh <task-id>`; `bash scripts/verify/selftest.sh` proves that every
check fails on a deliberate break.
