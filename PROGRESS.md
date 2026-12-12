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

## 8 Dec 2026 22:02, Phase 3, task VIDPICK (PLAN.md T8): the submitted demo video named

- **Where:** worktree `../shahid-wt-VIDPICK`, branch `p2/VIDPICK` from `1ed4bed` (tag `known-good-1796763392`).
  ID `VIDPICK`, not `VIDEO`: the branch `p2/VIDEO` exists. Done before T6, not after it (PLAN.md section 6):
  T6 has not started and branches from `phase2` after this merge, so the files are still written in sequence.
- **The file (D5):** `video/build/shahid_demo_short_subtitled.mp4`, sha256 `5afdfffd...` (in full in
  `video/README.md`), the same as the copy in the team lead's video backup. `ffprobe`: Full HD, the 2:55 of the
  table in `video/README.md`.
- **Label check (I4):** one frame per second over the whole cut (`ffmpeg -vf fps=1`), the tag-orange pixels of the
  top band counted by a script outside the repository, then the frames without them read by eye: the Manim scenes
  carry the scene tag, the console scene its header chip; one frame is the crossfade between them (both tags
  fading); the closing card's last seconds have no tag, but its footer line says SIMULATED. The GUARDTAG problem is
  not in this cut.
- **Numbers on screen** (frames read by eye): 0.723 / 0.000 / 0.009 and 72.3% / 27.7% (C7-01, CLF-03), 4.6 against
  9.8 and 1.93 (P11 rows), 34 meters at 18:00 and M and R (C9-01). None comes from the files D2 withdraws (TN-*,
  CAD-*, TBL-03). The storyboard row "one limit: hourly readings" described an older version of the scene: corrected.
- **Change:** `README.md:10-11` (the console video exists and is uploaded; not in the repository),
  `video/README.md` (the submitted file, its sha256, the label check), `pitch/FALLBACK_KIT.md` (the demo video and
  the explainer as two rows), `video/STORYBOARD.md` (short-cut scene 4 row), the pitcher's guide source (`s04_trace`
  row R8, `sA_gaps` first item). The guide PDF is not rebuilt here: T9 rebuilds it once at the submission commit.
- **For T9's guide rebuild:** the guide still says the cold start is in no method document (T5 fixes that), has no
  demo limit for late or short events (T2), gives 12 Dec as the deadline (D4: freeze 10 Dec 14:00), and quotes
  Tunisia-study numbers (T6).
- `check_numbers --doc` on each changed file: unmatched 0 (README 55 numbers, FALLBACK_KIT 40, video README 29,
  STORYBOARD 508, sA_gaps 20, s04_trace 24).

## 8 Dec 2026 22:02, Phase 3, task NOTES: method limits and the privacy law
- **Change:** `docs/METHOD.md` (section "Where the method does not decide": first 14 days and onsets after 22:30, `shahid/detect.py:164`), `docs/LIMITATIONS.md` items 35 to 37 (CR-04, CR-01, CR-05), `docs/INTEGRATION.md` (guard before `detect.arrays`), `docs/SHARING_PROTOCOL.md` section 5 (the Tunisian organic personal-data law in force, with sources; the bill's adoption not confirmed), `docs/BRIEF_COVERAGE.md` (A4.2, A2.5, log row), `docs/process/ledger_pending/NOTES.md` (the law's number and the bill's article count), `scripts/verify/tasks/NOTES.yaml`. No code, config or result changed.
- **Commands:** check_numbers --doc on the five documents: unmatched only the two pending numbers; v3, v7, v10, v9: ok; pytest tests/test_hygiene.py tests/test_export.py: 5 passed, exit 0; v2 fails only on those two.
- **Orchestrator, at review** (22:20): the two pending numbers added to `docs/number_allowlist.yaml` as
  per-file rows of SHARING_PROTOCOL and BRIEF_COVERAGE; the law's text named as hosted by the statistics
  institute, not the Journal Officiel (the PDF was downloaded and read: the law's title and Articles 1-2). The
  cited code (`shahid/detect.py:164`) and the command `python -m shahid.collective privacy` were checked.

## 8 Dec 2026 22:30, Phase 3, task REPORTPDF (PLAN.md T3): the report PDF builds

- **Where:** worktree `../shahid-wt-REPORTPDF`, branch `p2/REPORTPDF` from `1356814`; no commit on it.
- `latexmk -pdf -interaction=nonstopmode main.tex` in `report/` (pdflatex with the MiKTeX installer disabled): exit 0,
  14 pages; `report/main.log`: no undefined reference or citation, no overfull box. Contact sheet of every page read
  for layout: tables and figures inside their columns, no empty page. Nothing to fix in `report/`.
- The PDF is git-ignored (`.gitignore:48`) and stays uncommitted (D6). The page-by-page reading against GAPS.md moves
  to T9's rebuild, after T6 has changed the report's numbers.
- **Records:** verification-log lines for GO, VIDPICK and NOTES appended with this entry.

## 8 Dec 2026 23:10, Phase 3, task INV4 (PLAN.md T6): invariant 4 applied to the report and the pitch

- **Where:** worktree `../shahid-wt-INV4`, branch `p2/INV4` from `93016de` (tag `known-good-1796764788`).
- **Rows withdrawn (D2):** every ledger row that cites one of the five files whose code is lost (TBL-03, CAD-*,
  TN-*), plus RPT-02, which `shahid/report_numbers.py` computes from the reporting-interval study's
  `summary.json`. The rows stay, marked "NOT REPRODUCIBLE: code lost ... withdrawn from the report and pitch,
  DECISIONS W9" (the date is in W9: a date in the claim cell would be checked against the result file).
- **How the occurrences were found:** two scripts outside the repository. One classifies each number of the target
  files by the rows it matches (withdrawn rows only, or also kept rows) and lists every line that cites a withdrawn
  row by ID; the other searches the distinctive values of the withdrawn rows as text. Every hit was read: most were
  coincidences (0.036 is CLF-02, 0.996 is C9-01, the 34 meters are C9-01, rehearsal minutes, slide numbers, TikZ
  coordinates). "rural3 47 of 48" in the guide is TN-LOSS and was missed by the first script: the second found it.
- **Rephrased, finding kept in words:** report sections 09 (reporting interval), 11 (no transformer meter: the
  policy route `U-witness-unsupported`, which the current code has; the Tunisia transfer finding; the item on the
  two lost studies now says their numbers are not reported), 12 (prerequisites); `pitch/deck.md`, `pitch/qa.md`
  (Q6, Q7, Q28, Q29), `pitch/speaker_script.md` (slide 9), `pitch/slides/deck.tex` (limits table),
  `pitch/FALLBACK_KIT.md`, `READ_ME_FIRST.md` (limits table); the pitcher's guide sources (s08, s09, s10, s11, s12,
  sA). `video/STORYBOARD.md` and `video/README.md`: the short cut and the explainer show none of these numbers; the
  summary cut (not submitted) shows two of CAD-4 and is marked "not shown as it stands". The two study READMEs say
  their numbers are withdrawn.
- **D3:** the reproduction record CP11-REPRO2 is cited as a dated record (10 Oct 2026, commit `5ecffc9`) beside this
  window's fresh-clone quickstart check (8 Dec, PROGRESS.md GOV entry) in report section 13, READ_ME_FIRST, qa.md and
  the guide.
- **Not changed:** `docs/RESULTS.md`, `docs/LIMITATIONS.md`, `docs/EXTENDED_REPORT.md` and the study folders keep the
  numbers as records (invariant 4 covers the report and the pitch). `pitch/demo_script.md` had no hit (task LIVE edits
  it). The guide PDF is not rebuilt here (T9).
- **Checks:** `check_numbers` LEVEL 1-3 unmatched 0, LEVEL 4 NEW 0; `check_tables` unmatched 0; `check_numbers --doc`
  on every changed file unmatched 0; greps for the withdrawn IDs and distinctive values in the report, pitch,
  READMEs and guide sources: none. `latexmk` of the report: exit 0, no overfull box, no undefined reference;
  the guide compiles (two pdflatex passes, exit 0, no overfull box).

## 9 Dec 2026 00:55, Phase 3, task DECKPDF (PLAN.md T4): the deck PDF builds

- **Where:** worktree `../shahid-wt-DECKPDF`, branch `p2/DECKPDF` from `0c45d01`; no commit on it.
- `latexmk -pdf` in `pitch/slides/` (pdflatex with the MiKTeX installer disabled): exit 0, 11 pages, no undefined
  reference. The log has three small overfull boxes (two vertical, one horizontal at a frame end, a few points
  each); the contact sheet of every page shows nothing cut or overlapping, so nothing to fix in `pitch/slides/`.
- The PDF stays uncommitted (D6); T9 rebuilds it at the submission tag and records its sha256.
- **Records:** the INV4 verification-log line appended with this entry.

## 9 Dec 2026 13:40, Phase 3, task LIMITS: the NOTES limits reach the report, the business case and the pitcher's guide

- **Where:** worktree `../shahid-wt-LIMITS`, branch `p2/LIMITS` from `74e1d48`; documents only.
- **Report** (`report/sections/11_limitations.tex`): two items after the frozen quirks. The no-verdict windows (the
  first two weeks of a feeder's history; late onsets in a day-long window; CR-04, `docs/METHOD.md`), and the
  unsigned head anchor of the decision log (CR-05). The report still builds without an overfull box or an undefined
  reference, and keeps its page count.
- **Business case** (`docs/BUSINESS_CASE.md`): the audit-log bullet and the audit-store row say the anchor must be
  kept apart or signed, citing the LIMITATIONS item.
- **Pitcher's guide sources:** the edge-case item and the gaps item no longer say that no method document states the
  cold-start rule (false since NOTES); the title table adds the team freeze (D4). The guide compiles (two passes,
  no overfull box); its PDF is restored to the committed one and rebuilt in T9.
- **Not changed:** the Phase 2 working guide (`docs/process/guide/`) describes the state of 25 Nov on its title
  page, so it stays as written, like the other dated records. Its live-injection line and the live-injection lines
  in `READ_ME_FIRST.md` and `docs/BRIEF_COVERAGE.md` follow LIVE's merge. `docs/LIMITATIONS.md` (NOTES) already
  says the console's live injection refuses events it cannot decide: that is true only once LIVE is merged.
- **Checks:** `check_numbers --doc` on each changed file unmatched 0.

## 9 Dec 2026 17:50, Phase 3, task STALE (PLAN.md T7): the value check applied

- **Where:** worktree `../shahid-wt-STALE`, branch `p2/STALE` from `8045bbb`; GAPS.md only.
- **The run:** a cold clone of `08d94eb` (no results, code or config change from there to `8045bbb`), started
  8 Dec 21:11 as a hidden scheduled task. The laptop restarted overnight after `refit_check`; the rest was resumed
  9 Dec 13:05 in the same clone and ended 17:32 (the laptop was in standby for most of the afternoon; a keep-awake
  task now holds it awake on AC until the freeze). Every step exited 0 except `cp10`.
- **Equal by value** (`shahid.restamp.same`; `detector_version` dropped from replay JSON): `p2/confirm.json`
  (P2C-01: clause (c) stands), `p2/v2_dev.json`, `p2/v2_select.json`, `p2/v2_params.json`,
  `diagnostics/export_groups.json`, `cp8_single_meter.json` (the spot file of clause (c)), the four other replay
  days with their evaluation files, logs and anchors; `refit_check`: the refit equals `detector_params.json`
  exactly. `cp5_gap.json` (C5-01), regenerated in the same clone afterwards: equal by value.
- **`cp10.json`:** its run stopped before writing: `base_rates` reads `results/records/ff_semiurb5__groups.parquet`,
  which is gitignored and written only by `python -m shahid.records` (a stage the value check did not include).
  Read instead (clause (c)): of `shahid/explain.py`, cp10 calls only `load_escalation` and `escalate`, identical at
  its stamp `9c990cf` and at HEAD as syntax trees; `configs/escalation.yaml` is unchanged; the `scenario.py` and
  `inject.py` change is the default-off `witness_fault`, set only in `configs/demo_scenarios.yaml`; every result
  file it reads differs from its stamp-time version in stamp fields only (`commit`, `date`, `python`,
  `platform`). So it moves to the clause (c) class; no value of it was found different.
- **GAPS.md:** the value-check row becomes "CURRENT, regenerated 9 Dec in a cold clone (T7)"; `cp10.json` joins the
  clause (c) row; `cp5_gap.json` and `p2/v2_params.json` leave the unverifiable row; G39 closed. No file is stale,
  so nothing is regenerated in the repository and no ledger row changes.

## 9 Dec 2026 12:15, Phase 3, task SPLIT (PLAN.md F1): the split note, code and tests; go/no-go run not yet done

- **Where:** worktree `../shahid-wt-SPLIT`, branch `p2/SPLIT` from `93016de` (rollback tag `known-good-1796764788`).
- **Order (I3):** task manifest `8631a0e`, then protocol 16 `369c8f7` (`docs/process/protocols/16_split_note.md`,
  development-only, rule and go/no-go registered) before any code; addendum A `8c4952f` before any run (template
  location, console cut, the `all_paths` cross-check); then the code.
- **Change:** `shahid/split.py` (new: blocks from the context zones and concentrators, every assignment scored with
  the frozen detector's terms, the registered rule, the template `split.explain`); `shahid/demo_day.py`: one new
  group field `split` (the note and its filled sentence `text`); `tests/test_split.py` (new);
  `tests/test_no_leak.py` (a source test for `shahid/split.py`); `docs/process/ledger_pending/SPLIT.md` (no row
  before the run). Not changed: `shahid/detect.py`, `shahid/policy.py`, `shahid/explain.py` (orchestrator: its
  importers' results are being certified), `configs/`, every `results/` file. Verdict, route, logged explanation
  and decision log are unchanged.
- **Console line cut, PLAN.md section 7** (first cut item; the schedule lost more than four hours): `ui/` is at
  `phase2`. F1 ships as the replay field, the module, its template and its tests.
- **Equivalence (PLAN.md F1):** with one block the split's log-odds and score equal `detect.score`'s
  likelihood ratio plus prior and posterior with `==`, on a synthetic grid and on every stored lead of the nine
  committed replays (`test_one_block_is_the_detector_exactly_*`).
- **Commands** (compute hold: nothing simulated):
  - `pytest -q tests/test_split.py`: `16 passed, 2 skipped`, exit `0`. The two skipped are the go/no-go tests,
    which wait for replays that carry the field.
  - `pytest -q tests/test_no_leak.py -k source`: `2 passed`, exit `0`.
  - `scripts/verify/` V2, V4, V5, V7, V8, V9, V10 for SPLIT: each exit `0`. Not run (they simulate or start the
    console): V1 (its fast subset runs all of `test_no_leak.py`), V3 (the same file), V6 (the UI tests), so no
    `run_all.sh`.
- **Readers of the replay group:** each reads named keys; `tests/test_schemas.py` validates only
  `record` and `escalation` against `schemas/verdict.schema.json`, and `split` is in neither, so the new key is
  tolerated.
- **Next (orchestrator's compute queue):** `python -m shahid.demo_day` (the nine days) in this worktree, then
  `pytest -q tests/test_split.py` for the go/no-go and a by-value comparison with the previous files without the
  `split` key; on GO the replays and logs in their own commit, on NO-GO `git checkout -- results/demo`, addendum B
  and finding 17.

## 9 Dec 2026 19:45, Phase 3, task SPLIT (PLAN.md F1): the go/no-go run gave NO-GO; the feature is dropped

- **The run** (orchestrator, as a hidden scheduled task beside the combined gate GL; commit headroom 17.7 GB):
  at `2df1f8a`, `python -m shahid.demo_day` (the nine days), `python -m shahid.demo_eval` (the eight days with an
  evaluation file), `pytest -q tests/test_split.py`, and a by-value comparison with the committed files with the new
  `split` key removed. `demo_day` and `demo_eval` exit 0; every regenerated replay, log, anchor and evaluation file
  equals the committed one apart from that key. `tests/test_split.py`: `test_go_no_go` fails, the other tests pass.
- **NO-GO, as registered** (protocol 16, addendum B): condition 1 fails, because the `feeder_outage` 10:00 group is
  `cannot_split` (its best assignment is the true one, but it does not beat the next by the band); condition 2 holds
  (no group on the nine days is split, so none wrongly). The rule is not revised.
- **Change:** the replays are restored; `shahid/demo_day.py` and `tests/test_no_leak.py` back to their `phase2`
  version, `shahid/split.py` and `tests/test_split.py` removed, so the branch's net change is documents only:
  protocol 16 with addenda A and B, finding 17, `docs/LIMITATIONS.md` item 38 (the negative result in words), the
  pending ledger note (no row) and this manifest. The code that produced the result stays in the history at
  `2df1f8a`, reachable from `phase2` after the merge.

## 8 Dec 2026 22:08, Phase 3, task GATE: one command for gate part 2

- **Change:** `scripts/verify/scenarios.sh` (with its helper `scripts/verify/scenarios_compare.py`) runs Verify gate
  part 2 in one command: a cheap local clone of the committed HEAD in a scratch folder outside the repository
  (`VERIFY_SCRATCH`, else `mktemp -d`; exit 2 with a message under 7 GB free; the clone is removed at the end),
  `shahid.demo_day` then `shahid.demo_eval` for the five scenarios, the committed `results/demo/<name>.json`,
  `<name>_log.jsonl` and `<name>_eval.json` compared with the regenerated ones through `shahid.restamp.same` (the
  replay JSON first loses `groups[].record.detector_version`; `shahid/restamp.py` unchanged, PLAN.md D9), then
  `shahid.explain.verify_log` on each log. The regenerated files are deleted in the clone before the run, so a
  command that wrote nothing cannot look equal. One JSON line on stdout (per scenario and file: equal, first
  differing leaves); exit 0 only if everything matches, 1 on a difference or a failed command, 2 blocked.
  `scripts/verify/selftest.sh` gains one break (a verdict of the committed `calm` replay changed; expects exit 1 and
  the leaf `groups[0].verdict` in the line). `docs/REPRODUCE.md` names the command and what it proves (nothing
  changed, not that a verdict is right; DECISIONS W4). Manifest `scripts/verify/tasks/GATE.yaml`.
- **Not run (compute hold, value check still running):** `scenarios.sh` end to end, `selftest.sh`, `demo_day`,
  `demo_eval`. They are queued by the orchestrator after the value check.
- **Commands and exit codes:** `bash -n scripts/verify/scenarios.sh` and `selftest.sh` 0;
  `VERIFY_MIN_FREE_GB=99999 bash scripts/verify/scenarios.sh` 2 (BLOCKED line, nothing created);
  light check of the comparison on the committed `calm` and `feeder_outage` files (itself: equal, exit 0;
  `detector_version` changed: equal; one verdict changed: differs at `groups[0].verdict`, exit 1; tampered log:
  `verify_log` rejects, exit 1; failed command exit: exit 1) 0; `python -m shahid.check_numbers` LEVELs 1-3 0
  unmatched; `VERIFY_FAST=1 bash scripts/verify/run_all.sh GATE` exit 0, PASS at `550ee30`.
- **Change in files:** `scripts/verify/scenarios.sh`, `scripts/verify/scenarios_compare.py`,
  `scripts/verify/selftest.sh`, `scripts/verify/tasks/GATE.yaml`, `docs/REPRODUCE.md`, this entry. No product code,
  config or result changed.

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

## 9 Dec 2026 13:25, Phase 3, combined gate GL: GATE and LIVE verified together

- **Where:** worktree `../shahid-wt-GL`, branch `p2/GL` from `8045bbb`: `p2/GATE` and `p2/LIVE` merged into it (the
  PROGRESS.md conflicts resolved by keeping both entries), then the orchestrator's follow-ups in one commit. One
  full Verify gate runs on this head; if it passes, `p2/GATE` and `p2/LIVE` are merged into `phase2` in the same
  order and the merged tree is checked equal to the tested one.
- **Governance (GATE):** CLAUDE.md gate part 2 names `bash scripts/verify/scenarios.sh`, the commands block lists
  it, the reconciliation row says it exists since task GATE; AGENTS.md names it in the gate line.
- **Documents (LIVE):** `READ_ME_FIRST.md`, `docs/BRIEF_COVERAGE.md` and the pitcher's guide architecture section say
  the live injection accepts only events the frozen detector can decide and refuses the others with one sentence.
  With this merge `docs/LIMITATIONS.md` item on the no-verdict windows (NOTES) is true of the console too.
- **Correction:** the LIMITS entry above is timed 13:40; it was written at about 13:10.
- **Checks so far:** `check_numbers --doc` on each edited document unmatched 0.

## 10 Dec 2026 05:50, Phase 4, task SUBMIT (PLAN.md T9): the submission documents

- **Where:** worktree `../shahid-wt-SUBMIT`, branch `p2/SUBMIT` from `4554608`, with `phase2` merged in at `b6812b3`.
- **CHANGELOG.md** (new, one page): what Phase 2 built, what was tested and not adopted or not met (detector
  version 2, the Phase 1 load promise, the negative monitor results, the split note), what was withdrawn (the
  numbers of the two studies whose code is lost), and the integrity rules; numbers only in the report's section
  "Changes since Phase 1". Linked from the README; added to the export's allow-list in
  `scripts/export_submission.sh`, which would otherwise have left it out (dry run: it is listed).
- **READ_ME_FIRST.md:** the deliverables row names the submitted demo video (the console short cut, D5), not only
  the explainer.
- **Pitcher's guide:** the state lines say it was written at `1171340` and updated for the submission tag; the
  PDF is rebuilt (three passes after the title table was shortened: no overfull box, no undefined reference).
- **Checks:** `check_numbers --doc` on the changelog and the guide's changed files unmatched 0.

## 10 Dec 2026 05:50, Phase 4, task EXPORTFIX (PLAN.md T9): no local folder in the export

- **Where:** worktree `../shahid-wt-EXPORTFIX`, branch `p2/EXPORTFIX` from `f5d243d` (tag `known-good-1796877784`).
- **Found by:** the final checks on the candidate `f5d243d` (export built, 852 files): a scan of the export for
  absolute paths hit `video/QUEUE.md` only, four lines naming folders on this laptop (the video environment in
  the T10 worktree, the team's video backup). `tests/test_hygiene.py` did not flag them: its pattern covers user
  folders (`Users`, `/home`, `AppData`), not other drive paths. The other hits in the export are a regular
  expression (`shahid/explain.py`) and a test string (`tests/test_numbers.py`). The final checks were stopped five
  minutes in; they restart on the merged commit.
- **Change:** `video/QUEUE.md` names a placeholder (`<video environment>`, `<T10 worktree>`) or "the team's video
  backup, outside the repository" instead. Rejected: leaving the file out of the export, because
  `video/README.md`, `video/build.py` and `pitch/demo_script.md` point to it, and the export's own pytest checks
  that links resolve. Not changed: the same kind of path in dated records (`docs/process/SESSION_LOG.md`,
  `docs/PHASE2_STATUS.md`, `docs/phase2/02_AUDIT_FINDINGS.md`, `docs/process/phase0/rerun.py.txt`), none exported.
  Widening the hygiene test's pattern would be a test change (full gate), so it waits until after the submission.
- **Correction:** the SUBMIT entry above is timed 05:50; it was written at about 05:30 (commit `b8c5b7b`, 05:32).

## 10 Dec 2026 08:10, Phase 4, task T9 SUBMIT: final checks PASS, tag `submission-2026-12-10`

- **Candidate:** `7c58b79` (the EXPORTFIX merge). Final checks as one hidden scheduled task, 05:49 to 08:03, nothing
  else heavy alongside, laptop on AC, 19 GB free at the end.
  - Judge export: `bash scripts/export_submission.sh --build <scratch dir>` exit 0:
    `853 files, one commit, no remote`. A scan of the export for local absolute paths finds one line, the
    EXPORTFIX manifest's own search pattern, no path. Then `bash <dir>/scripts/check_quickstart.sh` in it:
    QUICKSTART PASS (pytest `761 passed, 5 skipped, 2 xfailed` in 35 min; check_numbers; demo; console HTTP
    200), exit 0.
  - Fresh-clone check of the repository: `QUICKSTART_PY="$SHAHID_PY" bash scripts/check_quickstart.sh` cloned
    `7c58b79`: QUICKSTART PASS (the same pytest counts, in 95 min; check_numbers; demo; console HTTP 200), exit 0.
  - The first run, on `f5d243d`, was stopped after five minutes for EXPORTFIX (entry above); its outputs are
    kept outside the repository and are not counted.
- **Tag:** `git tag -a submission-2026-12-10 7c58b79` (annotated, local; not pushed, I8).
- **Upload files** (D6; not committed), sha256:
  - report PDF, 14 pages: `7669552ec7053b573cfa1eadb65b5e01260a74e8791f8016b5dde05eaee39f8a`
  - deck PDF, 11 pages: `a728c885aebc02278caed87b1382c71990a8acf7848410f16615b8c9f2c403e7`
  - demo video (the short cut with subtitles, D5): `5afdfffdedceb96dff180e09e4fc074782117203e9b5c0496c2949ffe31970b3`,
    equal to the hash in `video/README.md`
  The PDFs were built at `f5d243d`; `report/`, `pitch/`, `results/`, `shahid/` and `configs/` are unchanged from
  there to the tag (`git diff --quiet f5d243d 7c58b79`), so they are the tag's PDFs.
- **Status lines:** CLAUDE.md Status and the PLAN.md title say Phases 3 and 4 are done, with the push and the
  upload left to the team lead.
- **Left to the team lead:** push `phase2` and the tag (I8); upload the report, deck and video, and the membership
  proof (D6, D7).

## 10 Dec 2026 09:40, Phase 4, task G5FIX: the G5 review and its documents fixes

- **Where:** worktree `../shahid-wt-G5FIX`, branch `p2/G5FIX` from `5fc2a30` (tag `known-good-1796888977`).
- **G5:** CLAUDE.md lists a harsh-judge review (G5) that the approved plan did not schedule and that had not run. It
  ran on the tag `submission-2026-12-10` (reviewer-gate, Opus, fresh context, read-only, no heavy rerun), 08:21 to
  08:41 with one restart after a network error: PASS WITH FIXES, nothing critical, one finding that blocks the
  upload. Saved verbatim in `docs/process/reviews/G5.md` with a status table. Every finding was checked at the tag
  before it was fixed.
- **H1 (deck slide 5):** the title said "no false outage verdicts"; its zero column is the share of communication
  failures called an outage (P14-16), while version 1 makes fault-free false outage verdicts (P14-04). The title, the
  safety line, the speaker script, the Q&A notes (one answer about the harm of a false outage verdict now gives the
  fault-free rate first) and the pitcher's guide now say "no communication failure called an outage". A definition
  line added to the slide pushed its last line into the footer and was taken out again; the deck's overfull boxes are
  the same three as at the tag.
- **Report:** the restamp sentence says the restamp ran (M1); the CI sentence says what the runs showed, true whether
  or not VIDTEST is merged (L2); Douz and the minimum wage cite their sources, one new bibliography entry from the
  source named in `configs/business.yaml` (M2); H13 names the median and the trimmed mean (L1). CHANGELOG.md names the
  protocols whose order cannot be proven (M3). L3 (the split note in the report) not done: it is in CHANGELOG.md and
  LIMITATIONS item 38.
- **Builds:** report `14` pages, no overfull box, no undefined reference; deck `11` pages; guide `52` pages, no
  overfull box (its stray list-of-figures file removed). The report and deck PDFs are uploaded, not committed (D6);
  the guide PDF is tracked and committed.
- **Status lines:** CLAUDE.md and the PLAN.md title no longer name `7c58b79` as the submission; they point to the
  last T9 entry here.
- **Checks so far:** `check_numbers --doc` on the ten changed judge-facing and guide files, unmatched 0 each;
  `check_tables` exit 0.

## 10 Dec 2026 09:05, Phase 4, task VIDTEST: the judges' test run without ffmpeg; CI

- **Where:** worktree `../shahid-wt-VIDTEST`, branch `p2/VIDTEST` from `5fc2a30` (tag `known-good-1796888977`).
- **Found by:** checking the G5 reviewer's low finding L2 (the report says the CI was never run). It ran on every push;
  `gh run list` shows no green run since 29 Nov. From the logs: on 3 and 4 Dec (four runs) every test passed on
  Ubuntu and Windows and the last step, `run_all.sh baseline`, failed V3 because the demo step had restamped the
  tracked `results/demo_summary.json`; on 5, 8 and 9 Dec two tests failed,
  `video/test_beats.py::test_the_fast_approval_caption_ends_where_the_tamper_test_starts` and
  `::test_overlays_redraws_from_the_kept_take_and_its_marks` (`ffmpeg not found` on Windows, `KeyError: 'LOCALAPPDATA'`
  on Ubuntu). They fail the same way on any machine without ffmpeg, so a judge running the README's `pytest -q`
  would see two failures; this laptop has ffmpeg, so the quickstart checks passed. Reproduced here with ffmpeg
  hidden (no scoop shims or WinGet links on PATH, LOCALAPPDATA empty): `2 failed, 33 passed`.
- **Change:** the tests' helper `_overlay_filter` already replaces `build.run`; it now also replaces `build.ffmpeg`,
  which was called to build the command before `run`. No product or video-build code changes. The workflow restores
  `results/demo_summary.json` before the verification contract. `docs/REPRODUCE.md` says what the runs showed.
- **Checks so far, ffmpeg hidden:** `video/test_beats.py` `35 passed`; `video/` with the three test files added
  since `8045bbb` (`test_live.py`, `test_live_validate.py`, `test_ui_live_guard.py`): `121 passed, 3 skipped`. The
  restore was tried in a scratch clone: after `python -m shahid.demo` only `results/demo_summary.json` is changed,
  and the clone is clean after the restore. The workflow itself runs only on a push.

## 10 Dec 2026 12:25, Phase 4, task T9 SUBMIT (round 2): final check PASS, tag `submission-2026-12-10b`

- **Why a second round:** the G5 review (`docs/process/reviews/G5.md`) found an overclaim on deck slide 5 that blocks
  the upload, and checking its finding L2 showed that two video tests fail on any machine without ffmpeg (VIDTEST).
  The first tag, `submission-2026-12-10` on `7c58b79`, is superseded; it is kept (no tag is deleted without the
  team lead's OK, I8). Correction: the G5FIX entry above is timed 09:40; it was written at about 09:15.
- **Candidate:** `6925e4a`, the VIDTEST merge. Its tree differs from `f765a0c`, where the full Verify gate passed
  (scenarios, `run_all.sh VIDTEST` V1 to V10, the fresh-clone check), only by the G5FIX documents, which passed the
  documents-only checks.
- **Final check** (hidden scheduled task, laptop on AC): `bash scripts/export_submission.sh --build <scratch dir>`
  exit 0: `856 files, one commit, no remote`; the local-path scan finds only the EXPORTFIX manifest's own search
  pattern. Then `bash <dir>/scripts/check_quickstart.sh` in the export, run as on a judge's machine (no ffmpeg on
  PATH, an empty LOCALAPPDATA, no reference-machine digests): QUICKSTART PASS (pytest `757 passed, 9 skipped, 2 xfailed`, no failure; check_numbers, demo, console HTTP 200), exit 0; the `4` more skips than on this laptop are the reference-machine digest tests.
- **Tag:** `git tag -a submission-2026-12-10b 6925e4a` (annotated, local; not pushed, I8).
- **Upload files** (D6; not committed), sha256:
  - report PDF, `14` pages: `97c599d14836cc2f11b028a2ce0b2e39de46c8c1ccde267515614ccaa9f01dae`
  - deck PDF, `11` pages: `4834b8c3a8ee63e308e0df9b588059f47489a7e04a3a079c51c85d463050279f`
  - demo video, unchanged: `5afdfffdedceb96dff180e09e4fc074782117203e9b5c0496c2949ffe31970b3`
  Both PDFs were built in the G5FIX worktree; `report/` and `pitch/` are unchanged from there to `6925e4a`.
- **Left to the team lead:** push `phase2` and the tag `submission-2026-12-10b` (I8); upload the report, deck and
  video, and the membership proof (D6, D7).

## 10 Dec 2026 21:40, Phase 4, T9 after the hand-over: phase2 on origin, CI green, the tag left to the team lead

- **Push:** the team lead approved publishing `phase2` and the tag `submission-2026-12-10b` (10 Dec). At 21:37
  `origin/phase2` was already `5057e41` (published by a human in the meantime; after a fetch, `0` commits left).
  The git guardrail hook (CLAUDE.md, plugin section) blocked the tag upload from this session, as designed; the team
  lead uploads the tag with the command in the hand-over. No other tag goes to origin.
- **CI:** run `48619754904` on `5057e41`, the first green run since 29 Nov: Ubuntu and Windows, pytest
  `757 passed, 9 skipped, 2 xfailed`, number and table integrity, the demo, and `run_all.sh baseline` PASS
  (V1 to V10 exit 0). This confirms VIDTEST on machines without ffmpeg.
- **Not done (team lead's choice, 10 Dec):** publishing the judge export as a public repository (D8).

## 10 Dec 2026 23:30, after the freeze, UIPOLISH (branch `p2/UIPOLISH`, not merged)

- **Asked by:** the user, a visual-only polish of the operator console (no behaviour, data or logic change). Made
  after the feature freeze, in worktree `shahid-wt-UIPOLISH` from `7697bd7`; rollback tag `known-good-1796941046`.
- **Change:** `ui/theme.py` rewritten (type scale, elevation and glass as CSS variables in the one stylesheet;
  section-header, icon-tile, empty-state and monospace helpers; shared axis and stroke settings for the charts);
  `.streamlit/config.toml` loads Inter and JetBrains Mono (DECISIONS W10); the panels use the shared section header
  and empty state; the inline presentation style of `ui/app.py` moved into the stylesheet; the top bar is a keyed,
  sticky glass container. The verdict glow selector never matched the hero card key before; it now marks decided
  verdict cards only. All `st.key` names, texts read by the video pipeline, and formatters are unchanged.
  `ui/README.md` describes the design.
- **Checks:** console UI, signature, hygiene and video console-walk and beats tests: `210 passed`, exit 0. Driven in
  a browser on the worktree console (every view, the showcase and all-paths days, the Present switch, offline
  fonts). The full Verify gate was not run: no merge is proposed before the team lead decides.

## 11 Dec 2026 00:10, UIPOLISH follow-up (branch `p2/UIPOLISH`, not merged)

- **Change:** the Evaluation view uses the shared section header too (every panel now has it); the one inline style
  this branch had added (the track-record row label) is a class in the stylesheet. The inline styles left in the
  panels were there before and carry values (bar widths, verdict colours, legend swatches).
- **Checks:** full pytest from the worktree (`SHAHID_REFERENCE_MACHINE=1`): `761 passed, 5 skipped, 2 xfailed`,
  exit 0, no tracked file changed. `check_numbers` exit 0 (LEVELs 1-3 unmatched 0). The video's page locators and
  texts (`video/console_walk.py`, `video/build.py`), counted on the old (`phase2`) and new console on the same
  scenarios, cursors and views with navigation only: the same counts and texts everywhere.
- **Not run:** the scenario suite and the fresh-clone check (no merge proposed). If the branch is merged, the
  report figure `docs/figures/console_situation.png` and the recorded demo video show the old look.
- **Correction:** the UIPOLISH entry above is timed 23:30; it was written at about 23:45.

## 11 Dec 2026 01:30, UIPOLISH Verify gate (branch `p2/UIPOLISH`, not merged)

- **Manifest:** `scripts/verify/tasks/UIPOLISH.yaml` (console tests, no `<style` outside `ui/theme.py`, the font
  line, `check_numbers` on `ui/README.md`, nothing outside the console and its records changed).
- **Part 1:** `bash scripts/verify/run_all.sh UIPOLISH` on `fc18247`: PASS, V1 to V10 exit 0 (V1 full pytest).
- **Part 2:** `bash scripts/verify/scenarios.sh` on `fc18247`: PASS, exit 0; the five replays, logs and evaluations
  equal the committed files by value, every log verifies.
- **Part 3:** `QUICKSTART_PY=<project venv> bash scripts/check_quickstart.sh` on `fc18247`: QUICKSTART PASS, exit 0;
  pytest `757 passed, 9 skipped, 2 xfailed` in the clone (no reference-machine flag), check_numbers, demo, console
  HTTP 200.
- **Merge:** waits for the team lead (made after the feature freeze; the submission tag is unchanged).

## 11 Dec 2026 01:45, UIPOLISH merged into phase2 (after the freeze, with the team lead's OK)

- **Merge:** `git merge --no-ff p2/UIPOLISH` into `phase2` as `3da51d3`, after the team lead chose to merge locally
  (11 Dec). Rollback tag `known-good-1796952159` on `7697bd7`. The merged tree equals the branch tip `4d4b4e7`,
  whose code is `fc18247`, where the full Verify gate passed (entries above).
- **Spot-check on phase2:** `check_numbers` exit 0 (LEVELs 1-3 unmatched 0); `tests/test_ui_panels.py` and
  `tests/test_hygiene.py` `28 passed`.
- **Unchanged:** the submission tag `submission-2026-12-10b` (`6925e4a`) and the uploaded report, deck and video.
  The console on `phase2` now looks different from the video and from `docs/figures/console_situation.png`;
  its behaviour, data and texts are the same.
- **Not pushed** (I8): `phase2` is now two commits ahead of `origin/phase2` (`7697bd7`, `3da51d3` and its branch).
- **Correction** (same entry): `phase2` is `7` commits ahead of `origin/phase2` (`5057e41`), not two: the
  records commit `7697bd7`, the four UIPOLISH branch commits, the merge `3da51d3` and its records commit.

## 11 Dec 2026 10:30, UINEON: neon-dark skin of the console (branch `p2/UINEON`, after the freeze)

- **Change:** the team lead's neon-dark brief (11 Dec), styling, layout and chart configuration only. `ui/theme.py`
  rewritten (tokens with WCAG AA contrast on every surface, the background with a slight gradient, translucent
  cards, glass only on the top bar, sidebar, pop-overs and tooltips, state glows, the chart frame `chart_base`,
  the one ring `ring`); `.streamlit/config.toml` theme tokens; in the panels container keys (`view_<view>`,
  `card_queues`, `card_node_<node>`, `eval_kpis`) and chart configuration (gradient areas, a glow copy of the
  transformer line and the hypothesis, rounded gradient bars). Verdict hues in the console: outage rose, uncertain
  amber, communication failure cyan (decision W11). Nothing scrolls sideways: the queue tabs wrap (the strip
  scrolled sideways at every width), and under a laptop width the two-column views and the top bar stack.
  `ui/README.md` Design section rewritten (how the skin and ISA-101 are reconciled).
- **Unchanged:** every number, threshold, verdict, route and text; the `fmt_*` formatters; the operator path never
  opens `*_eval.json`, `/labels/` or `/truth/`; the SIMULATED banner and the LINK chip (amber, the chip breathing).
- **Checks on the worktree:** `tests/test_ui_panels.py` `25 passed` before (`phase2` at `8426118`) and after;
  with `tests/test_ui_scenarios.py`, `tests/test_hygiene.py` and `video/test_console_walk.py` `99 passed`;
  `check_numbers --doc ui/README.md` unmatched 0. In a browser: all seven views at the brief's screenshot size with
  no exception, and no sideways overflow of the page at seven window widths from a wide desktop down to a small
  laptop (the queue table keeps its own inner scroll).
- **Not changed:** the submitted video, deck, report and `docs/figures/console_situation.png` keep the old look.

## 11 Dec 2026 12:00, UINEON Verify gate (branch `p2/UINEON`)

- **Manifest:** `scripts/verify/tasks/UINEON.yaml` (console tests, no `<style` outside `ui/theme.py`, the font
  line, the reduced-motion rule, `check_numbers` on `ui/README.md`, nothing outside the console and its records
  changed).
- **Part 1:** `bash scripts/verify/run_all.sh UINEON` on `ad2eaea`: V1 to V6 and V8 to V10 exit 0 (V1 full pytest
  `761 passed, 5 skipped, 2 xfailed`); V7 FAIL on six window widths written as bare numbers in the UINEON entry
  above. One fix round: the line names them in words (`e296d75`, PROGRESS.md only, no code). The documents-only
  checks on `e296d75`: V2, V3, V7, V9 and V10 exit 0.
- **Part 2:** `bash scripts/verify/scenarios.sh` on `e296d75`: PASS, exit 0; the five replays, logs and evaluations
  equal the committed files by value, every log verifies.
- **Part 3:** `QUICKSTART_PY=<project venv> bash scripts/check_quickstart.sh` on `e296d75`: QUICKSTART PASS, exit 0;
  pytest `757 passed, 9 skipped, 2 xfailed` in the clone, check_numbers, demo, console HTTP 200.
- **Merge:** the team lead asked to merge (11 Dec); made after the feature freeze, the submission tag unchanged.

## 11 Dec 2026 12:15, UINEON merged into phase2 (after the freeze, at the team lead's request)

- **Merge:** `git merge --no-ff p2/UINEON` into `phase2` as `8157830`, after the team lead asked to merge (11 Dec).
  Rollback tag `known-good-1796955866` on `8426118`. The merged tree equals the branch tip `cabd79c`, whose code is
  `e296d75`, where the full Verify gate passed (entries above).
- **Spot-check on phase2:** `check_numbers` exit 0 (LEVELs 1-3 unmatched 0); `tests/test_ui_panels.py` and
  `tests/test_hygiene.py` `28 passed`.
- **Unchanged:** the submission tags `submission-2026-12-10` and `submission-2026-12-10b`, and the uploaded report,
  deck and video. The console on `phase2` now looks different from the video and from
  `docs/figures/console_situation.png` (verdict hues included, decision W11); its behaviour, data and texts are the same.
- **Not pushed** (I8): `phase2` is `15` commits ahead of `origin/phase2` (`5057e41`) with this records commit.

## 11 Dec 2026, after the freeze, STAGE3D (branch `p2/STAGE3D`, not merged)

- **Asked by:** the user, a 3D presentation view for the live pitch. Made after the feature freeze, in worktree
  `shahid-wt-STAGE3D` from `2c58a43`; rollback tag `known-good-1796986571`. Nothing uploaded changes.
- **Change:** new `stage/` (three.js scene, esbuild build into one offline HTML file): `stage/export.py` exports the
  committed replays through `ui/state.py` (the console's display logic), so the stage shows the console's class,
  evidence and route at each replay time and nothing earlier; explanations are the console's templates unchanged
  (I6); the injected events are not exported (I3). New `tests/test_stage_export.py` checks both. `stage/README.md`,
  a link in `ui/README.md`; `.gitignore` leaves out `stage/node_modules/`, `stage/dist/`, `stage/data/`.
  No product code, config or result changed.
- **Checks:** `pytest tests/test_stage_export.py tests/test_hygiene.py`: 4 passed. `check_numbers --doc` on the two
  READMEs: exit 0. Built and driven headless in Edge (showcase at several replay times, present mode, intro): no page
  error. No local path in the built file.
- **Not run:** the full Verify gate (no merge proposed). The npm registry was unreachable from this machine; three.js
  (the version pinned in `stage/package.json`) and esbuild came from local copies, as `stage/README.md` describes.
- **Merge:** waits for the team lead.

## 11 Dec 2026, after the freeze, STAGE3D round 2 (branch `p2/STAGE3D`, not merged)
- **Correction to the entry above:** "the injected events are not exported (I3)" was wrong. The replay's event
  configuration (`stamp`) is not exported, but the day's description and `shows` text from `configs/demo_scenarios.yaml`
  are, as in the console, and they name the planted events. `stage/README.md`, the exporter docstring and the test
  docstring now say so, and the README says to present in Present mode (P), which hides that panel.
- **Fixes:** the "meters reporting" tile counted the meters drawn as reporting, not the console's figure
  (`state.kpis`); on showcase at 00:00 it read 104 where the console reads 101. The four tiles now come from
  `state.kpis` and `state.tally`. Every figure a person reads in the case card (R, M, spreads, evidence strength) is
  now the console's own text (`ui/theme.py` `fmt_kwh`, `fmt_num`, `fmt_p`), so the ends read '>0.999' and '<0.001'
  as in the console. Before, the page rounded numbers that had already been rounded to 3 decimals. Rewind or a jump no
  longer silences captions and the follow camera on the next play. `ui/panels` goes last on `sys.path`, so
  `ui/panels/trace.py` no longer shadows the standard library in pytest. The export test skips when `stage/` is absent
  (judge export).
- **New browser check:** `stage/expect.py` (oracle from `ui/state.py`, `ui/panels/network.py`, `ui/theme.py`, without
  the exporter) and `stage/check_ui.py` (Playwright, Edge). They compare every day at every replay time (clock, tiles,
  house colours, labels, every visible group's case card), then play each day twice with captions and walk Next
  event. Result: PASS, 9 days, 873 replay times, 0 differences, 0 page or console errors. Three planted bugs were each
  caught: a verdict in a label while forming, a route and explanation while forming, and the old tile formula.
- **Checks:** `pytest tests/test_stage_export.py tests/test_hygiene.py` 4 passed; `check_numbers --doc
  stage/README.md` unmatched 0. Not run: `run_all.sh`, `scenarios.sh`, the quickstart check. The merge waits for the
  team lead.
- **Restyle (same day, team member's request, with a reference image for the look):** deep indigo sky and
  electric-blue cables, a large glowing ring (shader) that hangs over the network in the opening and lies down round
  it on Enter, a light beam and a small ring over the transformer, rising dust, shock waves when a meter falls silent
  or its group is decided, slow camera drift while playing, pill-shaped glass controls, an opening with wide-spaced
  letters, a flash on the tile that changes, and screen-space stacking of group labels that would overlap. Class
  colours are unchanged (`ui/theme.py`). Reporting meters move from light grey to periwinkle (they were
  indistinguishable from a withheld verdict), and the energy flow moves from amber to white-violet (it looked like an
  uncertain group). `?lite` turns off bloom, shadows and blur. A withheld group still forming now reads as in the
  console (`ui/panels/detail.py`): no figure of the evidence. The browser check also asserts one colour per class and
  a flow colour of its own.
- **Checks after the restyle:** `stage/expect.py` regenerated; `check_ui.py` PASS, 9 days, 873 replay times, 0
  differences, 0 page or console errors. Screenshots in headless Edge (software rendering): opening, Enter transition,
  showcase 10:15, calm 15:00, all_paths 21:00 with a withheld group, feeder_outage in lite and present mode.
- **Navy (same day, team member's request: "the blue is too light"):** sky, fog, ground, cables, houses, ring glow,
  glass panels and shadows moved from electric blue and violet to navy; bloom and exposure lowered for softer
  light. Class colours unchanged. The R value in the gauge is now drawn bright, as intended (the stylesheet had
  greyed it). `check_ui.py` PASS, 9 days, 873 replay times, 0 differences, 0 errors.
- **Opening film (same day, team member's request, with a reference video for the style):** `stage/src/film.js`, a
  skippable film of a few seconds before the landing page, drawn live in the same page (one WebGL context, pixel
  ratio 1 while it plays; no video file). It shows a procedural navy city in clay style with tilt-shift. Streets
  light up from the substation, every roof pings, one street's pings stop (the buildings are unchanged, and a dashed
  amber outline marks it as silent with evidence forming), and its transformer meter lights up and sends measuring
  rings. Then come the title "SHAHID, the witness" (`docs/phase2/04_PRODUCT_VISION.md`) and a dissolve into the
  landing page. It is tagged "illustration, SIMULATED" and uses no replay data. Skip: button, Esc, Enter, Space or S;
  keys are captured while it plays. Bypassed by `?t`, `?auto`, `?lite`, `?nofilm` and reduced motion; `?film=<s>`
  freezes it. Checks: frozen frames at five times, a full play-through to the landing page, and a mid-film skip,
  all with no page errors; `check_ui.py` PASS, 9 days, 873 replay times, 0 differences, 0 errors.
- **Longer opening film with panels (11 Dec, team member's request: "a bit longer, 3 to 5 more seconds, more visuals
  and plots through a structured script, cinematic", with a second reference video):** the film grows from about
  nine to about fourteen seconds in four acts (city, silence, witness, title) with six captions; the two new ones
  are "Each cause leaves its own trace at the transformer." and "SHAHID weighs the evidence. It never sends a crew."
  (I5). Added: letterbox bars, vignette and grain; three holographic panels in DOM and SVG, built in
  `stage/src/film.js` and drawn as a function of film time only. Panel A plots the showcase day's meters reporting
  (`trace[].n`, equal to the console's tile at every replay time), labelled as a SIMULATED replay, with no cause
  named. Panels B (two causes, two traces) and C (the witness gauge, R between near 0 and near M, never settling)
  are marked "schematic, not data", with the wording of `ui/panels/trace.py` and the stage gauge. Also added: an
  energy arc over the roofs from the substation to the transformer, and a camera shot down the transformer's
  street. The amber outline and the beam soften in close-ups. `main.js` reads `TITLE_AT` from the film (it was
  hard-coded). The probe gains `filmAt(t)`, for a frozen film only. `check_ui.py` now also steps the film through
  every frame panel A is on screen: each count must be the console's tile at the clock shown, the clock must pass
  every replay time in order, and the curve must rank its points as the console's counts. Two planted errors
  were each caught: one count off by one, and one curve point moved where no count is shown. Checks: frozen
  frames at eight film times, a full play-through to the landing page and a mid-film skip, all with no page
  errors; `check_ui.py` PASS, 9 days, 873 replay times, 0 differences, 0 errors, film panel 181 frames,
  45 replay times.
- **Film fixes after review (11 Dec, same task):** the light at the transformer jumped to a random brightness every
  1/24 s, in the centre of the frame (a possible flash under WCAG 2.3.1); it now swells in and breathes under one
  cycle a second, the arcs no longer flicker in opacity, and the panels blink once instead of flickering. Measured
  through `filmAt` at 1/60 s over the whole film (mean luminance of the centre third): at most 0.5 flash a second
  at the WCAG threshold of 0.1, 2.5 at a stricter 10 % of the local level; the limit is 3. The previous build
  measured under the limit too (2 in its witness act), so this removes a risk, not a measured failure. Frame
  times on this laptop's GPU (headless Edge, Iris Xe, Direct3D 11): the first film frames stalled for about a
  second (shader compilation), and the clock, started at that frame's timestamp, skipped the first second, so the
  film was on screen for 12.33 s of its 13.6. The film now compiles both scenes and draws one frame of each before
  the clock starts, and the clock starts from the current time: 13.63 s on screen, median 16.7 ms a frame, p95
  17.0 ms, worst 33.6 ms; the dissolve's worst frame is 34 ms (it had a 466 ms stall). The axis tick at the last
  point of panel A reads 23:45 (it read 24:00).
- **Console link to the stage (11 Dec, same task; team member's request "then we'll focus on linking to the
  existing streamlit gui"):** `ui/app.py` shows "Open in the 3D stage" in the sidebar under the replay controls, a
  link button to `app/static/shahid-stage.html?s=<day>&t=<cursor>`, only when `ui/static/shahid-stage.html` exists and
  the day is not a live injection. `.streamlit/config.toml` enables static serving (the console still binds
  localhost). `stage/build.mjs` writes the copy; it is ignored by git, so a fresh clone has no button and nothing
  else changes. Facts read in the installed Streamlit: `ui/static/` is served at `app/static/`, typed by file name
  (text/html), up to 200 MB. New `tests/test_ui_stage_link.py`: 3 passed, 1 skipped (no live day on disk). The
  console's cursor in its URL is the clock (`cursor=10:15`), and the link carries the interval (`t=41`). End to end,
  with the console served from the worktree and the button clicked in Edge: the stage opens in a new tab on the
  same day and clock (feeder_outage 10:15, showcase 06:30), paused, without the film, with no page errors.
- **Stage: one-frame black flash during playback (11 Dec, team member's report with a screen recording):** in the
  recording the whole 3D picture went dark for one frame about ten times in 26 s, the panels unchanged. Cause:
  `stage/src/scene.js` ran each house's shock wave with `k = waveT / 1.6` after adding the frame's time, so in its
  last frame k passed 1 and the opacity `0.9 * (1 - k) ** 1.5` was NaN (a negative number to the power 1.5); one NaN
  pixel through the bloom blanks the whole picture. Found by counting black frames on the GPU while the showcase
  day played (49), then hiding parts: with bloom off 0, with the shock waves hidden 0, other parts no change. Fix: k
  clamped to [0, 1] for the shock wave and the ping (whose opacity went slightly negative); in the shaders, squares
  written as products, since `pow(x, 2.0)` is undefined for x < 0 and could fail on another GPU. After: 0 black
  frames on showcase and feeder_outage. Also from the recording: labels showed cut off under the side panels and the
  caption; a label that would show under a panel or the caption now fades out and returns once clear (it never
  leaves its group). `check_ui.py` gains picture checks: finite animated values at the end of every shock wave and
  ping, no black frame while showcase plays, no label shown under a panel (with the case card moved over a label to
  prove it), no label faded with no panel over it. Planted errors caught: the unclamped wave (NaN in four
  timings, 15 black frames) and the fade turned off (two labels shown under the card).

### 2026-12-11 · STAGE3D · the console's views in the stage (after the feature freeze, at the user's request)
- Request: the stage looked polished but showed far less than the console in the demo video; make the site show the
  whole project, with the console's icon rail opening the equivalent pages, content first.
- `stage/COMPARISON.md`: feature by feature, the console (as in the 3-minute demo video, `p2/DEMO3` `71cf782`) against
  the stage before and after. The console itself lost nothing since the video (UIPOLISH and UINEON were styling only).
- New: the icon rail (the console's Material Symbols, drawn as paths by `stage/icons.py`), pages Situation, Queues,
  Trace, Audit, Trust, Collective, Evaluation, plus How it works (two answers, trust-layer diagram, what SHAHID never
  does, a guided tour of the video's steps) and Results (naive rule against SHAHID from
  `results/studies/classifier_comparison/summary.json`, ledger CLF-03 and CLF-07; the documented failures). Jump box.
  Data from `stage/pages_export.py` through the console's panels; actions that write the operator log link to the
  console (`?scenario=&cursor=&view=`).
- Checks: `expect.py` gains a page oracle (console panels, results file, `shahid.collective` run again,
  `state.jump`); `check_ui.py` compares the pages. Full run: PASS, 9 days, 873 replay times, 346 of them on the
  pages, 0 differences, 0 page or console errors. Planted errors caught: queue waiting time, detail meta strip,
  hypothesis line one point short, feed order, jump cursor. Stage-to-console link, end to end on a running console:
  3 of 3 open the same day, time and view. pytest stage_export + hygiene + stage_link: 7 passed, 1 skipped.
  check_numbers on stage/README, ui/README, stage/COMPARISON: 0 unmatched. Not run: run_all.sh, scenarios.sh,
  quickstart check, full pytest (needed before any merge). Not merged, not pushed.
- Follow-up, same day: tour step 5 opened the 09:30 group instead of the midday one (12:30); fixed, all nine steps
  walked. The Results counter said "decided without a person"; an outage verdict waits for a person, so it now says
  "of events given a cause (the rest abstain)". Correction to the entry above: the planted jump-search error had not
  been seen in the output when that entry was written; it was rerun alone and is caught (2 differences). Full
  `check_ui.py` again on the final build: PASS, 9 days, 873 replay times, 0 differences, 0 errors.

## 11 Dec 2026 13:45, ACTIONLINE: the action line on the item card (branch `p2/ACTIONLINE`, after the freeze)

- **Why:** the team lead asked to check more boxes of the brief (11 Dec). Goal 3 asks for "thresholds for automatic
  corrective actions"; the rule's action text was only a hover title on the rule code, and the console named no
  ticket (decision W12). Rollback tag `known-good-1796992499` on `2c58a43`.
- **Change:** `ui/state.py` `action_line` (who acts, the rule code, the route's action text verbatim, the ticket kind
  for a route handled automatically, closed or handed to a person after the re-check); `ui/panels/detail.py` shows
  it on the card of every decided item. `tests/test_ui_action_line.py`: every decided item of `all_paths` names its
  rule and carries its route text; the provisional comms route (R3) names `concentrator_ticket` and says the replay
  sends it nowhere; person, watch and withheld routes name no ticket; an escalated re-check and a closed one say
  so; no automatic action of any stored day names a dispatch or a disconnection (I5); a headless render of the
  demo's tab 2 shows the line once. Documents: `ui/README.md` (evidence card), `READ_ME_FIRST.md`,
  `docs/BRIEF_COVERAGE.md` (thresholds for automatic action), `docs/LIMITATIONS.md` item 16,
  `docs/ACTION_CATALOGUE.md` (H3), `pitch/qa.md` (Q31, SHAP or LIME), `pitch/demo_script.md` (the 1:00 row points
  at the line).
- **Unchanged:** every route, record, replay, log, number and threshold; the speaker script, deck, report and
  submitted video.
- **Checks on the worktree:** `tests/test_ui_action_line.py` `15 passed`; with the console, hygiene, export and
  video tests `143 passed`; `check_numbers --doc` unmatched `0` on each changed document.

## 11 Dec 2026 19:00, ACTIONLINE Verify gate (branch `p2/ACTIONLINE`)

- **Manifest:** `scripts/verify/tasks/ACTIONLINE.yaml` (the action-line and console tests, `check_numbers` on the
  changed documents, nothing outside the console, its documents and its records changed).
- **Part 1:** `bash scripts/verify/run_all.sh ACTIONLINE` on `349cc4a`: PASS, V1 to V10 exit 0 (V1 full pytest
  `772 passed, 9 skipped, 2 xfailed`; V3 `13` changed files, all in `allowed_paths`; V7 the changed documents all
  matched).
- **Part 2:** `bash scripts/verify/scenarios.sh` on `349cc4a`: PASS, exit 0; the five replays, logs and evaluations
  equal the committed files by value, every log verifies.
- **Part 3:** `QUICKSTART_PY=<project venv> bash scripts/check_quickstart.sh` on `349cc4a`: QUICKSTART PASS, exit 0;
  pytest `772 passed, 9 skipped, 2 xfailed` in the clone, check_numbers, demo, console HTTP 200.
- **Merge:** waits for the team lead (made after the feature freeze; the submission tags unchanged).

## 11 Dec 2026 19:15, ACTIONLINE merged into phase2 (after the freeze, at the team lead's request)

- **Merge:** `git merge --no-ff p2/ACTIONLINE` into `phase2` as `a988e7a`, after the team lead said to continue to
  the merge (11 Dec). Rollback tag `known-good-1797018063` on `2c58a43`. The merged tree equals the branch tip
  `9c00434`, whose code is `349cc4a`, where the full Verify gate passed (entries above).
- **Spot-check on phase2:** `check_numbers` exit 0 (LEVELs 1-3 unmatched 0); `tests/test_ui_action_line.py` and
  `tests/test_hygiene.py` `18 passed`.
- **Unchanged:** every route, record, replay, log and number; the submission tags `submission-2026-12-10` and
  `submission-2026-12-10b`; the uploaded report, deck and video.
- **Not pushed** (I8): `phase2` is `20` commits ahead of `origin/phase2` (`5057e41`) with this records commit.

## 11 Dec 2026 20:00, SURGEDAY: the constructed day `surge_or_bad_reading` and V2 on intervals whose missing meters cannot export (branch `p2/SURGEDAY`, after the freeze)

- **Why:** the team lead asked to check more boxes of the brief (11 Dec); the brief's example of a genuine event
  against a data-quality problem had no day of its own (decision W13). Rollback tags `known-good-1796993435` on
  `2c58a43` (start) and `known-good-1797018141` on `d54fbce` (before the merge of `phase2` with ACTIONLINE).
- **Change:** `shahid/hooks/t43_consistency.py` rule V2 also checks an interval when the transformer reading exists
  and every missing meter has `pv_kw` `0`; `shahid/p15_explain_quality.py` reads the registered population
  (`POPULATION`) instead of every log under `results/demo/`; `tests/test_demo_route.py` skips the runtime entry kinds and reads a flag's `text` in the probability-of-one check;
  `configs/demo_scenarios.yaml` adds `surge_or_bad_reading` (runtime key `consistency`); the replay
  `results/demo/surge_or_bad_reading.json`, its log and anchor, written by `python -m shahid.demo_day
  surge_or_bad_reading` (no evaluation file). Documents: `ui/README.md`, `docs/BRIEF_COVERAGE.md` (A1.9 and the Goal 1
  rows), `docs/LIMITATIONS.md` item 34, `docs/anomaly_generation.md`, `docs/ASSUMPTIONS.md` (A-UI-SURGEDAY),
  `pitch/qa.md` (Q32), `CLAUDE.md` (scenario count).
- **What the day shows:** V2 flags the intervals `57` to `59` (14:15 to 14:45) and nothing in the surge hour; the
  `14` silent groups equal the calm day's by onset and meters. A negative result, kept: the group at 14:45 (meter
  `m006`, a communication failure, called so on the calm day) becomes a confident wrong outage verdict (route
  W-outage-watch) because the bad reading falls in its hour; the watch hands it to a person at 16:15 on both days.
  Three other groups change their score but not their cause, route or outcome. Seen after the day was first
  written; the config was not changed to avoid it (W13); only its `shows` text now says so, and the day was
  written again from it.
- **Unchanged:** every other committed replay, log and evaluation; every number in the ledger;
  `results/p15/explain_quality.json`; the detector, policy and routes; the speaker script, deck, report and video.

## 11 Dec 2026 23:10, SURGEDAY Verify gate (branch `p2/SURGEDAY`)

- **Reproduce check** (the protocol 15 producer changed): `python -m shahid.verify_repro` exit 0, all identical. It
  left `results/decision_log_demo.jsonl.anchor` modified (a known defect of the check); the file was restored from git.
- **Part 1:** `bash scripts/verify/run_all.sh SURGEDAY` on `a8d0b63`: FAIL on V3 only (V1 full pytest
  `781 passed, 9 skipped, 2 xfailed`; every other check exit 0): the new replay was stamped `3e234b4-dirty`, written
  before its config was committed. One fix round (`9da8f7d`): the day written again from the committed tree, equal by
  value (`restamp.same`, `detector_version` stripped), stamp `a8d0b63`. V3 and V10 exit 0 on `9da8f7d`; the
  full contract was not run a second time.
- **Part 2:** `bash scripts/verify/scenarios.sh` on `9da8f7d`: PASS, exit 0; the five replays, logs and evaluations
  equal the committed files by value, every log verifies.
- **Part 3:** `QUICKSTART_PY=<project venv> bash scripts/check_quickstart.sh` on `9da8f7d`: QUICKSTART PASS, exit 0;
  pytest `781 passed, 9 skipped, 2 xfailed` in the clone, check_numbers, demo, console HTTP 200.

## 11 Dec 2026 23:15, SURGEDAY merged into phase2 (after the freeze, at the team lead's request)

- **Merge:** `git merge --no-ff p2/SURGEDAY` into `phase2` as `a3d5fa3`, after the team lead asked to complete the
  task (11 Dec). Rollback tag `known-good-1797027023` on `a27e804`. `phase2` had moved to `a27e804`, the team lead's
  own commit, already on `origin` with CI green: browser screenshots and page snapshots under `.playwright-mcp/`
  and two relative links to the Streamlit skill; no code, result or document. The merged tree is the branch tip
  `c5f9d8c` (code `9da8f7d`, gate above) plus those files.
- **Spot-check on phase2:** `check_numbers` LEVELs 1-3 unmatched 0; the V2, protocol 15, hygiene and console scenario
  tests `132 passed`.
- **Unchanged:** the five gate replays, the ledger's numbers, the submission tags and the uploaded report, deck and video.
- **Not pushed** (I8): `phase2` is `9` commits ahead of `origin/phase2` (`a27e804`) with this records commit.

## 12 Dec 2026, task QADRILL: a defence drill for the pitchers (branch `p2/QADRILL`, not merged)

- **Asked:** a detailed Q&A on the whole project for the pitchers to practise questions that need a defence.
- **Added:** `docs/process/onboarding/SHAHID_Defence_QA.md` and its PDF (internal, not in the judge export), a section
  in `docs/process/onboarding/README.md`, the task contract. No code, config, result, report or pitch file changed.
- **Written for both final packages**, which differ: `origin/final-submission` (`a33f132`: newer report, new demo
  order) and the judge export from `origin/zeineb` (`ae3bfb9`: web demo, runner, report and demo order as of `b9ed50b`).
  Both hold the research paper (robust balance, ledger PAPER rows). Which one the judges hold is the team lead's to confirm.
- **For the team lead:** part 6 of the drill lists statements in that package that do not hold as written (calibrated
  value in the console, one-command reproduction, protocol order for protocol 17, "no false outages" in the video,
  "no earlier work had used"). Nothing was corrected there.
- **Checks (documents-only gate, on `e777978`):** V2, V3, V7, V9, V10 exit 0; `pytest tests/test_hygiene.py
  tests/test_export.py` `5 passed`; `check_numbers --doc` with the final package's ledger leaves four numbers, explained
  in the onboarding README. The same five checks exit 0 again on `faa536b`, after the drill was changed to cover both packages. Not merged, not pushed.

## 12 Dec 2026 11:39, QADRILL merged into phase2 (after the freeze, at the user's request)

- **Merge:** `git merge --no-ff p2/QADRILL` into `phase2` as `ebd1b4f`; rollback tag `known-good-1797071903` on `e4c1209`. Documents only.
- **Checks:** V2, V3, V7, V9, V10 exit 0 on `19d66db` (the merged tree equals it); after the merge `check_numbers` and
  `pytest tests/test_hygiene.py tests/test_export.py` on `phase2`.
- **Not pushed** (I8).

## 12 Dec 2026, STAGE3D: brought up to phase2 before its Verify gate (branch `p2/STAGE3D`, not merged)

- **Why:** the branch started at `2c58a43`; phase2 (`e4c1209`) has the action line (ACTIONLINE) and a tenth day
  (SURGEDAY). phase2 merged into the branch; the only conflict was this file (both sides kept).
- **Change:** the stage shows the tenth day with its Runtime flags lane, and the console's action line on every decided
  item. Fixed, found on the way: the Audit page called meter-health entries (all_paths) and runtime flags "verdict";
  the queue tables' rows did not sit under their headers (a style name shared with the scenario picker; the earlier
  check compared text only); a link or reload at a page (`#queues`) played the film over it; two chart labels overlapped
  or were cut. `stage/check_ui.py` now also compares the action line, the kinds of the log entries, the text of the
  flag and meter-health rows, and the position of each column. Planted errors seen caught: action line, entry kind,
  column position.
- **Check:** `stage/check_ui.py` PASS: 10 days, 970 replay times, 0 differences, 0 page or console errors; 382 replay
  times on the pages. Manifest `scripts/verify/tasks/STAGE3D.yaml` added; `stage/` added to CLAUDE.md's map.

## 12 Dec 2026 01:35, STAGE3D: Verify gate (branch `p2/STAGE3D`, not merged)

- **`run_all.sh STAGE3D` on `2727f33`: exit 1.** V1-V8 and V10 exit 0 (full pytest `789 passed, 6 skipped, 2 xfailed`);
  V9 FAIL: `stage/COMPARISON.md` had a table and never said SIMULATED. One fix round: `941f736`, that file only; then
  V2, V3, V7, V9, V10 exit 0 on `941f736`.
- **`scenarios.sh` on `2727f33`: exit 0**, five replays, logs and evaluations value-identical, every log verifies.
- **`check_quickstart.sh` on `2727f33`: exit 0**, QUICKSTART PASS (`785 passed, 10 skipped, 2 xfailed` in the clone; check_numbers,
  demo, console HTTP 200). Parts 2 and 3 were not repeated on `941f736`: two lines of one document changed.
- Not merged, not pushed: both are the team lead's. `docs/process/verification_log.jsonl` gets its line with the merge.

## 12 Dec 2026, STAGE3D: the whole screen fits the window; voice-over prepared (branch `p2/STAGE3D`, not merged)

- **Why (user, with a screenshot):** the page looked cropped and needed scrolling both ways. Cause: the panels were sized
  for a `1600 x 900` window, the only one checked; a `1920 x 1080` laptop at 125 % leaves about `1536 x 730`, where nearly
  every page overflowed. A trackpad pinch zoom added the sideways scrolling (inferred from the screenshot's scale).
- **Change:** `stage/src/fit.js`: one scale fitted to the window, fixed places, tabs, and pages (‹ 1 / 3 ›) in place of
  scrolling lists, every row kept; pinch zoom ignored; one scrolling column on phones; page title, description, one `h1`.
  The event feed now lists every item (the console: the newest twelve), compared in full.
- **Check:** `stage/check_ui.py` now measures the fit. PASS: 10 days, `970` replay times, `28244` fit views at eight window
  sizes, 0 differences, 0 page or console errors. Planted overflow and a hidden row: caught.
- **Voice-over for the opening film (user request):** generator `stage/voice.py` (ElevenLabs, the name in phonemes, "witness"),
  playback `stage/src/voice.js`, tests `tests/test_stage_voice.py`. Tested with a placeholder tone only, since removed: **no
  recording exists yet** (no API key on this side), so the film still plays silent.
- **Found:** `video/tts.py` gives the name the stress of the other Arabic word (martyr) in the submitted videos. Not changed.
- The Verify gate has not been run on this commit.

## 12 Dec 2026, STAGE3D: voice-over recorded (branch `p2/STAGE3D`, not merged)

- **Change:** the opening film speaks. Four takes made with ElevenLabs (`eleven_v4`, the user's key, read from their own file,
  never stored in the repository); Sarah's is in the film (`stage/media/intro_voice.mp3`, `.json`) until the user chooses.
  Credit "voice: elevenlabs.io" on the start screen and in the film: the free plan requires it and allows non-commercial use only.
- **Check:** name measured in all eight utterances: first vowel the loudest, then the h, then a weaker vowel (the "witness" word);
  nobody has judged it by ear yet. Film played with and without autoplay permission: captions follow the lines, sound
  button, skip. `tests/test_stage_voice.py` passed. `stage/check_ui.py` on two days: PASS, 0 differences.
- The Verify gate has not been run on this commit.

## 12 Dec 2026, STAGE3D: Jessica's voice, the name pronounced correctly (branch `p2/STAGE3D`, not merged)

- **Why (user):** Jessica is the chosen voice; the name was wrong. The entry above judged it by loudness; what separates the two
  Arabic words is vowel length, and the phonemes came out as either word, take by take.
- **Change:** `stage/voice.py` sends the name in Arabic script with its vowel marks; three new takes by Jessica, the first in the film.
- **Check:** each name cut out and given to a local speech recogniser (Whisper small, Arabic): old takes' spelling mostly
  "martyr", new takes "witness" in all six utterances; vowel lengths match the same voice speaking Arabic. The user's ear decides.
  `tests/test_stage_voice.py` passed; `stage/check_ui.py` on the showcase day: PASS, 0 differences.
- The Verify gate has not been run on this commit.

## 12 Dec 2026, STAGE3D: the name smoother and fully Arabic in the voice-over (branch `p2/STAGE3D`, not merged)

- **Why (user):** better, but to be smoother and said as in Arabic. Inside "SHAHID weighs" the name was rushed into the next word.
- **Change:** name closed on the d (sukun) with a short breath after it inside the sentence; smoother delivery; new take by
  Jessica in the film. Chosen from six full takes by its distance to the same voice speaking Arabic sentences and by its pauses.
- **Check:** Whisper (Arabic) reads "witness" for both names; `tests/test_stage_voice.py` passed; `stage/check_ui.py` on the
  showcase day: PASS, 0 differences. The user's ear decides. The Verify gate has not been run on this commit.

## 12 Dec 2026, STAGE3D: correction to the entry above, and the check fixed (branch `p2/STAGE3D`, not merged)

- **Correction:** the entry above says `stage/check_ui.py` passed on the showcase day. It was written before the run ended; that
  run on `3e5b89c` FAILED with `12` differences.
- **Cause:** the check, not the page: after a resize it waited a fixed `300` ms and could measure before the page had refitted.
  Reproduced twice with the wait removed. It now waits until the page's scale matches the new window.
- **Check:** all ten days with the new wait: PASS, `970` replay times, 0 differences, 0 page or console errors.

## 12 Dec 2026, STAGE3D: the voice-over louder, clearer and higher (branch `p2/STAGE3D`, not merged)

- **Why (user):** the name is right and stays; the voice was soft and quiet, and should be higher, motivational and professional.
- **Change:** `stage/voice.py master` (ffmpeg): pitch up `1.5` semitones with the voice's colour kept, level evened out, speech
  range lifted, loudness raised. In the film: Jessica's take F (the one the user was listening to) after this step. The script
  now sends the comma after the name that take F was made with.
- **Measured:** loudness `-24.9` to `-16.5` LUFS; median pitch `182` to `203` Hz; line timing unchanged; the name as close to the
  same voice's Arabic as before (both processed alike).
- **Limit:** the reading itself is still the soft take's. A new, more motivational reading needs a new recording, and the
  ElevenLabs quota is used up (`152` credits left, one take needs `274`).
- **Check:** `tests/test_stage_voice.py` and hygiene passed; film played with and without autoplay permission; `stage/check_ui.py`
  on the showcase day: PASS, 0 differences. Verify gate not run on this commit.

## 12 Dec 2026, STAGE3D: the voice-over change above reverted (branch `p2/STAGE3D`, not merged)

- **Why (user):** "revert it back to how it was", after listening to the processed versions.
- **Change:** `74f01c6` reverted, this log excepted: the film has Jessica's take D again, as the service returned it, and
  `stage/voice.py` has no `master` step. The fix of the fit check (`dd0a7ff`) stays.
- **Check:** recording, script, test and README identical to `dd0a7ff`; `tests/test_stage_voice.py` and hygiene passed;
  page rebuilt. Verify gate not run on this commit.

## 12 Dec 2026, STAGE3D: the voice-over confident and professional (branch `p2/STAGE3D`, not merged)

- **Why (user):** "make the voice more professional and confident"; the pronunciation of the name stays.
- **Change:** `stage/voice.py` asks for a confident, professional, clear, assured reading (it asked for a soft, unhurried one), with
  stability `0.5` (was `0.7`). Three new takes by Jessica, with a key the user supplied; seed `41` is in the film, unprocessed.
- **Measured:** median pitch `200` Hz (take D: `184`), with a wider range; loudness `-23.8` LUFS (take D: `-25.0`).
- **Check:** Whisper reads "witness" for all six names and every English line as written; the name is nearly as close to the
  same voice's Arabic as take D's. `tests/test_stage_voice.py` and hygiene passed; film played with and without autoplay
  permission; `stage/check_ui.py` on the showcase day: PASS, 0 differences. The user's ear decides. Verify gate not run.

## 12 Dec 2026, STAGE3D: the user chose the second confident take (branch `p2/STAGE3D`, not merged)

- **Change:** `stage/media/intro_voice.mp3` and `.json` are now the take with seed `42`; same voice, direction and settings as `41`.
- **Check:** `tests/test_stage_voice.py` and hygiene passed; film played with and without autoplay permission; `stage/check_ui.py`
  on the showcase day: PASS, 0 differences. Verify gate not run on this commit.

## 12 Dec 2026, STAGE3D: music and sound effects for the opening film (branch `p2/STAGE3D`, not merged)

- **Why (user):** sound effects and subtle music with the voice: motivational, professional, firm, "like an action movie intro
  but softer".
- **Change:** `stage/sound.py` composes both in code (no recordings, samples or service; no licence to clear), timed to the
  film through the voice's line times. A second track in the page, not mixed into the voice. The voice file is unchanged;
  the page plays it at gain `1.35`. The page grows from `3.8` to `4.5` MB.
- **Measured:** clock equal to the page's `pacing()`; music about `5` to `10` dB under the voice while it speaks, and a little
  above it at the end; peak of the mix `-1.8` dBFS; two runs give the same file. Whisper, on the mix: both names "witness", every
  line as written.
- **Check:** in the browser both tracks start together; mute silences both; skip fades; the end rings out. New test: the music
  belongs to this recording. `tests/test_stage_voice.py` and hygiene passed. How it sounds is for the user's ear. Verify gate
  not run on this commit.

## 10 Dec 2026 05:24, task DEMO3 (not in PLAN.md; asked by the user): 3-minute demo video, pass 1 of 5

- **Where:** worktree `../shahid-wt-DEMO3`, branch `p2/DEMO3` from `4554608` (tag `known-good-1796854930`).
- **Change:** `video/demo3/SHOTLIST.md`: script and shot list for approval. Nothing captured or rendered. Eight
  shots in 170 s; nine brief items the repository cannot show, each with the real screen proposed instead
  (SHAP, EN/FR/AR, meter trust states and history, grey abstain, the baseline comparison on the replay, a reduction
  rate, `report_numbers.json` headline numbers, "fusion"); five decisions for the user (background images, sound,
  end card identity, D5 go/no-go, the HyperFrames usage note). Checked while writing: the Collective "tampered"
  exchange publishes no median (fewer than `MIN_PEERS` 3 accepted, `shahid/collective.py:37`, `:128-131`).
- **Review fixes (same pass):** the false-outage captions scoped to a rate on held-out events (CLF-03 also counts
  10 fault-free false outages in 91 transformer-days); the meter-health caption says what `ui/README.md:52` says;
  G4 uses the privacy exchange; live injection copies the main checkout's `cache/` (`shahid/world.py:17`); decision
  4 is the timing choice (a reduced cut to a 10:00 go/no-go, or pitch-only after packaging).
- **Commands:** `check_numbers --doc video/demo3/SHOTLIST.md`: checked 116 numbers, unmatched 0, exit 0;
  `pytest -q tests/test_hygiene.py`: 3 passed, exit 0.
- **Timing:** written at 05:24; the feature freeze is 14:00 today. D5 (the short cut) stays the submitted video
  unless the user decides otherwise.

## 10 Dec 2026 12:35, task DEMO3: 3-minute demo video, passes 2 to 5 (capture, cut, sound and captions, export)

- **Where:** worktree `../shahid-wt-DEMO3`, branch `p2/DEMO3`; not merged. After the tag `submission-2026-12-10`,
  commits on `phase2` are records and status lines only, so merging this cut, or replacing D5 with it, is the team
  lead's call.
- **Change:** `video/demo3/capture.py` (the scripted console walk; eleven takes, take 11 used),
  `video/demo3/build_hf.py` (scenes, overlay, captions anchored to the beats that show their claims, beats kept
  off page-load frames), the HyperFrames projects `video/demo3/hf/` and `video/demo3/hf-deck/`,
  `video/demo3/SHOTLIST.md` section 4 (what changed from the plan and why, the caption sheet, the rebuild steps),
  `video/README.md` (the 3-minute cut, not the submitted video). Shot 7a uses the stored `feeder_outage` replay:
  the live injection inside the take recomputed the day but did not open it (not diagnosed).
- **Outputs (not committed, D6):** `video/build/demo3/shahid_demo_3min.mp4`, sha256
  `87a16b9b9e2754a89a03c4c1844037b6f8aaf99d74af6269ea205c761c4d571c`; `shahid_compare_20s_silent.mp4`, sha256
  `0d60651a083e7f2c69416b82fa0383c7488c27368c96f2fba2767031d28a544e`.
- **Checks:** HyperFrames `check --json` ok true (warnings: dense timelines, scene-local media times, camera
  overflow by design); `ffprobe`: `170.000000 s`, 1920x1080, 30/1, h264 + aac 48 kHz stereo; deck clip `20.000000 s`,
  video only; `ebur128` after `loudnorm`: I -16.0 LUFS, true peak -6.6 dBFS; SIMULATED chip present on 170 of 170
  frames at one per second (amber pixels in the chip's corner, minimum `8271`); snapshots read at every caption and
  chip moment; `check_numbers --doc video/demo3/SHOTLIST.md`: checked 159 numbers, unmatched 0;
  `check_numbers --doc video/README.md`: checked 34 numbers, unmatched 0. The capture's own check: the operator log
  has the approval flagged fast and the override.

## 10 Dec 2026 20:10, task DEMO3: click sounds on the press; re-render

- **Change:** `video/demo3/build_hf.py` places each click sound 0.10 s after its mark (`PRESS_LAG`), the delay from a
  click mark to the frame that first shows the press, measured on take 11 (12 clicks; 3 outliers from the glide set
  aside); before, the sound led the press by about 0.07 s. Re-rendered; supersedes the render in the entry above.
- **Output:** `video/build/demo3/shahid_demo_3min.mp4`, sha256
  `74d2b944cf7e12c7adb4e88727d072af3c7e18d48cbc92b65e478f421f1e8bc4` (`video/README.md` updated).
- **Checks:** HyperFrames `check --json` ok true; `ffprobe` `170.000000 s`, 1920x1080, 30/1, h264 + aac 48 kHz stereo;
  `ebur128` I -16.0 LUFS, true peak -6.6 dBFS; SIMULATED chip on 170 of 170 frames at one per second.
- **Finding (not fixed: code after the tag is the team lead's call):** the take-6 live injection failed, not hung.
  `shahid/explain.py:469` (`os.replace` of the log anchor) raised during `demo_day.write_day`, leaving
  `ui/live/live_log.jsonl.anchor.tmp`; the console then shows `LIVE_FAILED` (`ui/app.py:28`, `:148`, `:243`). The
  likely cause, not confirmed (the console's stderr was discarded), is a transient Windows sharing violation on the
  anchor or its temporary file. For the pitch: if "Inject and decide" fails, pressing it again is the expected
  remedy; a retry around that `os.replace` would remove it.

## 10 Dec 2026 22:21, task DEMO3: the voiced 3-minute cut (ElevenLabs)
- **Asked:** a smooth, natural female voice-over in sync with the 3-minute cut, made with ElevenLabs (the user's key,
  given as a file path; read by the script only, never printed or stored).
- **Change:** `video/demo3/narration3.py` (25 lines, each anchored to a beat of the take or a film time; spoken forms
  of the numbers; every line says what the screen shows or a silent-cut caption said); `video/demo3/voiceover.py`
  (one stitched request per line with character timings, cached per line; raw takes in `video/demo3/voice/`, the
  film's takes 6 % faster, pitch kept, in `hf/assets/voice/`); `build_hf.py` places each take so its first word lands
  on its anchor, stops on any line ending less than 0.15 s before the next, times captions on the words, ducks the
  sound effects; `--silent` rebuilds the silent cut byte-identical (checked against `e8627e4`). Voice Lily
  (premade), model `eleven_v4`, chosen from three samples. Six lines were shortened and some anchors moved by
  tenths of a second to fit the voice's pace (about 2.3 words a second). Shot list section 5 (narration sheet with
  sources), video/README, CREDITS (synthetic narrator named; plan terms to check before publishing).
- **Output (not committed, D6):** `video/build/demo3/shahid_demo_3min_vo.mp4`, 170.000 s, 1920x1080, 30 fps, h264 +
  aac 48 kHz, −16.0 LUFS integrated, true peak −1.4 dBFS (loudnorm limits the voice's peaks), the
  SIMULATED chip on 170/170 frames at 1 fps, sha256 `9ddc165ae0d2876ac1724aca1cafa1649f8e157a79ca41ea23c71a1e3bc70109`.
  Rendered twice: the first render was checked by transcription (Parakeet, `hyperframes transcribe`): every line
  present, first words within 0.32 s of their anchors, the words as written except one, "comms" in l14 heard as
  "cons". l14 also read "re-checked 8 h later", which beside the console's "Re-check due at 17:45" points past the
  real re-check (8 h after the silence): it is back to "A communication failure stays provisional: re-checked 8 h
  after the silence.", started 0.8 s earlier, with l15 and l16 moved 0.2 s; only l14 was requested again. The second
  render (above; 4 min 48 s) transcribes with l14 as written. Its raw mix is 2.5 dB louder than the first render's
  (the voice now at unity gain on both channels); both were normalised to −16 LUFS.
- **Checks:** HyperFrames `check` ok; `check_numbers --doc` SHOTLIST.md 226 numbers 0 unmatched, video/README.md 40
  numbers 0 unmatched (CREDITS.md: 1 unmatched, the font version `2.304`, there before this change); `pytest
  tests/test_hygiene.py tests/test_export.py` 5 passed; no local path or key in any changed file. Nobody has listened
  to the cut yet: the voice's quality is for a person to judge.
- **Not done:** no merge, no push; D5 unchanged (the team lead's decision).

## 10 Dec 2026 23:00, task DEMO3: the name said as شاهد in the voiced cut
- **Asked:** the user: pronounce SHAHID as the Arabic شاهد. The takes said "Shaheed" (the respelling copied from the
  Phase 1 video's voice), which reads as shahīd, "martyr", not shāhid, "witness".
- **Change:** four takes of the closing line, the name spelled Shah-hid, Shaahid, شاهد and شَاهِد; the user chose by ear
  the last (Arabic script with its vowel marks). `narration3.py` sends that for SHAHID; l03, l23 and l25 requested
  again (only those). The new takes are a little longer: l01 starts at 1.55 s, l02 at 5.1, l03 at 10.6, l23 at `152.5`,
  l24 at `161.1`, l25 at `165.1`. Shot list section 5 and its narration sheet updated.
- **Output (not committed, D6):** `video/build/demo3/shahid_demo_3min_vo.mp4`, 170.000 s, −16.0 LUFS, true peak
  −1.5 dBFS, the SIMULATED chip on 170/170 frames at 1 fps, sha256 `fba78a1f27a6610df36b10a4ac30afc1edddac548e284ceded9e907942369b6d`.
- **Checks:** HyperFrames `check` ok; transcript of the render: every line present, on its anchor; the name is heard
  by an English model as "Shahid"/"Shahhead", which proves nothing about the Arabic: the user's ear is the check.
- **Found, not changed:** the Kokoro cuts, including the submitted short cut (D5), say the name /ʃəhˈid/
  (`video/tts.py`, `FIX`), the same "martyr" reading. Changing them means re-rendering the submitted video: the team
  lead's call.

## 11 Dec 2026 13:50, after the freeze, task WEBDEMO (team's request): offline web demo and judge README

- **Why:** the team asked on 11 Dec for a stronger, more visible product before the brief's 12 Dec deadline
  (`DECISIONS.md` W10). Rollback tag `known-good-1796991446` on `5057e41`; worktree `shahid-wt-WEBDEMO`, branch
  `p2/WEBDEMO`.
- **Change:** `shahid/web_demo.py` precomputes a library of injected events with `shahid.live.run` (feeder cuts,
  concentrator failures, one-meter data losses at fixed hours; `ui/web/attacks.json`, each validated by
  `shahid.live.validate`) and builds `web/shahid_demo.html` from `ui/web/` and the committed replays and logs. The
  page re-checks the hash chain in JavaScript. `tests/test_web_demo.py`: the page equals a fresh build, its data
  equals the stored files, the library equals `attacks()`, no network access, and (Node) hash, chain verdict,
  meter lags and posteriors equal the Python ones. README rewritten for judges (same results table and numbers);
  `pitch/qa.md` Q31-Q32; READ_ME_FIRST, ui/README, CHANGELOG, FALLBACK_KIT, demo_script, CLAUDE.md follow; the
  export whitelist adds `web/`. No detector, policy, config or stamped result changes.
- **Checks so far:** `tests/test_web_demo.py tests/test_hygiene.py` pass; `check_numbers --doc` 0 unmatched on every
  changed judge document; the export test needs the commit (it lists tracked files). Headless Chrome: no JS error
  on every tab and deep link tried. Full Verify gate next.

## 11 Dec 2026 14:40, task WEBDEMO, round 2: visual layer, code map, stale promises removed

- **Gate on `038d728`:** `run_all.sh WEBDEMO` FAIL on V3 (my edits were uncommitted during the run) and V9
  (`docs/figures/web_demo.png` had no producing script). V1 full suite `766 passed`, the rest ok.
- **Fix (`a9e7a39`):** `python -m shahid.web_demo screenshot` regenerates the README figure (headless Chrome or Edge);
  the page's visual layer (results strip copied from the README table, network animation, reveal banner, reduced
  motion respected); README demo table corrected. `run_all.sh WEBDEMO` on `a9e7a39`: **PASS** (V1 `766 passed`, V1
  to V10 exit 0). `scenarios.sh` on `a9e7a39`: **PASS** (five scenarios, 15 files equal, logs verify, 154 s).
- **This commit:** `shahid/README.md`, a module map from the modules' own docstrings, linked from the README and
  `docs/README.md`; `docs/README.md` lists the web demo. Two stale promises removed from judge documents ("task T04
  will measure it" in README and REPRODUCE, which T04 never did; "the first run at the task head will measure it"
  for the scenario suite). CI portability read statically: no case-mismatched link or path literal in tracked
  files, no Windows-only pin in the lock files. The full gate reruns on this commit.

## 11 Dec 2026 15:50, task WEBDEMO, final checks and judge export (not merged into phase2, by the user's decision)

- **Fresh-clone check** (`check_quickstart.sh`, `QUICKSTART_PY`) on `3eb2548`: QUICKSTART PASS
  (pytest `762 passed, 9 skipped, 2 xfailed`; check_numbers; demo; console HTTP 200).
- **`ca554fa`** (reveal labels follow the route; ui/README wording): `tests/test_web_demo.py` 5 passed; the page and
  `ui/README.md` only, checked by the export run below. README.md untouched after `3eb2548` (a teammate edits it).
- **Judge export** `bash scripts/export_submission.sh --build <dir>` from `ca554fa`: `867 files`, one commit `e097e05`,
  no remote, no internal file. In it, as a judge machine (no reference digests, empty LOCALAPPDATA):
  QUICKSTART PASS (`762 passed`, console HTTP 200). On a clone of it, the CI workflow's remaining steps:
  `check_tables` 0 unmatched, `shahid.demo` exit 0, `run_all.sh baseline` **PASS** (V1 to V10 exit 0).
- **Not done here:** no merge into `phase2` and no push (the user pushes the export to a new repository).

## 11 Dec 2026 16:40, task WEBDEMO, round 3: `python -m shahid.run` (the integration guard as a runner)

- **Why:** the user asked for the project itself to be stronger, not only the demo. `docs/INTEGRATION.md` required
  a guard before `detect.arrays` that was never built (LIMITATIONS item 36, CR-01), so the product could not be run
  safely on a utility's own files. User decision (16:35): keep the new module; change no core code (`DECISIONS.md` W11).
- **Change:** `shahid/run.py` (new; calls `demo_day.replay`, no core file changed: `git diff 5057e41 -- shahid/`
  lists only new files and `shahid/README.md`), `tests/test_run.py` (9 tests: parity with the frozen detector on the
  committed dataset written as CSV, every guard case, contract of the outputs), docs INTEGRATION, LIMITATIONS item
  36, CHANGELOG, `shahid/README.md`, CLAUDE.md map. README.md and READ_ME_FIRST.md untouched (a teammate edits them).
- **Checks so far:** `tests/test_run.py` 9 passed; module-wide tests 38 passed; check_numbers 0 unmatched on the
  changed documents; the documented example decides the 35-meter outage of 2016-01-31 10:15 as an outage, a person
  decides. Full gate next.

## 11 Dec 2026 16:15, task WEBDEMO, round 4: the demo redesign (flat style, city map, plain-language evidence)

- **Why:** the user found the page hard to follow and its look generic; they asked for a realistic, animated city map.
- **Change (page only, `ui/web/`, `web/`, the figure, ui/README, CHANGELOG):** flat control-room style instead of the
  glow look; a three-step how-to strip on each tab; the SVG network replaced by a canvas city map (one street per
  feeder, a house per meter, concentrator masts, the substation's transformer meter, the utility data center). Data
  on the map comes from the stored files (arrivals, groups, verdicts, transformer reading); in Break the grid the
  injected event is drawn too (cut street dark, failed concentrator crossed). Streets, parks, cars, day and night and
  the moving dots are decoration, and ui/README says so. A line under the map narrates the moment and opens the
  evidence; the evidence panel starts with a plain-language sentence, the numbers and the what-if move into a fold.
  No verdict, number or record changed; the reporting count on the map is the replay's `n_reporting`.
- **Checks:** headless Chrome on every day, the attack view (cut and concentrator at 20:00), audit with tampering and
  How it works: no script error. `tests/test_web_demo.py tests/test_hygiene.py tests/test_export.py` 10 passed;
  check_numbers LEVELs 1-3 0 unmatched. `docs/figures/web_demo.png` regenerated by `python -m shahid.web_demo screenshot`.

## 11 Dec 2026 16:30, task WEBDEMO, full gate on `f0d7c46` (round 3, `shahid.run`)

- `bash scripts/verify/run_all.sh WEBDEMO` on a clean clone of `f0d7c46`: V1 `775 passed, 5 skipped, 2 xfailed`
  (full suite), V2, V3, V4, V5, V6, V8, V9, V10 exit 0; **V7 FAIL**, two counts in this file's 15:50 entry written
  outside a code span. Fixed (formatting only, the counts unchanged); `check_numbers --doc PROGRESS.md` now 0.
  The round 4 commit `f7467f2` changes no Python; it is checked by the fast gate below.
- Fast gate `VERIFY_FAST=1 run_all.sh WEBDEMO` on a clean clone of `92fa89d`: **PASS** (V1 to V10 exit 0). Both
  gate reports appended to `docs/process/verification_log.jsonl`.

## 11 Dec 2026 17:00, task WEBDEMO, round 5: the research paper (DECISIONS W12)

- **Found:** the paper the user sent is built from `docs/paper/main.tex` on the team branch `final-submission`, which
  this branch did not have. Copied in unchanged: `docs/paper/`, protocol 17, `results/paper/`, `scripts/paper_*.py`,
  `tests/test_paper_robust.py`, `submission/`, ledger PAPER-01 to 08, the `restamp.py` line, the pptx layout.
- **Checked:** every number of the paper (`check_numbers --doc`, then by hand for the 12 with no row): all match
  their result files. New ledger rows PAPER-09 to 12, allowlist entries for the STEG counts and two rounded costs.
- **Paper source:** synced to the user's PDF (author block, Fig. 6 from `docs/figures/console_queues.png`, Console
  paragraph, one precision sentence; caption "generated explanation" now "template explanation", I6), plus the
  runner and the offline page (no new number). `check_numbers --doc docs/paper/main.tex`: `584 numbers, 0 unmatched`.
- **Also:** export whitelist takes `submission/`; READ_ME_FIRST, docs/README, CHANGELOG link the paper.
- Fast gate `VERIFY_FAST=1 run_all.sh WEBDEMO` on `85acd66`: V1, V2, V4 to V6, V8 to V10 exit 0; V7 FAIL on one count
  in this file (formatting, fixed); **V3 FAIL, kept and explained:** the 15 files of `results/paper/` carry no stamp,
  because the team's `scripts/paper_*.py` write none. They are not stamped by hand (I7). Instead the three pooled files
  the paper cites were regenerated in a scratch clone (`scripts/paper_robust_pool.py`, `paper_interval_pool.py`,
  `paper_extra_numbers.py`): `extra_numbers.json`, `interval_pooled.json`, `robust_pooled.json` identical by value. The
  per-network files (`robust_<network>.json`, hours of simulation each) were not rerun.

## 11 Dec 2026 17:45, task WEBDEMO, final judge export (with the paper)

- `bash scripts/export_submission.sh --build <dir>` from `6645e51`: `901 files`, one commit `6351251`, no remote; it now
  holds `submission/` and `docs/paper/`. As a judge machine (no reference digests, empty LOCALAPPDATA): QUICKSTART PASS
  (pytest `773 passed, 9 skipped, 2 xfailed`; check_numbers; demo; console HTTP 200). On a clone of it, the CI
  workflow's steps: `check_tables` 0 unmatched, `run_all.sh baseline` PASS (V1 fast subset; the full suite ran in the
  quickstart). The folder `shahid-judge-export` next to the repository now holds this export.
- Not done here: no merge into `phase2`, no push (the user pushes the export to a new repository).

## 11 Dec 2026, task WEBDEMO, round 6: page restyle (user request)

- **Changed:** `ui/web/style.css` (purple-blue glass style: frosted cards, gradient borders and tabs, glowing controls,
  aurora background; reduced motion respected), `ui/web/template.html` (logo), `ui/web/app.js` (city map redrawn:
  sidewalks, crosswalks, parks, homes with gardens and solar panels, fenced substation, lamps, lit windows, headlights;
  homes fade between states over 450 ms and moving dots ease within each 15-minute step; colours retuned). Rebuilt
  `web/shahid_demo.html`, regenerated `docs/figures/web_demo.png`; `ui/README.md` lists the new decoration.
- **Not changed:** no Python, no result, no number; every state drawn at a step is the stored one. README untouched.
- Checked: headless Chrome on the four tabs (watch, attack `data-c0-13`, how, audit with tamper), no JS errors;
  `pytest tests/test_web_demo.py tests/test_export.py tests/test_hygiene.py`: `10 passed`.
- Fast gate `VERIFY_FAST=1 run_all.sh WEBDEMO` on a clean clone of `62e12ec`: V1, V2, V4 to V10 exit 0; V3 FAIL only on
  the unstamped `results/paper/` files, the exception explained in round 5. Report in `verification_log.jsonl`.

## 11 Dec 2026, task WEBDEMO, round 7: 3D city map (user request)

- **Changed:** `ui/web/app.js` city map redrawn as a 3D city on a floating platform (fixed perspective camera): one
  building per meter with floors and windows (lit at night, dark when its power is cut), the reporting state and
  SHAHID's verdict on its roof, concentrator masts, the data center tower, the substation with its meter. Fewer
  lights: no per-home data dots, no lamp halos, trees only in the parks; one light per mast to the data center.
  `ui/web/template.html` and `style.css`: the map spans the full page width in both views; the attack choices sit
  in one row above it; the evidence and chart below; clicking a home scrolls to its evidence.
  `ui/README.md` and `CHANGELOG.md` describe the 3D map. Rebuilt page and `docs/figures/web_demo.png`.
- **Not changed:** no Python, no result, no number; every state drawn at a step is the stored one.
- Checked: headless Chrome (watch by day, watch at night, attack with a cut feeder), no JS errors;
  `pytest tests/test_web_demo.py tests/test_export.py tests/test_hygiene.py`: `10 passed`.
- Fast gate `VERIFY_FAST=1 run_all.sh WEBDEMO` on a clean clone of `be684fe`: V1, V2, V4 to V10 exit 0; V3 FAIL only on
  the unstamped `results/paper/` files (round 5 exception). Report in `verification_log.jsonl`.

## 11 Dec 2026 18:20, task WEBDEMO, round 8: stamps for the paper's pooled results

- **Changed:** `scripts/paper_extra_numbers.py`, `paper_interval_pool.py`, `paper_robust_pool.py` now write the usual
  top-level `stamp` (`shahid.stamp`, commit `ac8d971`). Regenerated with their commands from that commit:
  `extra_numbers.json`, `interval_pooled.json`, `robust_pooled.json`, each **identical by value** to the previous file
  (stamp aside). No number of the paper changes. No detector, policy or config change.
- **Still open, explained:** the five per-network files `results/paper/robust_<network>.json` carry no stamp. They come
  from `scripts/paper_robust_balance.py` (one year of simulation per family and seed, hours per network) and were not
  rerun before the deadline; they are not stamped by hand (I7). The non-JSON files of `results/paper/` are now covered
  by the stamped JSONs in the same folder.
- Fast gate `VERIFY_FAST=1 run_all.sh WEBDEMO` on `5bfc978`: V1, V2, V4 to V10 exit 0; V3 down from 15 failures to 6:
  the five per-network `robust_<network>.json` above, and `docs/process/verification_log.jsonl` outside the task's
  `allowed_paths` (a process record written every round; now listed in `scripts/verify/tasks/WEBDEMO.yaml`).

## 11 Dec 2026 20:06, task WEBDEMO, final judge export (3D map, stamped pooled paper results)

- `bash scripts/export_submission.sh --build <dir>` from `8d5062d`: `901 files`, one commit `afee7d6`, no remote. As a
  judge machine (no reference digests, empty LOCALAPPDATA): QUICKSTART PASS (pytest `773 passed, 9 skipped, 2 xfailed`;
  check_numbers; demo; console HTTP 200). On a clone of it, the CI workflow's steps: `check_tables` 0 unmatched,
  `run_all.sh baseline` PASS (V1 to V10, full pytest). The folder `shahid-judge-export` now holds this export.
- Not done here: no merge into `phase2`, no push (the user pushes the export to a new repository).

## 12 Dec 2026 01:10, task WEBDEMO, round 9: stamps for the five per-network robust results

- **Changed:** `scripts/paper_robust_balance.py` writes the usual top-level `stamp` (commit `56ec70b`). Rerun with its
  commands from a clean clone of `56ec70b` (scheduled task, `SHAHID_SERIAL=1`, 11 Dec 22:30 to 12 Dec 00:56):
  `dev`, `confirm urban6`, `confirm rural3`, `confirm rural2`, `confirm semiurb4` (each rc 0, 42 to 53 min), then
  `paper_robust_pool.py`. Every `results/paper/robust_<network>.json` and `robust_pooled.json` is **identical by
  value** to the committed file (stamp aside); the five `robust_<network>_events.parquet` are byte-identical and
  stay as committed. No number of the paper changes. No detector, policy or config change.
- Why: the CI workflow's `run_all.sh baseline` step (V3) failed on the five unstamped files (run #16 on `ae3bfb9`).
- CI's last step, `run_all.sh baseline` (no reference digests) on a clean clone of `a6f61ab` against `phase2` `5057e41`:
  PASS, V1 to V10 exit 0 (pytest `773 passed, 9 skipped, 2 xfailed`; V3 "68 changed files since 5057e41: result
  stamps fresh and clean"). Report in `verification_log.jsonl`. No push (the user pushes).

## 12 Dec 2026, INTEGRATE: every finished branch on one branch (branch `p2/INTEGRATE`, not merged)

- **Asked (user):** commit everything to `phase2`, then merge the `zeineb` and `final-submission` branches.
- **Change:** merges of `p2/STAGE3D`, `p2/DEMO3`, `origin/zeineb` and `origin/final-submission`; choices in `DECISIONS.md`
  W17. Rollback tag `known-good-1797091590` on `d66e670`. `p2/GUARDTAG` was left out at first and merged later the same day.
- **References:** entries above written on branch `zeineb` cite decisions W10, W11 and W12 of that branch; they are now
  W14, W15 and W16, and its Q31 and Q32 are Q33 and Q34.
- **Unchanged:** detector, policy, configs, hooks, models, dataset and every committed replay; the paper's result files
  equal the team's by value.

## 12 Dec 2026, INTEGRATE: `pitch/` and `audit/` removed (branch `p2/INTEGRATE`, not merged)

- **Asked (user):** remove `audit/` and `pitch/`. Decision W18; rollback tag on `de7fb42`.
- **Change:** both folders and `tests/test_deck.py` removed; README, READ_ME_FIRST, submission/README, CHANGELOG, video
  documents, CLAUDE.md, the number and table checks, the allowlist and the export whitelist follow.
- The gate started on `de7fb42` was stopped before it finished, because the tree changed; it runs on the final commit.

## 12 Dec 2026, STAGE3D: live injection in the stage (branch `p2/STAGE3D`, not merged)

- **Why (user):** inject an event live in the site, to show the jury that the system works.
- **Change:** `stage/serve.py` serves the page on this computer and runs an injection through `shahid.live`, the engine of
  the console's Live injection; nothing under `shahid/` changed. New Inject panel (`stage/src/inject.js`): what fails, where
  (list or a click on a house), when, up to four events, four examples; then what was injected beside what SHAHID says, right
  or wrong, never before the replay reaches the decision. The page opened from disk stays the replay alone.
- **Speed:** the grid files are kept in memory, so an injection takes about `5` s once the server is warm (about `20` s at start).
- **Shown as they are:** "Both at once" and "A hard case" are the documented failures; the panel says "Wrong".
- **Also:** pressing Enter twice on the landing page raised an error; the new button cut the top bar's chips; both fixed.
- **Check:** `stage/check_live.py` PASS (injected day against the console's code: `97` replay times, 0 differences);
  `stage/check_ui.py` PASS (`10` days, `970` replay times, 0 differences); `55` tests passed, `1` skipped (stage, link, live, hygiene);
  `check_numbers` LEVELs 1 to 3: 0 unmatched. Verify gate not run on this commit.

## 12 Dec 2026, INTEGRATE: last local branches merged; roadmap to `final-submission` (branch `p2/INTEGRATE`, not merged)

- **Asked (user):** merge the complete work into `final-submission`, with a roadmap, and merge the local branches first.
- **Change:** `p2/GUARDTAG` and `p2/STAGE3D` (`69f85d2`) merged; roadmap in `PLAN.md` section 9; decision W19 (proposed).
- **Check:** `pytest video/test_beats.py` passed. The second gate run was stopped before it finished, because the tree
  changed; the gate runs on the final commit.
- **Found and fixed:** `tests/test_stage_live.py::test_only_this_machines_own_page` failed at random (connection reset):
  `stage/serve.py` refused a POST without reading its body, and Windows resets such a connection. It now reads the body
  (within its size limit) before it answers. What is refused has not changed.

## 12 Dec 2026, STAGE3D: Inject icon, first screen, and speed (branch `p2/STAGE3D`, not merged)

- **Why (user):** an icon for live injection in the icon bar; no ElevenLabs credit in the page, and a line asking for speakers;
  "the ui lags", then "still shows some latency".
- **Icon:** Inject stands first in the rail; from any page it opens the panel beside the scene, pressed again it closes it.
- **First screen:** "Please turn on your speakers". The credit is gone from the page; it stands in `stage/README.md` (the
  free plan's terms ask for it: the user was told).
- **Lag, cause:** `1346` draw calls per frame, drawn house by house, and shadows redrawn every frame. Now about `45` calls
  (merged meshes, one mesh per kind of glow, shadows once). Processor time per frame `20` ms before, about `3` ms now; `43` to `49`
  frames per second before, `58` to `60` now (Chrome and Edge, Intel graphics). Old and new pictures compared at the same instants: at most
  `0.14` % of pixels visibly different.
- **Latency, cause:** entry animations of up to `0.7` s with a blur and a changing letter spacing; now about `0.2` s, opacity and position
  only; camera moves shorter. A machine that keeps dropping frames draws the 3D picture with fewer pixels.
- **Check:** `stage/check_ui.py` PASS (`10` days, `970` replay times, 0 differences); `stage/check_live.py` PASS; `18` tests passed.
  One earlier test run, beside another session's full test run, had one failure whose name was not kept; the two runs since
  passed. Verify gate not run on this commit.

## 12 Dec 2026, STAGE3D: landing page without the small text (branch `p2/STAGE3D`, not merged)

- **Change (user):** the small paragraph under "Enter the replay" is gone; the SIMULATED badge at the top stays (I4).
- **Check:** film, landing page and network opened in the browser without an error; hygiene passed. Verify gate not run on this commit.

## 12 Dec 2026 19:45, INTEGRATE: Verify gate and one fix round (branch `p2/INTEGRATE`, not merged)

- **On `eb09b0a`:** part 1 (`run_all.sh INTEGRATE`) FAIL on V7 and V9 only (V1 full pytest `815 passed, 3 skipped, 2 xfailed`);
  part 2 (`scenarios.sh`) PASS, the five replays equal by value; part 3 (`check_quickstart.sh`) QUICKSTART PASS.
- **Fix round (format only):** the DEMO3 entries' clip lengths, pixel count, font version and cue times are marked as code (V7;
  no value changed); `TEAM.md` and `video/CREDITS.md` say SIMULATED (V9).
- **Also merged:** `p2/STAGE3D` up to `820111a` (an Inject icon in the stage's rail, fewer draw calls; only `stage/` and its
  documents). Part 1 runs again on the result; parts 2 and 3 read nothing this changes, and the judge export gets its own
  quickstart check.
- **Export:** the team's `final-submission` leaves out the task contracts (`scripts/verify/tasks/`, except README and
  baseline), and the export whitelist now does too. Two notes the export adds to `READ_ME_FIRST.md` had come into the source
  with the merge and would have appeared twice; removed from the source. Documents and packaging only.
- **CI:** `final-submission` is red on GitHub at `a33f132`: its last step compares the branch with `phase2`, whose only
  common commit was the Phase 1 one, so every Phase 1 file counted as changed. With `phase2` pushed first, the common commit
  is `a33f132` itself.

## 12 Dec 2026 20:20, INTEGRATE merged into phase2; `final-submission` prepared locally (at the user's request)

- **Gate, round 2, on `93db94c`:** `run_all.sh INTEGRATE` PASS (V1 to V10 exit 0; pytest `815 passed, 3 skipped, 2 xfailed`).
  After it, only packaging changed (`535affb`): export and hygiene tests, V2, V3, V7 and V9 pass on it.
- **Merge:** `p2/EXPORTPKG` (the tip of `p2/INTEGRATE` plus `535affb`) into `phase2` as `fbaeca3`.
- **`final-submission` (local):** `8bece6f`, the judge export of `535affb` (`954` files) as one commit on `a33f132` (W19).
- **Not pushed** (I8). Push `phase2` first, then `final-submission`: the CI comparison needs that order.

## 12 Dec 2026 20:25, the stage's latest fix (branch `p2/EXPORTPKG`, at the user's request)

- **Change:** the three edits not yet committed in the `p2/STAGE3D` worktree, copied as they were: the built page's script takes
  itself out of the document as it starts, because a browser extension that rereads the page at every change froze the
  replay; `stage/check_ui.py` checks it; `stage/README.md` explains it. `p2/STAGE3D` itself (`820111a`) was already merged.
- **Scope:** only `stage/`; nothing in `shahid/`, `ui/`, `configs/` or `results/` changes.

## 12 Dec 2026, STAGE3D: the replay froze for seconds in the user's browser (branch `p2/STAGE3D`, not merged)

- **Seen (user's recording):** while a day played, the picture stopped for up to `3` s at each replay step; paused, it was smooth.
- **Cause, measured in the user's own Chrome:** a browser extension rereads the document at every change, and the page carried its
  script (`4.7` MB: code, replays, sound) in the document. In `25` s of play: freezes of `7.7`, `4.9` and `6.1` s, `9` steps played.
  A browser without extensions never showed it, so the earlier "58 to 60 frames per second" did not see it.
- **Fix:** the script takes itself out of the document as it starts (`stage/src/index.html`). Same browser, same extension, `25` s: no
  freeze (longest frame `153` ms), `30` steps played. `stage/check_ui.py` fails if the document grows over half a million characters.
- **Check:** `stage/check_ui.py` PASS (`10` days, `970` replay times, 0 differences); `stage/check_live.py` PASS; `18` tests passed.
## 12 Dec 2026, REPORTFINAL: the Phase 2 report finalised (branch `p2/REPORTFINAL`, after the freeze)

- **Why:** a team member asked to fix and finalise the report on `phase2` (decision W20). Base `a27e804`.
- **New in the report:** named authors and affiliation, index terms, introduction with related work and a table of
  terms, the brief's evaluation metrics in one table, definitions of missed and false outage, a table of the grids, node
  types (design only), a data-protection note with its source, a deliverables table, a conclusion with next steps.
- **Corrected:** the example day was called a showcase day and is a held-out day of urban6; the poisoning note said every
  rule breaks at two poisoned nodes, and the median does not; "every automatic closure is re-checked" now says
  communication verdicts; explanation quality was called faithfulness only, and protocol 15 measures three properties;
  the reproducibility section said no CI run was green (run `48619754904` on `5057e41` is) and dated the quickstart check
  to 8 December (now 11 December, `349cc4a`); thresholds, verdicts and silence onsets were missing from the sharing table;
  duplicated limitations are merged and four from `docs/LIMITATIONS.md` added (merged events, simulated failure
  durations, hand-set parameters, unknown identifiers).
- **Other files:** `docs/figures/console_situation.png` regenerated by its command; `docs/REPRODUCE.md` (CI row),
  `docs/EXTENDED_REPORT.md` (figure caption), `README.md` and `READ_ME_FIRST.md` (link to the PDF),
  `docs/number_allowlist.yaml` (three entries), `report/references.bib` (the personal-data law).
- **Unchanged:** every result, config, threshold, line of code, ledger row, the Phase 1 paper and the research paper.
- **Checks in the worktree:** LaTeX build exit 0, no undefined reference, no overfull line, every page read;
  `check_numbers` LEVELs 1-3 unmatched 0; `check_tables` unmatched 0; every ledger id cited in the report exists.

## 12 Dec 2026, REPORTFINAL Verify gate (branch `p2/REPORTFINAL`)

- **Round 1:** `bash scripts/verify/run_all.sh REPORTFINAL` on `519a079`: V1 to V8 and V10 exit 0 (V1 full pytest
  `772 passed, 9 skipped, 2 xfailed`), V9 FAIL: the new deliverables table was in a section that never said SIMULATED.
- **Fix round:** the caption says it, the PDF is rebuilt; V2, V3, V7, V9 and V10 run again on the fix commit (result in
  `docs/process/verification_log.jsonl`). V1 is not repeated: the fix changes one caption and the PDF.
- **Parts 2 and 3** (scenario suite, fresh clone) are skipped, as CLAUDE.md allows for a documents-only task; V10 runs
  `tests/test_hygiene.py` and `tests/test_export.py`.

## 12 Dec 2026, REPORTFINAL merged into phase2 (after the freeze, at a team member's request)

- **Merge:** `git merge --no-ff p2/REPORTFINAL` into the local `phase2` as `62b54b6`; base `a27e804`, the head of `origin/phase2`.
- **Unchanged:** every result, config, threshold and line of code; the submission tags; any report already uploaded.
- **Not pushed** (I8): the push and the upload of `report/Project_Report.pdf` are the team's.

## 12 Dec 2026, ROBUST: robust balance, cleanup, business section, memberships (branch `p2/ROBUST`, after the freeze)

- **Why:** a team member asked to use the robustness work of the team on `phase2`, clean the branch, rewrite the README,
  state the society memberships and strengthen the business section (decisions W21 to W23). Base `f43cc55`, with
  `origin/phase2` `d66e670` merged in as `fdf01ee`.
- **Robust balance (protocol 17):** scripts, results and ledger rows P17-01 to P17-08; frozen version 1, the policy and
  the console are unchanged. Run again from the committed code (`2383354`): the `check` command gives 0.0 as the largest
  difference to version 1; all four networks and the development grid give equal values and equal event tables; the
  interval and extra numbers are equal; the pooled file, computed again, is equal. Wrong-map runs: 8 of the 80 were
  repeated (the worst draw of each condition), none differed.
- **Corrections** from part 6 of `docs/process/onboarding/SHAHID_Defence_QA.md`: calibrated map is a study result only;
  what `shahid.reproduce` covers; which protocols git proves; hourly missed-outage rate 0.264 (P17-07).
- **Cleanup:** tool dumps and broken links removed, loose PDFs filed under `docs/process/strategy/`, README rewritten.
- **Checks:** `scenarios.sh` on `fdf01ee` PASS (five replays value-identical); `check_quickstart.sh` on `ac49fd3` QUICKSTART PASS;
  V9 now also looks for image producers in `scripts/paper_*.py` (the SIMULATED label is still required), `selftest.sh` run after it; no product code, config or test changed
  against `d66e670`. Gate result: last lines of `docs/process/verification_log.jsonl`.

## 12 Dec 2026, ROBUST merged into phase2

- **Gate:** `VERIFY_FAST=1 run_all.sh ROBUST` on `a8a3ec7`: V1 to V10 exit 0. The full test suite ran in the fresh clone of
  `ac49fd3` (781 passed, 9 skipped, 2 xfailed); after it only documents, results, records and the V9 check changed.
- **Merge:** `git merge --no-ff p2/ROBUST` into the local `phase2` as `39c800d`. **Not pushed** (I8): a team member pushes.

## 12 Dec 2026, ROBUST: origin/phase2 (INTEGRATE, STAGE3D, `c17f3fa`) merged in

- **Why:** the branch moved while ROBUST was under its gate. 31 files differed on both sides.
- **Taken from `origin/phase2`:** the removal of `pitch/` and `audit/` (W18), the stamped `results/paper/` files and their
  scripts (every JSON equal by value to this branch's run), the web demo, the 3D stage, the research paper, `submission/`.
- **Taken from this branch:** the report (it holds everything the other version added), the cleanup, the README, into
  which the deliverables table and the web demo are brought. Decisions W14 to W17 of this branch are now W20 to W23.
- **Changed for the merge:** `submission/Project_Report.pdf` and its LaTeX package are built from this report;
  `report/Project_Report.pdf` is dropped (one copy). The research paper, its source and its PDF are not touched.

## 12 Dec 2026, ROBUST merged into phase2 a second time, on top of `c17f3fa`

- **Gate:** `VERIFY_FAST=1 run_all.sh ROBUST` on `afa7af4`: V1 to V10 exit 0. The full suite was not repeated on this merge:
  product code, tests and configs are those of `c17f3fa`, which has its own gate; CI runs the full suite at the push.
- **Merge:** into the local `phase2` as `1c679e1`. **Not pushed** (I8).

## 12 Dec 2026, ROBUST: subscription model and membership proof (decision W24)

- **Change:** the business section and `docs/BUSINESS_CASE.md` propose a paid service (setup fee and subscription, with our break-even
  and STEG's); the IEEE account page is in `submission/IEEE_Membership_Proof.jpg` and in the report. The report is 20 pages.
- **Checks:** result in the last lines of `docs/process/verification_log.jsonl`.
- **README table:** the row names of the results table are again those the web demo page is built from
  (`tests/test_web_demo.py` failed on the reworded ones; V1 fast does not run it). After the fix the tests that read documents pass.
