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
  overflow by design); `ffprobe`: 170.000000 s, 1920x1080, 30/1, h264 + aac 48 kHz stereo; deck clip 20.000000 s,
  video only; `ebur128` after `loudnorm`: I -16.0 LUFS, true peak -6.6 dBFS; SIMULATED chip present on 170 of 170
  frames at one per second (amber pixels in the chip's corner, minimum 8271); snapshots read at every caption and
  chip moment; `check_numbers --doc video/demo3/SHOTLIST.md`: checked 159 numbers, unmatched 0;
  `check_numbers --doc video/README.md`: checked 34 numbers, unmatched 0. The capture's own check: the operator log
  has the approval flagged fast and the override.

## 10 Dec 2026 20:10, task DEMO3: click sounds on the press; re-render

- **Change:** `video/demo3/build_hf.py` places each click sound 0.10 s after its mark (`PRESS_LAG`), the delay from a
  click mark to the frame that first shows the press, measured on take 11 (12 clicks; 3 outliers from the glide set
  aside); before, the sound led the press by about 0.07 s. Re-rendered; supersedes the render in the entry above.
- **Output:** `video/build/demo3/shahid_demo_3min.mp4`, sha256
  `74d2b944cf7e12c7adb4e88727d072af3c7e18d48cbc92b65e478f421f1e8bc4` (`video/README.md` updated).
- **Checks:** HyperFrames `check --json` ok true; `ffprobe` 170.000000 s, 1920x1080, 30/1, h264 + aac 48 kHz stereo;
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
  numbers 0 unmatched (CREDITS.md: 1 unmatched, the font version 2.304, there before this change); `pytest
  tests/test_hygiene.py tests/test_export.py` 5 passed; no local path or key in any changed file. Nobody has listened
  to the cut yet: the voice's quality is for a person to judge.
- **Not done:** no merge, no push; D5 unchanged (the team lead's decision).

## 10 Dec 2026 23:00, task DEMO3: the name said as شاهد in the voiced cut
- **Asked:** the user: pronounce SHAHID as the Arabic شاهد. The takes said "Shaheed" (the respelling copied from the
  Phase 1 video's voice), which reads as shahīd, "martyr", not shāhid, "witness".
- **Change:** four takes of the closing line, the name spelled Shah-hid, Shaahid, شاهد and شَاهِد; the user chose by ear
  the last (Arabic script with its vowel marks). `narration3.py` sends that for SHAHID; l03, l23 and l25 requested
  again (only those). The new takes are a little longer: l01 starts at 1.55 s, l02 at 5.1, l03 at 10.6, l23 at 152.5,
  l24 at 161.1, l25 at 165.1. Shot list section 5 and its narration sheet updated.
- **Output (not committed, D6):** `video/build/demo3/shahid_demo_3min_vo.mp4`, 170.000 s, −16.0 LUFS, true peak
  −1.5 dBFS, the SIMULATED chip on 170/170 frames at 1 fps, sha256 `fba78a1f27a6610df36b10a4ac30afc1edddac548e284ceded9e907942369b6d`.
- **Checks:** HyperFrames `check` ok; transcript of the render: every line present, on its anchor; the name is heard
  by an English model as "Shahid"/"Shahhead", which proves nothing about the Arabic: the user's ear is the check.
- **Found, not changed:** the Kokoro cuts, including the submitted short cut (D5), say the name /ʃəhˈid/
  (`video/tts.py`, `FIX`), the same "martyr" reading. Changing them means re-rendering the submitted video: the team
  lead's call.
