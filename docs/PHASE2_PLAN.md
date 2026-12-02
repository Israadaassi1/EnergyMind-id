# SHAHID Phase 2 plan (gate G1)

Written for: the team lead, who approves gate G1, and for every worker and later session.
Date: Wed 25 Nov 2026 (Africa/Tunis). Basis: `docs/PHASE2_STATUS.md` (G0, approved 24 Nov).
Status: **approved at G1 on Wed 25 Nov 2026** (D1-D5 as recommended; D6, D7 open; D8 proposed).
Changes made after approval are listed in section 8. Every SHAHID result this plan refers to is
SIMULATED on SimBench networks.

This plan supersedes the schedule of `docs/phase2/06_ROADMAP.md` (15 Nov), whose week-1 items were never
started, and keeps its feature IDs (F-01 to F-13) so the two documents can be read together.

## 1. What shapes the plan

- **Eight working days to the numbers freeze** (Thu 3 Dec 20:00); all runs finish by Wed 2 Dec.
- **No usable untouched grid remains.** rural2 and semiurb4 were spent by the confirmatory batch P2C-01.
  Every method change in Phase 2 is therefore *development-only*, or is checked on scenario-1 variants of
  examined grids (`urban6--1-sw`, `rural2--1-sw`) under a new protocol and labelled "partly new". This
  also cancels the roadmap's F-03 confirmatory run on rural2 and semiurb4, which would break I3.
- **Version 1 stays frozen.** F30 is fixed by a guard in the escalation step, not inside `detect.py`, so no
  Phase 1 number changes and the guard can be tested against v1 decisions directly (decision D4).
- **Compute is the bottleneck.** One heavy job at a time, `SHAHID_WORKERS=4` (12 ran out of memory), long
  jobs overnight. The long reproduce check alone takes well over an hour here.
- **Usage limits.** Two concurrent Opus agents hit the 5-hour limit on 25 Nov. At most one Opus worker runs
  at a time; Sonnet is the default; Haiku does all mechanical verification.
- **Promises in the submitted proposal** (10-page repo PDF): promise 1 includes a target of at most 1.93
  human items per transformer-day (4.15 with the escalating gate today); contribution 5 claims protocols
  committed before each confirmatory run.

## 2. Tasks

Worker models: Opus only where the task designs a protocol, statistics, or authority logic; Sonnet
otherwise. Estimates are worker-days of wall time. "Latest safe start" leaves one day of slack before the
task's gate.

| ID | Closes gap (status ref.) | Roadmap | Worker (model, why) | Est. | Depends on | Latest safe start | Fallback (handbook 15.6 spirit) |
|---|---|---|---|---|---|---|---|
| **T01 POLICY** | F30 on stage; re-check not executed; escalating gate unwired; promise 1 (sec. 6.5, 7 #1-2) | F-01 | worker-science (**Opus**: authority logic, protocol, measurement) | 2.5 d | G2 | Fri 27 Nov | guard and re-check measured on stored records only, labelled development-only |
| **T02 CONSOLE** | console findings 3, 6-10 (sec. 7); provisional re-check visible; tamper anchors | F-08 | worker-console (Sonnet) | 2 d | T01 interface (day 1) | Mon 30 Nov | crash fixes and anchors only; re-check shown from T01 results |
| **T03 JUDGE-REPO** | nested repo, dead CI, streamlit unpinned, models/, LEVEL 4, finding 5a, README (sec. 4, 7 #4-5) | F-13 p1, F-10 p1 | worker-packaging (Sonnet) | 2 d | G2; **root move first, before any other worktree** | Thu 26 Nov | keep nesting; root README with `cd` and a root CI wrapper |
| **T04 RESTAMP** | broken proof chain (sec. 2, risk 2) | F-13 | worker-packaging (Sonnet) + 1 night of compute | 0.5 d + night | T03 | Sun 29 Nov (night) | no restamp; `docs/process/LOST_HISTORY.md` and the LEVEL 4 baseline only |
| **T05 TABLES** | results table with held-out column and 3 seeds, ablations, calibration/ECE, latency, precision/recall (sec. 6.3 #4-6, #8; 6.6) | n/a | worker-science (Opus writes protocol 14 in 1 h; Sonnet executes) | 1.5 d | G2 | Mon 30 Nov | consolidated table and calibration figure only |
| **T06 DRIFT-FALSIFY** | drift and falsified-reading injectors and a meter-health test (brief II; sec. 6.6) | F-04 | worker-science (**Opus**, after T01) | 3 d incl. 2 nights | protocol 12 committed first | Sat 28 Nov | injectors, documentation and the fault-free false-alarm rate only (roadmap cut 6) |
| **T07 COLLECTIVE** | sharing protocol (shared / local / why), poisoning test (sec. 6.3 #9) | F-05 reduced | worker-science (Opus protocol 13; Sonnet executes) | 1.5 d | G2 | Mon 30 Nov | protocol document and bulletin schema, poisoning analysed on p8 results |
| **T08 GOVERNANCE+BUSINESS** | H0-H6 action catalogue (sec. 6.4); 38 null cost lines (bonus point) | F-09 | worker-writer (Sonnet) | 1 d | T01 for the "implemented" column | Wed 2 Dec | formulas with an explicit "no quotation" note |
| **T09 REPORT** | Phase 2 report (brief headings) | n/a | worker-writer (Sonnet) | 3 d | skeleton: G2; numbers: G3 | skeleton Sun 29 Nov; numbers Fri 4 Dec | PDF of `EXTENDED_REPORT.md` plus the new sections |
| **T10 VIDEO** | demo video of the working console (sec. 6.1) | F-10 | worker-console (Sonnet) | 2 d | T02, G3 | Fri 4 Dec | ffmpeg console capture, burned-in subtitles, existing explainer |
| **T11 PITCH** | 5-min deck, 3-min demo script, speaker script, Q&A, recorded fallback | n/a | worker-writer (Sonnet) | 1.5 d | G3, T10 | Sat 5 Dec | deck from `docs/phase2/12_DECK_OUTLINE.md` and the script |
| **T12 PEOPLE** | explanation study (promise 2) | F-06 | **human** recruiting; analysis by worker-science (Sonnet) | 0.5 d after data | at least 8 participants answered | answers by Wed 2 Dec | cut, explained in Limitations |

Points per day, highest first (rough): T03 (Deliverables, about 2 points per day), T01 (Technical and
Prototype, about 3 per day), T08 (bonus 1 plus governance, about 3 per day), T02, T11, T09, T10, T05, T07,
T04, T06. Required deliverables (T03, T09, T10, T11) and Phase 1 promises (T01, T12, T06) come before extras.

## 3. Definition of done (these become each task's V10 checks)

Every task also passes `bash scripts/verify/run_all.sh <id>` (V1-V9) in its worktree. Each task gets a
manifest `scripts/verify/tasks/<id>.yaml` at dispatch with its protocol, results, determinism command,
allowed paths and the checks below.

- **T01** `pytest -q tests/test_policy.py` exits 0 and covers: the F30 probe (R = -5, M = 4.65) goes to a
  human with reason "evidence fits neither cause"; `feeder_outage` group 7 goes to a human; a COMMS verdict
  whose silent meters deliver under half their backlog by onset + 32 intervals is escalated, and one that
  delivers more stays closed; OUTAGE is never AUTOMATED; H5 and unknown causes go to a human; v1.1 equals v1
  on every stored decision where neither guard nor gate fires. Protocol
  `docs/process/protocols/11_policy_v1_1.md` is committed before `results/p11/` (V4).
  `python -m shahid.p11_policy` regenerates `results/p11/*.json` identically (V5). The results report, per
  record family: real outages closed automatically (target 0), human items per transformer-day against
  the 1.93 promise, false-outage and missed-outage rates. Ledger rows in `docs/process/ledger_pending/T01.md`.
- **T02** `pytest -q tests/test_ui_*.py` exits 0 and covers: a corrupted operator log shows a banner, not an
  exception; Reset archives the session instead of deleting it; tail truncation is detected through a
  stored anchor (entry count and head hash); demo decision logs are verified on load; the re-check timer
  runs from the silence onset and is driven by T01; Escalate lands in a supervisor lane; Override records
  the replacement cause; AUTOMATED items show as provisional with their re-check, not as human work; the
  Trust panel is labelled evaluation-only; `.streamlit/config.toml` binds `localhost`. A new
  `tests/test_ui_scenarios.py` drives every scenario and view under AppTest with 0 exceptions.
- **T03** From a fresh clone root, a script runs the README quickstart verbatim: install, `pytest -q`,
  `check_numbers` (exit 0, LEVEL 4 within `docs/process/LOST_HISTORY.md`), `demo`, console start. Also:
  `requirements-ui.lock` pins streamlit, altair and their dependencies; `pyproject.toml` declares
  `requires-python`; `python -m shahid.models verify` checks every artefact hash in `models/` (each with a
  loader and a model card); `verify_repro` no longer rewrites a tracked file, so `pytest -q
  tests/test_numbers.py` passes after it; the root CI workflow parses and lists pytest, both checkers, a
  demo smoke run and `run_all.sh baseline`. CI green on GitHub needs a push (decision D5).
- **T04** A comparison script shows every `results/**/*.json` value identical before and after
  `python -m shahid.reproduce` (stamps excluded); `check_numbers` LEVEL 4 then finds every regenerated
  commit; rows that depend on the missing cadence and Tunisia code are marked "not regenerable" in the
  ledger. `LOST_HISTORY.md` states that the Phase 1 run order stays unprovable.
- **T05** Protocol 14 (post-hoc, descriptive) committed first. `python -m shahid.p14_tables` regenerates
  `results/p14/{results_table,ablation,calibration,latency}.json` identically; the table has development,
  held-out, untouched and never-used columns with per-seed spread; precision, recall, false-positive rate,
  ECE and latency p50/p90 per grid; ablations without the energy balance, without the feeder split and
  without load history; every figure labelled SIMULATED.
- **T06** Protocol 12 (from the F-04 draft) committed first. Injector unit tests pass; the drift and
  falsification classes are documented in `docs/anomaly_generation.md`; detection rate against magnitude,
  time to detect and false alarms per meter-day are reported for the development grid and one labelled
  scenario-1 variant; runs reproduce identically.
- **T07** `docs/SHARING_PROTOCOL.md` answers what is shared, what stays local and why, with a bulletin
  schema. Protocol 13 committed first; the poisoning run reports decisions flipped with and without robust
  aggregation; deterministic.
- **T08** A catalogue table maps H0 to H6 and HU to action, authority, reversibility, impact and
  "implemented / design-only"; the escalation table names H5 as human-only; every cost line in
  `configs/business.yaml` has a sourced value or a labelled range; `pytest -q tests/test_business.py` exits 0.
- **T09** `latexmk -pdf` builds the report with 0 errors; it uses the brief's headings (Complete Workflow,
  Escalation Logic, Collective-Defense Design) and the sections of the spec, including "Changes since
  Phase 1", the goal-coverage table and the business case; `check_numbers` covers its sections (V7);
  every figure is regenerated by code (V9).
- **T10** The video plays end to end, stays within the organisers' limits (decision D7), has English
  subtitles, shows SIMULATED on every scene, and every on-screen number passes V7; a recorded demo fallback
  exists.
- **T11** Speaker script within 650 to 700 words (5 min at 130 wpm); demo script with timestamps fits
  3 min; 20 Q&A answers of at most 65 words each, each citing a ledger row or file; all texts pass V7 and V9.
- **T12** `python -m shahid.p7_people analyse` produces `results/p7/people_study.json` and ledger row
  P7B-01, or the cut is recorded.

## 4. Waves and critical path

At most 4 workers at once, each with its own Haiku verifier; at most 1 Opus worker.

| Wave | Dates | Workers |
|---|---|---|
| 1 | Thu 26 to Sat 28 Nov | T03 (first: the root move, merged before others branch), T01 (Opus), T05 (Sonnet), T08 catalogue part |
| 2 | Sat 28 Nov to Wed 2 Dec | T02, T06 (Opus, after T01), T07, T09 skeleton; T04 overnight 29-30 Nov |
| G3 | Thu 3 Dec | gate reviewer reproduces every headline number from a clean clone; tag `phase2-numbers` |
| 3 | Thu 3 to Tue 8 Dec | T09 numbers, T10, T11, T08 final, T12 analysis if data exist |
| G5, G6 | Wed 9, Thu 10 Dec | harsh-judge review and fixes; freeze, tag `phase2-final`, `dist/` bundle |

**Critical path:** T03 root move, then T01, then T02, then T10 and T11, then G4. A second path runs T01 and T06
into G3. A one-day slip in T01 consumes the slack of the whole path.

**Compute calendar** (one heavy job at a time):

| Night | Job |
|---|---|
| 26-27 Nov | T01 measurement on stored records; T05 recomputations |
| 27-28 Nov | T01 scenario-1 variant worlds (`urban6--1-sw`, `rural2--1-sw`) |
| 28-29 Nov | T06 development runs on semiurb5 |
| 29-30 Nov | T04 full reproduction for restamping (about 8 to 12 h) |
| 30 Nov-1 Dec | T06 run on the scenario-1 variant; T07 poisoning |
| 1-2 Dec | buffer and reruns; all runs done by Wed 2 Dec |

## 5. Cuts (planned, not built; each is stated in the report)

| Cut | Why | How the report explains it |
|---|---|---|
| Operator trials with STEG operators (promise 1, part) | no operator access | replayed scenarios only; trials listed as the first pilot step |
| Retrospective test on one substation (promise 6) | needs STEG data | stated with the questions sent to STEG |
| Field voltage comparison (promise 4, part) | no field data | simulated neighbour comparison remains a measured negative |
| Load-dependent gap model and detector v1.2 (promise 3, part; F-03) | no confirmatory grid left; low points per day | development result only if time remains, else design |
| Live mode with on-stage injection (F-02) | 12 h and risk on stage | replay console with the wired policy |
| Tunisia cells and the cadence/Tunisia code port (F-11, F-13 part 2) | code absent from every branch | ledger rows marked "Phase 1 result, code not regenerable" unless the history is found (Q2) |
| Calibrated display probability (F-07), hardware bench (F-12), precedent network | low points per day | future work |
| YP membership bonus point | no YP member | stated in the team section |

## 6. Human-only tasks

| Task | Owner | Deadline |
|---|---|---|
| Search for the original git history (`cadence-study`, `tunisia-study`, the 44 ledger commits) | team lead | Thu 26 Nov |
| Recruit at least 8 people for the explanation study and collect answers | team | Wed 2 Dec |
| Send the STEG letter (`docs/phase2/09_STEG_LETTER.md`), if wanted | team lead | Thu 26 Nov |
| Ask the organisers for video length, file sizes, report limits, anonymity (`docs/phase2/08_QUESTIONS_TO_ORGANISERS.md`) | team lead | Fri 27 Nov |
| Membership proof (PES, IES, PES+IES) for the report | team | Mon 7 Dec |
| Voice-over: keep the text-to-speech voice or record a human voice | team lead | Thu 3 Dec |
| Repository access for the judges and the push of the final tag (I8) | team lead | Thu 10 Dec |
| Rehearse the 5 + 3 minutes at least five times, the first on Sat 5 Dec | team | 5 to 12 Dec |
| Upload the submission | team lead | Fri 11 Dec (deadline Sat 12 Dec) |

## 7. Decisions needed at G1

| # | Decision | Recommendation |
|---|---|---|
| D1 | Approve this plan, its waves and its cuts | yes |
| D2 | Move the project from `shahid-tsyp14-main/` to the git root (one rename commit, no history rewrite) | yes, first thing in T03; it fixes CI and every README command |
| D3 | Restamp all results by rerunning the Phase 1 code at a Phase 2 commit (T04) | yes, with the caveat stated: it proves reproducibility, not the Phase 1 run order |
| D4 | Fix F30 with a guard in the escalation step, leaving detector v1 frozen | yes; a detector change would alter Phase 1 numbers with no grid left to confirm it |
| D5 | Allow one push of `phase2` to origin when CI must run (about G4), and the final tag at G6 | yes, each push confirmed by you at the time |
| D6 | Text-to-speech or human voice-over | your call |
| D7 | Video length and file limits, once the organisers answer | needed by Thu 3 Dec |
| D8 | Publish the judge-facing repository as a clean export: a new repository, one commit, built from a whitelist; this repository stays private (`docs/phase2/` is in the history of every branch) | yes; T03 prepares a dry-run list now, nothing is created before you decide; needed by G6 |

## 8. Changes after G1 approval

| Date | Change | Why |
|---|---|---|
| 25 Nov | The root move was done by the orchestrator in its own worktree (`p2/T03-move`), merged as `534e16a` | it touches nearly every shared file, and every other worktree branches after it |
| 25 Nov | T08: `configs/business.yaml` has 9 null cost values, not 38 | the earlier count included null currencies and sources |
| 25 Nov | T05: Sonnet drafts protocol 14 and the orchestrator reviews it before any code or run | T01 holds the only Opus slot |
| 25 Nov | T01, T03, T05 and T08 briefs gained design notes from an internal review (`docs/process/briefs/`) | a second F30 case on held-out data, a re-check trap, dead escalation conditions, cost-table labels |
| 25 Nov | Protocol 00 gained a dated disclosure about rural1-type networks | required by its section 5 before any rural1 run |
| 25 Nov | **Speed-up (team lead's request):** one review loop per feature; whole feature per dispatch; the ponytail build rule; heavy jobs chained in a one-at-a-time queue; at most three agents. Internal target: numbers frozen by Sat 28 Nov (gate G3 stays Thu 3 Dec as the deadline), which moves the report, video and pitch work forward by about five days; T10's environment and T09's number fill start before the freeze on results already merged | deadline pressure; the waiting, not the checks, was the cost |
| 26 Nov | **Added from the team lead's strategy PDFs (19 Nov audit, 21 Nov roadmap), "cheap evidence and polish" only:** pooled safety bounds over the four grids not used for design (T05, protocol 14 addendum B); READ_ME_FIRST judge path, docs index, EXTENDED_REPORT consistency, integration contract with JSON Schemas and a file outbox (new task T13); offline demo fallback kit and pitch hygiene (T11); probabilities shown as '>0.999' instead of '1.0' (T02, after the restamp). Not adopted: status-quo baseline, red-team realism family, French cards, three-node collective demo | a read-only check found no task covering them |
| 29 Nov | T14 (demo truth), T15 (disclosures), T16 (policy property tests) added before G3; T18 (re-check fix, protocol 11 addendum E) and T19 (an estimate on every business line) added after T16's findings and the brief check | the console and demo showed and logged version 1 text and routes; T16 found two re-check defects; two bonus-table lines had no estimate |
| 29 Nov | People study (T12) cut; rehearsals move to 5-12 Dec | team-lead decisions: no outside participants before the numbers freeze; congress 14-16 Dec leaves no window after the upload |
| 2 Dec | Report and video moved to the end (team lead). Feature work re-opened, implemented one task at a time by the orchestrator in its own worktree with a full run_all before each merge: T40 live injection in the console (re-opens the cut live mode F-02 as an on-demand replay of an injected simulated event, not real-time data), T41 three-node collective demo, T42 console outbox tickets, T43 wrong-value data rules and a planned-work mask (H2), T44 the drift monitor on the runtime path. No new measured rates: features ship built and tested, the numbers freeze stays as it is | the team lead wants the complete implementation of the project features before the documents |
