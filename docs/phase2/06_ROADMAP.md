# Phase 2 roadmap, back-planned from 12 December 2026

**Status.** Plan, not a record. Dates are calendar dates in 2026. The Phase 2 submission deadline is
12 December (brief, page 3); the congress runs 21 to 23 December with the technical-challenge
pitching on day 2 and the finals on day 3 (IEEE vTools event listing, read 14 November 2026;
confirm with the organisers, Q-02 in [07_RISKS_AND_OPEN_QUESTIONS.md](07_RISKS_AND_OPEN_QUESTIONS.md)).
The audit was written on 14 and 15 November, so the build window is four weeks. Feature identifiers
refer to [05_FEATURE_PROPOSALS.md](05_FEATURE_PROPOSALS.md). Effort figures are person-hour
ESTIMATES under the capacity assumption stated there (about 160 person-hours in total); the team must
replace that assumption with its real numbers on day 1.

## 1. Fixed points

| Date | Milestone | Why fixed |
|---|---|---|
| Mon 16 Nov | Plan accepted; capacity known; roles assigned; questions sent to organisers and STEG | everything downstream depends on the answers and the hours |
| Fri 21 Nov | Protocols for F-03, F-04 and F-11 committed; hardware decision (F-12 go or no-go) | protocols must precede runs; parts lead time |
| Fri 4 Dec | **Code freeze.** No method, policy or simulator change after this date | the video, report and ledger rows need stable code; the reproduction run needs a night |
| Mon 7 Dec | Full test suite, both checkers and `verify_repro --long` green on a fresh clone | one week of margin for a failed reproduction |
| Thu 10 Dec | Internal submission: report, repository tag, video, deck | two days of margin |
| Fri 11 Dec | Submit | one day before the deadline; never submit on the deadline day |
| Sat 12 Dec | Deadline | — |
| 13 to 20 Dec | Three rehearsals; fallback recording; demo laptop frozen | presentation points |
| 21 to 23 Dec | Congress | — |

## 2. Week by week

### Week 1: 16 to 22 November. Foundations, decisions, protocols

| Item | Owner role | Hours | Output |
|---|---|---|---|
| Confirm team size, hours, IEEE memberships (PES, IES, YP); send Q-01 to Q-04 to the organisers | lead | 2 | answers recorded in this folder |
| Send the STEG letter (six questions plus loss share and single-phase share) through the PES chapter | lead | 2 | dated letter in `docs/phase2/` |
| Repository layout: move the project to the root of the submission repository (C-06); decide whether to push the original Phase 1 history (every cited commit) or re-stamp against the new one (C-05) | engineer A | 3 | quickstart works from the GitHub landing page; CI workflow at the root |
| F-13 part 1: `pyproject.toml` with `requires-python`, graceful LEVEL 4 outside git, `python -m shahid.judge` | engineer A | 6 | one command passes on a zip download |
| F-01: policy module with the equality test against `p2eval.policy`; wire into `explain.escalate`; config rule | engineer A | 8 | `calm` day shows the gate |
| Register protocols: F-03 (version 1.2), F-04 (injection classes and monitor), F-11 (cells) | engineer B | 6 | three protocol files committed before any run |
| F-06: recruit at least 8 participants, schedule sessions for week 2 | member C | 2 | names of sessions, no personal data in the repo |
| F-10 part 1: `docs/READ_ME_FIRST.md` draft; test the video build environment end to end on the current source | member D | 6 | a rebuilt 88-second explainer proves the pipeline |
| F-12 decision: parts in hand by 21 November or not | lead | 1 | go or no-go recorded |

End of week 1 check: F-01 demo works; three protocols committed; judge command passes.

### Week 2: 23 to 29 November. The method and the data

| Item | Owner role | Hours | Output |
|---|---|---|---|
| F-03: implement `detect_v12` with the zero-slope equality test; development sweep on semiurb5 (overnight runs 24 and 25 Nov) | engineer B | 14 | selection result on validation weeks; frozen parameters |
| F-04: drift and falsification injectors with documentation; fault-free false-alarm run of the meter-health monitor | engineer A | 12 | two new classes in `anomaly_generation.md`; a measured false-alarm rate |
| F-02 part 1: incremental state and the equality test against the batch detector | engineer A or D | 10 | live verdicts equal batch verdicts on the smoke scenario |
| F-06: run the people study; analyse; ledger row; finding 17 | member C | 8 | `results/p7/people_study.json`, P7B-01 |
| F-09: one sourced price per cost line; crew-hour value model | member C | 6 | `configs/business.yaml` filled; business table regenerated |
| F-13 part 2: port `shahid.tunisia`, `shahid.deploy`, `shahid.cadence` to `main` with their tests | engineer D | 6 | TN-* and CAD-* reproducible from `main` |

End of week 2 check: version 1.2 frozen or declared infeasible; people study done; live mode equality test green.

### Week 3: 30 November to 6 December. The prototype and the nodes

| Item | Owner role | Hours | Output |
|---|---|---|---|
| F-03: confirmatory run, once, on rural2 and semiurb4 with load-shaped unmetered 2, 5, 7% (overnight 30 Nov and 1 Dec); ledger rows; finding | engineer B | 10 | the chart of missed-outage rate against unmetered share, version 1 and 1.2 |
| F-02 part 2: event bus, console tail, on-stage injection control | engineer A | 12 | the live demo script runs end to end |
| F-05: sharing protocol document; signed bulletin; coordinator on three cached worlds (coordinator is the first item to cut) | engineer D | 20 | `docs/SHARING_PROTOCOL.md`; two-node demo |
| F-08: signatures and anchors; verify command | engineer D | 6 | full-file rewrite rejected |
| F-07 if time: contrastive sentence; display-only calibrated probability | engineer B | 8 | on the evidence card |
| F-11 if the laptop is free: small-substation family | engineer B | 8 plus a night | one table |
| **Code freeze Friday 4 December, end of day** | all | — | tag `phase2-freeze` |

End of week 3 check: every feature either frozen with its ledger rows or cut and recorded as cut.

### Week 4: 7 to 11 December. Deliverables

| Item | Owner role | Hours | Output |
|---|---|---|---|
| `python -m shahid.verify_repro --long` in a fresh clone overnight 6 to 7 Dec; full test suite; both checkers; `check_numbers --doc` on every new document | engineer A | 4 | green, recorded in the ledger |
| Phase 2 report chapter (what changed, every new row, negative results, cut items) | lead, member C | 12 | `docs/PHASE2_REPORT.md` or the organisers' template |
| Deck (12 slides) from the storyboard; speaker notes | member C | 8 | `docs/pitch/` |
| Video rebuild from source after the freeze; short cut for the pitch | member D | 6 | `video/build/` outputs; explainer in `docs/media/` |
| `READ_ME_FIRST.md` final; README updated; `BRIEF_COVERAGE.md` statuses updated | lead | 4 | entry page |
| Internal submission 10 Dec; fix list; submit 11 Dec | all | 4 | submitted |

### 13 to 20 December: pitch

Three timed rehearsals (one in front of people outside the team), the fallback recording of the live
demo, a frozen demo laptop with the environment and the cached worlds, a printed one-page handout
with the headline table and the three limits.

## 3. Dependency order

```
F-13 (judge command, requires-python)  ->  everything (a judge's first command must pass)
F-01 (policy wired)                    ->  F-02 (live mode shows WATCH states)
                                       ->  F-05 (coordinator uses UNSUPPORTED and the policy)
protocols (week 1)                     ->  F-03, F-04, F-11 runs
F-03 development (week 2)              ->  F-03 confirmatory (week 3, once)
F-13 port of mode C                    ->  F-05 coordinator
F-08 keys                              ->  F-05 bulletin signature
code freeze (4 Dec)                    ->  F-10 video, report, deck
```

## 4. Cut line

If the team is behind at the end of week 2 (29 November), cut in this order and record each cut in
the Phase 2 report as "planned, not built":

1. F-11 (Tunisia sensitivity cells): keep the plan, drop the runs.
2. F-05 coordinator: keep the protocol document and the bulletin; drop the three-transformer demo.
3. F-07: keep for after the competition.
4. F-12: already conditional; it is cut by default.

If the team is behind at the code freeze (4 December), cut further:

5. F-02 live mode: fall back to the replay console with the gate wired (F-01), which is still a
   visible improvement over Phase 1.
6. F-04 meter-health monitor: keep the two injectors and their documentation (brief instruction
   II.2), drop the monitor.

Never cut: F-01, F-06, F-10, F-13. These four cost about 66 hours and carry most of the recoverable
points (Deliverables 10, Presentation 5, the G3 rows and the explanation-quality row).

## 5. Compute plan

The laptop that ran Phase 1 is the bottleneck. Overnight slots: 24 and 25 November (F-03
development), 30 November and 1 December (F-03 confirmatory), 2 December (F-11 if alive), 6 December
(reproduction). Two workers at most, as in protocol 00. If a second laptop exists, F-11 moves to it.
Cached worlds for rural2 and semiurb4 must be found on the Phase 1 machine in week 1; if they are
gone, add about 8 hours of power flow to the first overnight slot.

## 6. Definition of done for the submission

- `python -m shahid.judge` (tests, both checkers, demo) passes on a fresh zip download and on a
  fresh clone.
- Every new number has a ledger row and a stamped result file; `check_numbers --doc` reports zero
  unmatched on every new document.
- Every cut item is listed as cut.
- The report, deck and video show the same headline table, with coverage.
- The banner "SIMULATED DATA — Phase 1/2 prototype, not a deployed system" is still on every screen.
