# PROGRESS

Append-only record of the final window (8-10 Dec 2026). One entry per task step: date and time
(Africa/Tunis, UTC+1), task, change, commands with exit codes, verify result. Newest entry at the bottom.
Earlier work is recorded in `docs/process/SESSION_LOG.md` and `docs/process/verification_log.jsonl`.

## 8 Dec 2026, Phase 0, task GOV: agent governance files

- **Known-good tag:** `known-good-1796757351` on `3ee5d0f` (the `phase2` head at the start of the window),
  made with the Bash tool. Local only: not pushed (I8).
- **Where:** worktree `../shahid-wt-GOV`, branch `p2/GOV` from `phase2` at `3ee5d0f`.
- **Change:** CLAUDE.md merged with the window's rules and corrected to describe the repository (table
  "Reconciliation, 8 Dec"); new AGENTS.md, SKILLS.md, DECISIONS.md (W1-W8), this file, and the task manifest
  `scripts/verify/tasks/GOV.yaml`. No code, config or result changed.
- **Scenario check** (Verify gate, part 2) at `3ee5d0f`, in a scratch clone outside the repository:
  - `python -m shahid.demo_day <name>` then `python -m shahid.demo_eval <name>` for `calm`, `feeder_outage`,
    `feeder_outage_morning`, `concentrator_comms` and `both_at_once`: all ten commands exit 0, and every
    regenerated decision log verifies (`explain.verify_log`).
  - Compared with the committed files through `shahid.restamp.same`: `<name>_log.jsonl` and
    `<name>_eval.json` are identical for all five. Each `<name>.json` differs in one field only,
    `groups[].record.detector_version` (committed `bayes@a28029b`, regenerated `bayes@3ee5d0f`), on every
    group. That field carries the commit, and `same` strips it from logs but not from replay JSON.
  - First comparison exited 1: the comparison script could not import `shahid` because it ran from outside
    the clone. Rerun from inside the clone: the result above.
  - Verdict: all five scenarios reproduce their committed replays, so these ten files are current under
    invariant 4 (a).
- **Fresh-clone check** (Verify gate, part 3) at `3ee5d0f`:
  `QUICKSTART_PY="$SHAHID_PY" SHAHID_WORKERS=2 bash scripts/check_quickstart.sh`, 20:22 to 20:45: exit 0,
  `QUICKSTART PASS`. In the clone: full pytest exit 0 (no failure; counts in the GOV entry of
  `docs/process/verification_log.jsonl`), `check_numbers` exit 0, `shahid.demo` exit 0, console HTTP 200.
- **Optional tooling, claudex-loop:** reviewed, not installed. It needs the Codex CLI, which this machine
  does not have; its child session runs with every hook disabled, which would switch off the git guardrail
  (I8); and it writes its own PLAN.md, which would collide with this window's.
- **Documents-only checks for GOV:** run on the commit; result in the next entry.

## 8 Dec 2026, Phase 0, task GOV: checks and merge

- **Commits on `p2/GOV`:** `c8b28a6` "chore: agent governance files"; `588d977` fixes the one failure (V9:
  SKILLS.md has a table but did not say SIMULATED; one line added).
- **Documents-only checks** on `588d977`, base `3ee5d0f`: V2, V3, V7, V9 and V10 exit 0 (`bash
  scripts/verify/v2_numbers.sh GOV`, `v3_hygiene.sh`, `v7_doc_numbers.sh`, `python
  scripts/verify/v9_simulated_labels.py GOV`, `v10_dod.sh`); `pytest tests/test_hygiene.py
  tests/test_export.py` exit 0. V3 and the DoD diff check confirm no code, config or result changed.
- **Merged** `--no-ff` into `phase2` as `0ddaad2`. Not pushed (I8).
- **Phase 0 discrepancies** found and corrected in the files: CLAUDE.md, table "Reconciliation, 8 Dec".
  Open for the team lead: DECISIONS W2 (the meaning of "current" in invariant 4) and W8 (freeze 10 Dec
  14:00 against the brief's 12 Dec deadline).

## 8 Dec 2026, Phase 1, task GAPS: gap analysis

- **Read, in order:** the brief, the submitted proposal (the 10-page repository copy), the Engineering
  Handbook (text extracted with page markers, outside the repository), then the code and the results.
- **Code review of the hot paths** (`/engineering:code-review`): `shahid/policy.py`, `shahid/detect.py`,
  `shahid/explain.py` (log chain), `shahid/live.py`, `shahid/runtime_hooks.py`, `shahid/bulletin.py`,
  `shahid/demo_day.py`, `ui/app.py`, `ui/state.py`, `ui/oplog.py`. Findings CR-01 to CR-07 are rows of GAPS.md.
- **CR-02 confirmed by run** in a scratch clone at `3ee5d0f`, `python -m shahid.live calm <event>`, each exit 0:
  - `outage:feeder=3@22:30+4`: the 37-meter OUTAGE group at 22:30.
  - `outage:feeder=3@22:45+4` and `outage:feeder=3@23:00+4`: no group of the injected meters.
  - `outage:feeder=3@10:00+1`: no group of the 37 meters; the one-meter 10:00 group of `calm` becomes a
    two-meter COMMS_FAILURE group.
  - `comms:concentrator=2@14:00+1`: no group of the injected meters.
- **Staleness audit** of the tracked results JSON: a script outside the repository reads each stamp and runs
  `git diff --name-only <stamp commit> HEAD` over the producer's import closure and the configs and data it
  names; each candidate was then read. Method and classes in GAPS.md.
- **Change:** GAPS.md, this entry and `scripts/verify/tasks/GAPS.yaml`. No code, config or result changed.

## 8 Dec 2026, Phase 2, task PLAN: the plan for the window

- **CR-02, more cases** (scratch clone at `3ee5d0f`, `python -m shahid.live calm <event>`, each exit 0):
  `comms:concentrator=2@14:00+2` and `+3` give the 22-meter COMMS_FAILURE group (route R3);
  `outage:feeder=3@10:00+2` gives a 38-meter COMMS_FAILURE group, route G1-fits-neither (the outage merges with
  the one-meter 10:00 group of `calm`); `comms:meter=5@12:00+2` and `+3` give a one-meter group. Two intervals
  suffice for every kind of event: the limit is K.
- **Which results files reach the report or the pitch** (a value search by a script outside the repository;
  an upper bound, since a coincident value counts): 46 of the 70 "by reading" files; 4 of the 12 that need a
  value check (`p2/confirm.json`, `p2/v2_select.json`, `p2/v2_dev.json`, `diagnostics/export_groups.json`);
  5 of the 15 unverifiable ones (`cp5_gap.json` and four reproduction records); all 5 not-regenerable ones.
- **Value check started** at 21:11 as the one-shot scheduled task `SHAHID_stale_check` (hidden window), in a
  cold scratch clone of `08d94eb` outside the repository, `SHAHID_WORKERS=2`: `p2cache`, `p2_v2 select`, `p2_v2
  diagnose`, `p2_confirm simulate`, `p2_confirm evaluate`, `diag_export`, `cp8_single_meter`, `refit_check`,
  `cp10`, then `demo_day` and `demo_eval` of the four other demo days; then every rewritten tracked file is
  compared with the committed one through `same` (replay JSON without `detector_version`). It writes nothing in
  the repository. Result: in a later entry.
- **GAPS.md corrected:** the class "CURRENT by reading the diff" met neither (a) nor (b) of invariant 4; it is
  now "UNCHANGED BY READING, not yet current", pending PLAN.md D1.
- **Change:** PLAN.md, GAPS.md (that class and row G39), this entry, `scripts/verify/tasks/PLAN.yaml`. No code,
  config or result changed.

## 8 Dec 2026 21:50, GO, task GO: the team lead's answers recorded

- **GO:** the team lead approved PLAN.md with D1 to D7 as recommended, and chose this session as the
  orchestrator for Phase 3 (the other open sessions stay idle).
- **Known-good tag:** `known-good-1796763076` on `46f2703` (the `phase2` head at GO). Local only (I8).
- **Where:** worktree `../shahid-wt-GO`, branch `p2/GO` from `46f2703`.
- **Value check** (`SHAHID_stale_check`, started 21:11): still running at 21:47, on its first step
  (`p2cache`). It writes `stale_run.log`, `stale_result.json` and `stale_task_exit.txt` in the scratch folder
  of the session that started it; it compares with the files of the main checkout, so nothing that changes
  `results/` is merged into `phase2` before it ends. Its scripts were copied to this session's scratch folder.
- **Compute:** commit headroom 9.6 GB, under the 10 GB needed to run a check beside the value check. Heavy
  checks wait until it ends.
- **Change:** CLAUDE.md (window status, invariant 4 with clause (c), the reconciliation row), PLAN.md (GO
  record, task IDs REPORTPDF, DECKPDF, VIDPICK, T6 scope adds the pitcher's guide), DECISIONS.md W9, GAPS.md
  (the class relabelled), this entry, `scripts/verify/tasks/GO.yaml`. No code, config or result changed.

## 8 Dec 2026 22:05, Phase 3, task LIVE: the live injection accepts only what the detector can show

- **Why:** CR-02 and CR-03 (GAPS.md, PLAN.md T2, D10, D11). On the `calm` day an outage injected at 22:45 or
  23:00, or any one-interval event, gave no group; and an exception of `live.run` other than ValueError or OSError
  would reach the console page as a traceback.
- **`shahid/live.py`:** `detector_limits()` reads K and L_max the way the detector does (`detect.DEFAULTS` overridden
  by `results/detector_params.json` "fitted"; path in `live.PARAMS`) and returns K, the last start (96 - K - L_max,
  that is 22:30 with the frozen values) and K + L_max. `validate` refuses an event shorter than K intervals and one
  that starts after the last start, each with one plain sentence; the start check now comes before the "end within
  the day" check, so 22:45 with the form's default duration names the real limit.
- **`ui/app.py`:** `live_inject` validates first (a refusal is shown as one sentence), then runs inside
  `except Exception`: one fixed sentence on the page, `traceback.print_exc()` to stderr (D11), the stored days and
  the open scenario unchanged.
- **Tests:** `tests/test_live_validate.py` (no simulation: limits read from the file, accepted and refused cases for
  an outage, a concentrator and a meter, spec form), `tests/test_ui_live_guard.py` (`live.run` mocked: RuntimeError
  survived, traceback on stderr, limit sentence shown, no simulation), `tests/test_live.py` (two refusal cases
  added; the old 23:30 case now names the start limit, a 22:00 start of 4 h keeps the "end within" case).
- **Documents:** `ui/README.md` (limits and the failure sentence), `pitch/demo_script.md` (optional live-injection
  section). `check_numbers --doc` on both: unmatched 0. Not changed, outside the allowed paths: `docs/BRIEF_COVERAGE.md:68`,
  `READ_ME_FIRST.md:53`, `docs/process/guide/g6_limits.tex:54` (they describe live injection without the limits;
  none states a wrong limit), `docs/process/onboarding/` (the orchestrator rebuilds it).
- **Replays unchanged:** `validate` and the console guard are only called on the live path (`live.run`, the console
  form); `shahid/demo_day.py`, `detect.py`, `policy.py`, `configs/` and `results/` are not touched, and the five stored
  replays are written by `shahid.demo_day`, which never calls `live.validate`.
- **Console guard, second pass:** the import of `shahid.live` and `validate` sit in their own `try`: a refusal is
  one sentence; any other exception (an unreadable `detector_params.json`, a failed import) gets the same fixed
  sentence and a stderr traceback (test `test_console_survives_an_unreadable_parameter_file`).
- **Why not `demo_day.frozen_params()`:** it reads `results/detector_params.json` relative to the working
  directory; `live.PARAMS` is the same file, found from the module, and the test can point it elsewhere. K and
  L_max are the same in both (both take the "fitted" block over `detect.DEFAULTS`).
- **Commands (compute hold: no simulation of mine):**
  - `$SHAHID_PY -m pytest -q -p no:cacheprovider tests/test_live_validate.py tests/test_ui_live_guard.py tests/test_hygiene.py`: 43 passed, exit 0
  - `$SHAHID_PY -m pytest -q -p no:cacheprovider tests/test_live.py -k "validate or spec or fifth"`: 13 passed (the 6 simulating tests deselected), exit 0
  - `git diff HEAD --quiet -- results/ shahid/detect.py shahid/policy.py configs/ ui/panels/`: exit 0
  - `$SHAHID_PY -m shahid.check_numbers --doc ui/README.md`: unmatched 0, exit 0; same for `pitch/demo_script.md`: unmatched 0, exit 0
  - `VERIFY_FAST=1 bash scripts/verify/run_all.sh LIVE` on `a7f27d9`: verdict PASS, exit 0 (its fast subset of 6 test files, 92 passed, 1 skipped, ran test_live.py including its simulating tests); re-run on `c214474`: verdict PASS (V1 to V10 all exit 0), exit 0.
