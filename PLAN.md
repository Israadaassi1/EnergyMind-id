# PLAN: final window, 8 to 10 Dec 2026 (status: Phase 4, 10 Dec: G5 fixes after the first tag; the current tag is in PROGRESS.md; push and upload by the team lead)

**GO** (team lead, Tue 8 Dec 21:50): D1 to D7 as recommended in section 1 (`DECISIONS.md` W9). This session is
the orchestrator; the other open sessions stay idle. Changes made at GO:
- Task IDs: T3 is `REPORTPDF`, T4 `DECKPDF`, T8 `VIDPICK`, because the branches `p2/REPORT`, `p2/DECK` and
  `p2/VIDEO` already exist. The others keep their names (GATE, LIVE, NOTES, INV4, STALE, SUBMIT, SPLIT).
- T6 also covers the pitcher's guide (`docs/process/onboarding/`): the pitcher reads its numbers aloud. The
  guide is rebuilt once in T9, at the submission commit.
- D1 rests on the spot regeneration of `cp8_single_meter.json` in the value check now running. If that file
  differs by value, clause (c) is suspended and the team lead is asked, as for P2C-01.
- No heavy job (full pytest, scenario suite, quickstart, `demo_day`) runs until the value check ends: commit
  headroom is 9.6 GB, under the 10 GB the side-by-side exception needs. Workers run targeted tests and
  `VERIFY_FAST=1` only until then.

Written for the team lead, who approves it, and for every agent of Phase 3. Internal: the judge export's allow-list
leaves root records out. Everything measured is SIMULATED on SimBench. Gap and finding IDs are rows of GAPS.md;
decisions D1 to D12 are in section 8. Feature freeze Thu 10 Dec 14:00 (Africa/Tunis); the tag is made by 13:00.

## 1. What the team lead decides at GO

| # | Question | Recommended | Why it blocks |
|---|---|---|---|
| D1 | Invariant 4: accept a clause (c), "current by reading the diff", for the 70 files GAPS.md lists so (a value search, an upper bound, finds 46 of them behind a report or pitch number)? | yes, backed by the spot regeneration of `cp8_single_meter.json` running now | without (c) those 46 files' numbers must go: most of the report |
| D2 | The 5 non-regenerable files (Tunisia study, reporting-interval study: ledger TN-*, CAD-*, TBL-03) | remove each number from the report and pitch, or rephrase without it; the finding stays in words, marked "code lost, not reproducible" | the plain reading of invariant 4 is regenerate or remove, and the code does not exist |
| D3 | The dated reproduction records (`repro_check*.json`, `repro_summary.json`: CP11-REPRO, CP11-REPRO2, AU-08) | cite them as dated records of past runs, and add this window's fresh-clone run as the current check | they record runs, they are not produced by the code |
| D4 | Freeze 10 Dec 14:00 or use the brief's 12 Dec (DECISIONS W8) | 10 Dec 14:00; 11 and 12 Dec buffer, unused | sets the schedule below |
| D5 | Which demo video is submitted | the 2:55 console short cut (Full HD, subtitled), and `README.md:10-11` corrected | G31: the README says the console demo video is not finished |
| D6 | Report and deck PDFs: committed, or uploaded only | uploaded only; the tag and the PDFs' sha256 in CHANGELOG.md tie them to the source | both are git-ignored today (`.gitignore:48`, `:54`) |
| D7 | Membership proof (bonus, three points) | the team lead uploads it | G35: nothing in the repository proves it |

If `results/p2/confirm.json` (P2C-01, the confirmatory headline) does not regenerate equal by value, that is a
changed confirmatory result, not a restamp: I stop and ask (I3, I4). No agent resolves it.

## 2. Gaps ranked by jury score per hour

Jury value: what a judge would score or penalise. Hours: working time of an agent or the orchestrator, without
queued compute.

| Rank | Task | Gaps | Jury value | Hours |
|---|---|---|---|---|
| 1 | T8 video decision and README fix | G31 | required deliverable; the README contradicts it | 0.5 |
| 2 | T3 report PDF | G29 | required deliverable; nothing to upload today | 1.5 |
| 3 | T4 deck PDF | G32 | the 5-minute pitch has no slides file | 1 |
| 4 | T7 value-check results applied | G39 (12 files) | a stale headline number is disqualifying | 1 |
| 5 | T6 invariant 4 applied to report and pitch | G39 (5 + 5 files) | a non-reproducible number is disqualifying | 3 |
| 6 | T2 live injection guard | CR-02, CR-03, G33 | the 3-minute live demo shows nothing, or a traceback | 1.5 |
| 7 | T1 scenario gate command | CR-06 | none directly; every later code merge depends on it | 1 |
| 8 | T5 method and privacy notes | CR-01, CR-04, CR-05, G22 | answers "what happens at 23:00?" and "which Tunisian law?" | 1 |
| 9 | F1 split note for a silence that fits neither cause | G01, G10 | a non-obvious capability on the two failures we show on purpose | 4 |
| 10 | T9 submission (Phase 4) | G30 | the judges' fresh clone must run | 2.5 |

## 3. MUST-FIX tasks

Commands run in the task's worktree with the main checkout's venv:
`export SHAHID_PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/Scripts/python.exe"
PYTHONIOENCODING=utf8 SHAHID_WORKERS=2`. "Docs checks" means `for v in v2_numbers v3_hygiene v7_doc_numbers
v10_dod; do bash scripts/verify/$v.sh <ID> || exit 1; done && "$SHAHID_PY" scripts/verify/v9_simulated_labels.py
<ID>`. "Full gate" means `bash scripts/verify/run_all.sh <ID>`, then `bash scripts/verify/scenarios.sh` (T1), then
`QUICKSTART_PY="$SHAHID_PY" bash scripts/check_quickstart.sh`, all exit 0. Each task writes
`scripts/verify/tasks/<ID>.yaml` (DoD, allowed paths) first and appends its PROGRESS.md entry.

**T1 GATE: one command for gate part 2** (worker-packaging; effort high)
- Change: `scripts/verify/scenarios.sh` clones HEAD outside the repository, runs `shahid.demo_day` and
  `shahid.demo_eval` for the five scenarios, compares each file with the committed one through
  `shahid.restamp.same`, drops `groups[].record.detector_version` from replay JSON first, runs
  `explain.verify_log` on each log, prints one JSON line and exits 0 only if all match. `scripts/verify/selftest.sh`
  gains a deliberate break (one verdict changed in a committed replay) that must exit 1. `docs/REPRODUCE.md`
  names the command. `restamp.same` is not changed (D9).
- Verify: `VERIFY_FAST=1 bash scripts/verify/run_all.sh GATE`; `bash scripts/verify/scenarios.sh` exit 0 at the
  task head; `bash scripts/verify/selftest.sh` exit 0. No product code changes, so no quickstart.
- Cost 1 h, compute 5 min per run.

**T2 LIVE: the live injection accepts only what the detector can show** (worker-console; effort high)
- Change: `live.validate` rejects, with a plain reason, an event that starts after the last onset the detector
  decides in the replayed day (index above 96 - K - L_max, so 22:30 with K = 2 and L_max = 4, read from
  `results/detector_params.json`, not typed in) or lasts fewer than K intervals. `ui/app.py` catches any exception
  of `live.run` at the boundary, shows one sentence and keeps the stored days; the traceback goes to stderr.
  `ui/README.md` and `pitch/demo_script.md` state the limits.
- Tests (ran 8 Dec, PROGRESS.md, give the expected cases): accepted `outage:feeder=3@22:30+4`, `+2` for an outage,
  a concentrator and a meter; rejected `@22:45`, `@23:00`, and every `+1`; the console survives a `RuntimeError`
  from `live.run`.
- Verify: full gate. Cost 1.5 h, compute about 55 min.

**T3 REPORT: build and check the report PDF** (orchestrator; effort medium)
- `latexmk -pdf -interaction=nonstopmode -cd report/main.tex`, fix the build errors in `report/`, read every page
  against GAPS.md, `check_numbers` and `check_tables` exit 0. Rebuilt in T9 at the tag.
- Verify: latexmk exit 0, no undefined reference in `report/main.log`, docs checks. Cost 1.5 h.

**T4 DECK: build and check the deck PDF** (worker-writer; effort medium; after T6 touches the pitch)
- `latexmk -pdf -cd pitch/slides/deck.tex`, layout fixes only, slide count fits the 5-minute speaker script.
- Verify: latexmk exit 0, docs checks. Cost 1 h; one timed rehearsal is the team's.

**T5 NOTES: method limits and the privacy law** (worker-writer; effort medium)
- `docs/METHOD.md` and `docs/LIMITATIONS.md`: no group is decided in the first 14 days of history or with an onset
  after 22:30 (CR-04, `shahid/detect.py:164`); the latent index fault of `detect.arrays` and the guard an
  integration must add (CR-01, `docs/INTEGRATION.md`); the unsigned log anchor (CR-05). `docs/SHARING_PROTOCOL.md`
  and `docs/BRIEF_COVERAGE.md` (A4.2): the Tunisian data-protection law, with its official source (I4; the
  proposal cites the bill, proposal p. 9, ref. [22]). New numbers go to `docs/process/ledger_pending/NOTES.md`.
- Verify: docs checks. Cost 1 h.

**T6 INV4: invariant 4 applied to the report and the pitch** (orchestrator; effort high)
- After D1 to D3. Every number of rows TN-*, CAD-*, TBL-03 (and of the class D1 rejects, if rejected) is removed
  from `report/sections/*.tex`, `pitch/*.md`, `pitch/slides/deck.tex`, `README.md`, `READ_ME_FIRST.md`,
  `video/README.md` and `video/STORYBOARD.md`, or rephrased without it; each occurrence is checked by hand,
  because a value search also finds coincidences (117 token hits, many of them 0.5 or 0.000). The ledger rows
  are marked "not reproducible: code lost" with the date, not deleted. Example of a coincidence: 0.996 in
  `video/narration.py:67` is a case's posterior (C9-01), not the CAD-3 accuracy.
- Verify: docs checks; `check_numbers`; a listing script shows no remaining occurrence of the withdrawn values in
  those files. Cost 3 h.

**T7 STALE: apply the value check now running** (orchestrator; effort high, but the issue is authority)
- The cold-clone run started 8 Dec 21:11 (PROGRESS.md) regenerates P2C (p2cache, `p2_v2 select`, `p2_v2
  diagnose`, `p2_confirm simulate` and `evaluate`), `diag_export`, `cp8_single_meter`, `refit_check`, `cp10` and
  the four other demo days. Equal by value: recorded current under (a), GAPS.md classes updated. Different: the
  regenerated file is committed from its command in a worktree and the ledger and documents follow; P2C-01
  different: stop (section 1). `cp5_gap.json` (C5-01, unverifiable) is regenerated the same way.
- Verify: the comparison output (`same`, stamps stripped); then V2, V3, V10 and `check_tables` for any committed
  file. Cost 1 h, compute about 5 h (cold cache).

**T8 VIDEO** (orchestrator; effort medium): after D5, `README.md:10-11`, `video/README.md` and
`pitch/FALLBACK_KIT.md` name the submitted file; if it is committed, under `docs/media/` with its sha256.
Verify: docs checks. Cost 0.5 h.

**T9 SUBMIT (Phase 4)** (orchestrator; effort medium)
- `CHANGELOG.md` (one page: changes since Phase 1), README judge commands checked by running them, figures and
  metrics regenerated by their stamped commands where a producer changed, report and deck PDFs rebuilt, tag
  `submission-2026-12-10` (local; pushing is the team lead's, I8), `bash scripts/export_submission.sh --build
  <dir>` then `bash <dir>/scripts/check_quickstart.sh`, and the fresh-clone check at the tag.
- Verify: all of the above exit 0, recorded in PROGRESS.md. Cost 2.5 h, compute about 1 h.

## 4. New feature (one)

**F1 SPLIT: which part of a silent group lost power, when the balance fits neither cause** (worker-science, Opus;
effort xhigh, see below)
- **What it proves:** one transformer meter can apportion a mixed silence among feeder and concentrator blocks.
  A grid engineer expects that to need a meter at each feeder head. Today a group that spans two blocks gets one
  verdict for all its meters.
- **How:** for a group whose meters span 2 to 4 blocks (distinct feeder and concentrator pairs), every assignment
  of blocks to "lost power" or "lost data" is scored with the frozen detector's own terms: R and sd_O from the
  group's evidence, and M and the group spread from `detect.evidence` on the union of the "lost data" blocks.
  With one block the two assignments are exactly the detector's two hypotheses (a test). The note appears only
  when the best assignment beats the next by the detector's own band (`abstain_band`), otherwise "cannot split".
  It is a field of the replay group and a template line (I6). The verdict, the route and the decision log are
  unchanged (I5); no rate is claimed (I3: no untouched grid remains, so this is development only).
- **Scenarios:** `feeder_outage` (38 meters: 37 on feeder 3, 1 on feeder 2; verdict COMMS_FAILURE, route
  G1-fits-neither, `results/demo/feeder_outage.json`) is where it should name feeder 3 as lost power.
  `both_at_once` (52 meters: 30 on feeder 0, 22 on concentrator 2) is where it may honestly say "cannot split":
  at 11:00 rooftop PV makes the expected energy small (R -4.1, M -5.4, sd_C 1.8,
  `results/demo/both_at_once.json`).
- **Go or no-go after the first hour:** the protocol note is committed first
  (`docs/process/protocols/`). If the split is not confident on `feeder_outage`, or is confident and wrong on any
  of the nine demo days, the feature is dropped and the negative result recorded.
- **Files:** `shahid/split.py`, `shahid/demo_day.py` (one group field), `shahid/explain.py` (one template),
  `ui/panels/detail.py` (one line), `tests/test_split.py`; the regenerated replays in their own commit, with the
  diff stated in PROGRESS.md (invariant 3).
- **Cost** 4 h, compute about 55 min for the full gate. **Risk:** a wrong split shown with confidence (mitigated by
  the band and the go or no-go); the five replays change (one new key each).
- **Effort:** high is not enough. This is new inference on top of a frozen detector: the generalised
  likelihood must equal the detector's exactly for one block, and it must read observed data only
  (`tests/test_no_leak.py`). xhigh for the design and that equivalence test.

## 5. NOT DOING

- Regenerating the 70 "by reading" files: the 26 to 28 Nov restamp spent more than eight hours each in
  `cp5_compare` and `cp6_sweep`. D1 asks for clause (c) instead.
- Rebuilding `shahid/tunisia.py` or `shahid/cadence.py`: a new method, days of work, and no protocol.
- A second or third feature. Considered and dropped: a calibrated-confidence wording (H7 not supported,
  `results/p7/reliability.json`), a detection floor by hour (an evaluation needing a protocol), a live
  operator-load counter (not new to a grid engineer).
- Any change to `shahid/detect.py` (frozen v1), to routing (it would make the P11 load numbers stale, G20) or to
  `restamp.same` (the restamp depends on it).
- The CR-01 code guard inside the detector; the separate anchor store (CR-05); an allow-list for hook routes (CR-07).
- Drift detection (G03), a falsification day (G06), the people study (G13), French and Arabic templates (G14),
  operator trials (G20), signatures or network transport (G24), a measured second-node benefit (G27), the STEG
  questions (G38).
- Pushing, moving `main`, or deleting anything (I8); claudex-loop (DECISIONS, PROGRESS.md 8 Dec).

## 6. Who owns which files (at most three agents at once)

| Agent | Tasks | Writes only | Never |
|---|---|---|---|
| orchestrator | T3, T6, T7, T8, T9; merges; records | `report/`, `docs/CLAIMS_LEDGER.md`, `docs/number_allowlist.yaml`, `configs/`, `results/README.md`, root files | product code |
| worker-packaging (Sonnet) | T1 | `scripts/verify/`, `docs/REPRODUCE.md` | `shahid/`, `ui/`, results |
| worker-console (Sonnet) | T2 | `shahid/live.py`, `ui/app.py`, `tests/test_live*.py`, `tests/test_ui_*.py`, `ui/README.md`, `pitch/demo_script.md` | `ui/panels/`, `detect.py` |
| worker-writer (Sonnet) | T4, T5 | `pitch/slides/`, `docs/METHOD.md`, `docs/LIMITATIONS.md`, `docs/INTEGRATION.md`, `docs/SHARING_PROTOCOL.md`, `docs/BRIEF_COVERAGE.md`, `docs/process/ledger_pending/` | report, results, code |
| worker-science (Opus) | F1 | `shahid/split.py`, `shahid/demo_day.py`, `shahid/explain.py`, `ui/panels/detail.py`, `tests/test_split.py`, `docs/process/protocols/`, `results/demo/` (regenerated) | `detect.py`, `policy.py`, `configs/` |

Files shared by two tasks are written in sequence, never at once: T6 edits the numbers in `pitch/` and
`pitch/slides/deck.tex` before T4 builds the deck; T8 and T9 edit `README.md` after T6.

## 7. Schedule (if GO comes Wed 9 Dec by 08:00) and cut order

| When | Agents | Compute queue (one heavy job) |
|---|---|---|
| now to Wed 03:00 | none | value check (T7 input) |
| Wed 08:00 to 12:00 | T1, T2, T5; orchestrator T8, T3 | T1 gate runs; T2 full gate |
| Wed 12:00 to 18:00 | F1; orchestrator T7, T6 | T2 merge; `cp5_gap` |
| Wed 18:00 to 22:00 | T4; orchestrator T6 | F1 full gate |
| Thu 08:00 to 13:00 | orchestrator T9 | export check, fresh clone at the tag |

If 4 hours are lost, cut in this order: F1's console line; then F1 entirely; then T5's CR notes (the privacy law
stays); then the value check of the demo days that feed no report number; T2 falls back to two lines in
`pitch/demo_script.md`. Never cut T3, T4, T6, T7, T8 or T9.

## 8. Decisions: choice, rejected alternative, tradeoff

| # | Choice | Rejected | Tradeoff |
|---|---|---|---|
| D1 | clause (c) for the 70, with one spot regeneration | regenerate all of them | relies on reading diffs; the spot check and the default-off nature of the changes limit the risk |
| D2 | remove or rephrase the TN and CAD numbers | keep them labelled historical; rebuild the code | the Tunisia comparison loses its numbers; the sourced Tunisia facts stay |
| D3 | dated records plus this window's run | delete the reproduction claims | the old counts stay, with their dates |
| D4 | freeze 10 Dec 14:00 | work to 12 Dec | two days of buffer, a shorter window |
| D5 | the console short cut | submit the explainer | the explainer stays in the repository as a second video; it shows no working console, which the brief's demo video is for |
| D6 | PDFs uploaded only, sha256 recorded | commit them | the repository does not hold the uploaded file; the tag rebuilds it |
| D7 | proof from the team lead | claim the points without proof | none |
| D8 | one feature | three | less to show; more of the window for the deliverables |
| D9 | the gate script strips `detector_version` | change `restamp.same` | two comparison paths to keep in step |
| D10 | `live.validate` rejects with a reason, limits read from the detector parameters | clamp silently; a hard-coded 22:30 | a presenter sees a refusal instead of a silent day |
| D11 | the console catches every `live.run` failure at the boundary | catch only the known ones | may hide a bug, so the traceback goes to stderr |
| D12 | F1 as a note, not a route | a routing change | the operator still decides; no load number moves |

claudex-loop: no (PROGRESS.md, 8 Dec).

## 9. Roadmap of 12 Dec: the complete work into `final-submission` (user's request)

Each step starts only when the one before it has passed. Pushes, branch deletion and the upload are the team's (I8).

| Step | What | Owner | Done when |
|---|---|---|---|
| R1 | Local branches into `p2/INTEGRATE`: `p2/STAGE3D` (to `69f85d2`), `p2/DEMO3`, `p2/GUARDTAG`. Not `submission/phase-1` (frozen, I1) | orchestrator | merged |
| R2 | `origin/zeineb` and `origin/final-submission` into `p2/INTEGRATE`; `pitch/` and `audit/` removed (W17, W18) | orchestrator | both are ancestors |
| R3 | Full Verify gate on the final commit; no new work on any branch from here | orchestrator | three parts exit 0 |
| R4 | `p2/INTEGRATE` into `phase2`; records | orchestrator | spot-check on `phase2` passes |
| R5 | Judge export from `phase2`; its own quickstart check, without the reference-machine flag | orchestrator | exit 0 |
| R6 | The export as one commit on a local `final-submission`, on top of `a33f132` (W19); compare with `a33f132` so nothing of the team's is lost | orchestrator | differences read and explained |
| R7 | Push `phase2`, then `final-submission`; read the CI runs | team lead | CI green on both |
| R8 | Open the branch as a judge would; upload the report, paper, deck and video | team lead | links open without a login |
| R9 | Delete `israa/phase2-planning` (local and `origin`); tag the submitted commit | team lead | branch gone, tag set |

If time runs short: submit `final-submission` as it stands (`a33f132`), which is complete on its own.
Open choices for the team: which demo video is uploaded (the short cut of D5, or the voiced 3-minute cut of DEMO3), and
whether `submission/Research_Paper.pdf` is built again from the newer source.
