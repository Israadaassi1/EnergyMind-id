# Reproduce

**One command:** `python -m shahid.reproduce` regenerates the core pipeline (`cp1` to `cp12`, the figures and the generated documents), in order. The Phase 2 studies (protocols 11 to 17) are not in it: each has its own command in its ledger row and in the stamp of its result files. Expected runtime: about two hours on a 4-worker laptop (ESTIMATE; basis: ledger row CP11-REPRO, `--all` run of 6 600 s; on two workers it takes much longer: `cp5_compare` and `cp6_sweep` took more than eight hours each in the restamp of 26 to 28 Nov). The quick check `python -m shahid.verify_repro` takes about 7 minutes (measured once on this machine) and `python -m shahid.verify_repro --compare-only` takes seconds.

Each stage is a Python entry point that writes a stamped JSON (commit, config hash, date) under `results/`. Every result is SIMULATED (SimBench networks, no utility data).

| Stage | Command | Rough time, ESTIMATE (4 workers) |
|-------|---------|------|
| SimBench facts | `python -m shahid.cp1_facts`, `python -m shahid.cp1_diversity` | 10 min |
| Generator checks and fault-free dataset | `python -m shahid.cp3_checks` | 5 min |
| Expected-load study | `python -m shahid.cp4_expected_load` | 15 min |
| Gap analysis, detector comparison | `python -m shahid.cp5_gap`, `python -m shahid.cp5_compare` | 10 min (cp5_compare measured 518 s, AU-08) |
| Read-only refit of detector v1 (no stamped file written) | `python -m shahid.refit_check` | one baseline simulation; writes `results/local/refit/` only |
| Detectability and robustness | `python -m shahid.cp6_sweep`, `python -m shahid.cp6_summary` | 2–3 h |
| Held-out evaluation, leak audit | `python -m shahid.cp7_heldout`, `python -m shahid.leak_audit` | 17 min (measured 906 + 88 s, AU-08) |
| Single-meter faults | `python -m shahid.cp8_single_meter` | 5 min |
| Decision-log demo (G2/G3) | `python -m shahid.explain` | 1 min |
| Robust balance (protocol 17) | `python -I scripts/paper_robust_balance.py confirm <network>` for urban6, rural3, rural2 and semiurb4, then `python -I scripts/paper_robust_pool.py`, then `python -I scripts/paper_robust_figure.py`; `check` proves that the code without its changes equals version 1 | about 30 to 40 min per network on two workers (rural2 and semiurb4, 12 December, other jobs running) |
| Figures | `python -m shahid.figures` | 1 min |
| The core pipeline, in order | `python -m shahid.reproduce` | several hours |
| Quick reproducibility check (fresh clone) | `python -m shahid.verify_repro` | 10 min |
| Headline reproducibility check (fresh clone) | `python -m shahid.verify_repro --long` | 30 min (measured, AU-08) |
| Audit analysis | `python -m shahid.audit`, `python -m shahid.audit_faults` | 2 min |
| Separated policy components, small-group uncertainty, break-even | `python -m shahid.cp12` | 1 min |
| Classifier comparison (post-hoc study; needs `requirements-dev.txt`) | `python -m shahid.classifier_study features`, then `python -m shahid.classifier_study run` | 10 min, then 2 min (2 workers) |
| Number integrity (documents vs ledger vs result files) | `python -m shahid.check_numbers` | 1 min |
| Check an external document, e.g. the proposal | `python -m shahid.check_numbers --doc proposal.docx [--ledger extra.md] [--results a.json]` | seconds |

`python -m shahid.verify_repro` writes its report to the untracked `results/local/` (add `--write-tracked` to overwrite the committed `results/repro_check*.json`, which the claims ledger cites); `--compare-only` compares the committed files without rerunning anything. Python 3.11 only.

**Side effects to expect.** The light replay commands (for example `python -m shahid.demo`, which rewrites `results/demo_summary.json`, and the study commands that rewrite a tracked result file) rewrite the stamp of the tracked result files they write: the values are unchanged, but a clean clone then shows a dirty `git status`. Do not commit those stamp-only changes by accident. `verify_repro --compare-only` compares only the committed quick-check files (the stages in `JSON_STAGES` and `decision_log_demo.jsonl`) with git HEAD; it does not check any other result file, and it writes `results/local/repro_check.json` (untracked) unless `--write-tracked` is given. Everything is SIMULATED.

Times are an ESTIMATE from watching runs on one laptop, not measured benchmarks, except where a ledger row
is cited. The environment variable `SHAHID_WORKERS` caps parallelism (default 4).

## Scenario gate: do the five replay days still reproduce? (task GATE)

```
bash scripts/verify/scenarios.sh
```

This is part 2 of the Verify gate (CLAUDE.md). It clones the committed HEAD into a scratch folder outside the repository (`VERIFY_SCRATCH`, else a temporary folder; it stops with exit 2 and a message when the drive has less than 7 GB free), runs `python -m shahid.demo_day` and `python -m shahid.demo_eval` there for `calm`, `feeder_outage`, `feeder_outage_morning`, `concentrator_comms` and `both_at_once`, and compares every regenerated `results/demo/<name>.json`, `<name>_log.jsonl` and `<name>_eval.json` with the committed file by value (`shahid.restamp.same`: stamps and the hash chain are ignored, and `groups[].record.detector_version` is dropped from the replay JSON because it carries the commit). It also runs `shahid.explain.verify_log` on each regenerated log. It prints one JSON line (per scenario and file: equal or not, with the first differing leaves) and exits 0 only if everything matches, 1 otherwise. Expected runtime: about 5 minutes on this laptop (ESTIMATE; the first run at the task head will measure it). The clone is deleted at the end (`VERIFY_KEEP=1` keeps it); your checkout is never written, because `demo_day` rewrites tracked stamped files (I7). Only the committed HEAD is tested: commit first.

What it proves: nothing changed, that is, each replay day still reproduces its committed replay value for value. It does not prove that a verdict is right: `feeder_outage` (a confident wrong verdict) and `both_at_once` (the outage is missed) are documented failures that must stay reproducible, and a passing scenario means "same as committed", not "correct" (DECISIONS W4). `demo_day` exits 0 even when values drift, so the comparison, not the exit code, is the evidence. A task that is meant to change a replay regenerates it in its own commit and states the diff in PROGRESS.md; the gate then compares against the new files. `bash scripts/verify/selftest.sh` checks that the gate fails when one verdict of a committed replay is changed. Everything is SIMULATED.

## What has been verified in a fresh clone

| Stage | Fresh-clone status | Evidence |
|-------|--------------------|----------|
| test suite at that commit, cp1_diversity, cp3_checks, cp5_gap, decision-log demo, fault-free dataset tables | identical | `results/repro_check.json` (C9-02) |
| cp5_compare + detector_params, CP6 nominal cell, cp7_heldout, leak_audit | identical | `results/repro_check_long.json` (AU-08) |
| every stage, end to end (`--all`), main working copy with its existing environment | 163 of 178 files identical; all 15 differences non-scientific and explained (fixed since) | `results/repro_check_all.json`, ledger CP11-REPRO |
| every stage in a fresh clone (`--all`, own venv from `requirements.lock`, same laptop) | 177 of 178 files identical; the one difference, `cp10.json`, only lacked rows for families added later | `results/repro_check_fresh_clone.json`, ledger CP11-REPRO2 |
| Linux and a second Windows machine | the workflow `.github/workflows/tests.yml` (ubuntu-latest and windows-latest, Python 3.11) ran on every push of `phase2` since 29 Nov: every test passed except those that compared power-flow digests recorded on the reference laptop and one result file that stored a Windows path; both fixed on 2 Dec (task CIFIX). Until 10 Dec no run was green: on 3 and 4 Dec every test passed but the last step, the verification contract, stopped on a result file the demo step had just restamped; from 5 Dec two tests of the video build also failed, because the runners have no ffmpeg. Both fixed on 10 Dec (task VIDTEST: those tests no longer need ffmpeg, the workflow restores the restamped file); the run of 10 Dec on `5057e41` passed on both systems. The full reproduction (`--all`) was not run on Linux | GitHub Actions runs of `phase2` |

All verified runs were on Windows 11 with Python 3.11.7; macOS is NOT RUN. Commit hashes in the ledger,
result stamps and documents refer to this repository's history.

**Bit identity holds on one machine, not across machines.** Reruns on the reference laptop are bit-identical
(above). The AC power flow is compiled code, and on another CPU or build its floats can differ in the last bits,
so a hash of raw power-flow output differs there although nothing changed. `tests/test_inject.py` therefore
checks on every machine that the fault-injection hook, when off, changes no byte, and compares the golden digests
recorded at the base commit only where `SHAHID_REFERENCE_MACHINE=1` is set (the reference laptop). For the same
reason `tests/test_live.py` compares a live-injected day with the stored replay exactly in every verdict, route and
text, its floats to a relative tolerance on every machine, and bit for bit only on the reference laptop. Whether every
stored result reproduces value for value on another machine has not been run.

**One stamped file changes its bytes on the next rerun.** `results/p14/tradeoff.json` was generated on Windows and stores
its source path with backslashes; `shahid/p14_tables.py` now writes POSIX paths (so CI on Linux gives the same
text), so regenerating the file changes that path, and with it the stamp's configuration, but no value. Its
numbers are unchanged; the committed file stays as stamped until the next restamp (I7).

## Restamping the results at a Phase 2 commit (task T04)

The stamps of the Phase 1 results cite commits that no longer exist (`docs/process/LOST_HISTORY.md`). The restamp reruns the Phase 1 code at a Phase 2 commit so every regenerable result cites a commit that exists. It shows that the results reproduce from this repository; it does not prove the Phase 1 run order. Everything is SIMULATED.

```
python -m shahid.restamp plan                       # the ordered commands, files left out and why (seconds)
python -m shahid.restamp run [--from STEP]          # one command at a time, stops on the first failure
python -m shahid.restamp compare --base <commit>    # every result file against the same file at <commit>
```

`run` needs an empty `cache/`, at most `SHAHID_WORKERS=4`, and about 2 GB of free disk. It deletes `results/cp6/*`, `results/records/*.parquet` and the classifier feature files first, because those stages skip outputs that exist; `git checkout -- results` restores them if the run is abandoned. It does not run `shahid.make_docs` (it rewrites `docs/RESULTS.md`, a document): run it by hand afterwards and review the diff. `compare` ignores stamps and wall-clock fields (`shahid.verify_repro.strip`), reads parquet by value, ignores the commit-bound `detector_version` and hash chain of the decision logs, does not compare images, and exits 0 only when every file is identical. The cadence and Tunisia result files cannot be regenerated (their code is absent) and stay as they are. Runtime and disk figures are ESTIMATES until the first full run.

After the restamp is merged, point the claims ledger at the new stamps. First rerun any step whose result `phase2` changed after the restamp base (today `python -m shahid.business_model`, because `results/business/business.json` gained BIZ-07 after `9c990cf`). Then `python -m shahid.ledger_commits` (dry run: per row the stamp read from the result file, the ledger's commit and an action; exit 1 on any `FLAG-missing` or `FLAG-multi`), then `python -m shahid.ledger_commits --write` (changes only the commit cell of `update` rows; `--exclude <file> ...` leaves rows citing those files alone, `--allow-flags` writes despite FLAG rows), then `python -m shahid.check_numbers` (LEVEL 4 missing should fall). Before the restamp the dry run mostly reports `FLAG-missing`, as expected.

### What the first full restamp changed (invariant I7)

The full restamp at 9c990cf (59 steps, 298 result files compared) reproduced every file except those below. The record is `docs/process/reviews/T04_compare.md`.

- Floating-point noise from the machine-learning refits: `results/p3/p3_dev.json` (one leaf, `thresholds.d2`, about 1e-13) and `results/cp4_expected_load.json` (334 leaves, relative size up to about 1e-8). The values were regenerated and committed as produced; no reported figure changes. A rerun on another machine or library version can differ at this size.
- `results/demo/*.json`: only `record.detector_version` changes (it names the commit of the run); the demo evaluation files are identical.
- `results/checker_limits.json` changes for a real reason: it measures the number checker against the current ledger, which grew from 374 to 936 values since Phase 1. It is rerun on `phase2` at the end, before G3, because later tasks add ledger rows.
- The classifier-study feature files are working files, gitignored, and not part of the commit.
