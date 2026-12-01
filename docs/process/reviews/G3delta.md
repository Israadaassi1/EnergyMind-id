# G3-delta review: `phase2` at 7c5d133 (reviewer-gate, Opus, fresh context, 1 Dec 2026)

Recorded by the orchestrator from the reviewer's final answer (the reviewer is read-only). Brief:
`docs/process/briefs/G3delta.md`. Everything reviewed is SIMULATED.

**Verdict: PASS WITH FIXES.** No blocker. All 14 new rows reproduce, every pre-freeze row is intact, protocol order
holds. Two high findings and one group of lows, all documents or ledger edits on open rows, due before Thu 3 Dec 20:00.

## Acceptance results
1. **Ledger diff `a7da254` -> HEAD** (row id and full row text): 226 active rows at the freeze; 225 unchanged, 1 changed
   (P2D-10, the approved correction `949430d`), 0 removed, 14 added (EXP-04, P13-06..09, P15-01..03, TRD-01..06), 240
   active; the 28 appendix cell-stamp rows unchanged. The P2D-10 correction checked against `results/p8/shared.json`
   `h8.by_grid`: at d = 1, 2, 4, 7 every `*_usable` flag is False on both grids; at 28 days rural3 `shared_usable`
   True and `local_usable` False, `days_to_usable.shared` 28; H8 "supported"; protocol 08 line 35 sets the H8 window
   at d <= 4. The new wording is exact.
2. **`check_numbers` exit 0**: L1 9148 numbers, 0 unmatched; L2 2149, 0; L3 1092, 0 violations; L4 ledger 17 found +
   15 in baseline, stamps 19 + 16, NEW 0. **`check_tables` exit 0**: 23 tables, 482 numbers, 0 unmatched.
3. **Regeneration** in a `git archive HEAD` copy, main venv, SHAHID_WORKERS=2, JSON compared with `stamp` removed:
   `p14_tables tradeoff` exit 0, 3.0 s, identical; `p13_poisoning tighten` exit 0, 6.9 s, identical
   (`unguarded_equals_poisoning_json` true); `p15_explain_quality` exit 0, 3.3 s, identical. Config hashes in the
   stamps match too; only stamp `commit` and `date` differ. EXP-04: final route counts recomputed from the stored
   `all_paths` day (`ui.state.case` at the end of the day) equal the ledger, 13 re-check entries; findings H5 m019,
   H4 m101.
4. **Order**: protocol 13 addendum B `ad3b630` (04:17:01) before `shahid/sharing.py` `6edcfa7` (04:19:11) before
   `tighten.json` `1998409` (04:20:14), stamp clean at 6edcfa7. Protocol 15 `057dc0b` (06:49:31) before code `6be3fb5`
   (06:53:49), fix `bfa9cae` (07:01:36; lists rules added after registration, changes no measure), result `0034046`
   (11:06:30); each pair in ancestor order. Addendum B to code is 130 s: commit order is the only evidence, and it
   holds. T35: both curves of both families equal `p11/policy_eval.json` exactly; only an `is_default` flag is added.
5. **Honesty**: P13-09 counts (48, 43, 4, at most 0.0001) match `cost_guarded_minus_unguarded`; the guard never raises
   fault-free outage verdicts or the fault-free harmful flip rate; P13-07, P13-08 sub-claims check out. No document
   says a poisoner can only push towards abstention (`SHARING_PROTOCOL.md:96` says "can still").

## Findings
- **H1 (high, documents/ledger): sentences that cite the new rows without "development-only", or without "post-hoc"
  for the guard** (the same issue as G3's H1): `pitch/qa.md:51` (spoken to jurors: "...Refusing any value that narrows
  our intervals (a guard designed after that result, development data only), no rule broke up to 3 of the five tested
  attacks, at the cost of more abstentions; it does not guarantee fewer outage verdicts."); `READ_ME_FIRST.md:72`;
  `docs/BRIEF_COVERAGE.md:38,66`, `docs/LIMITATIONS.md:128`, `results/README.md:37` (P15 development-only);
  `docs/LIMITATIONS.md:28` (P13-06 to P13-09 development-only, post-hoc); `report/sections/09_results.tex:137`;
  ledger P13-07..09 tags as P13-06 ("[..., SIMULATED, development data, post-hoc]").
- **H2 (high, report): the trade-off table shows profile v1_2's load as the default while the report presents v1_2m
  as the product.** `05_escalation.tex:82`, row "8 h (default)": 5.3525 (cp5), 5.4385 (rural2) are v1_2; v1_2m gives
  5.3251 and 5.3320 on the same events (`policy_eval.json` `load.v1_2m.human_items.per_day`); P11-16's equality holds
  on fault-free years only. Fix: caption "Curves are stored for profile v1_2 only; the product profile v1_2m differs
  only in rule E2 and was not re-tabulated."
- **L1 (wording)**: `06_collective.tex:76`, `SHARING_PROTOCOL.md:92` "under any attack" -> "under any of the five
  tested attacks"; `06_collective.tex:77`, `SHARING_PROTOCOL.md:93` "stayed at the local-only 0.00042" holds at f = 2
  and 3 only: add "at f = 2 and 3"; `11_limitations.tex:38` heading -> "No aggregation rule alone resists a coordinated
  half."; `pitch/deck.md:146-148` and `pitch/slides/deck.tex:183-195` (no guard row) to be aligned, spoken line
  "Without the guard we claim no robustness at half the peers; the guard is development-only and post hoc."
- **L2 (report 07, P15)**: `07_explanation.tex:31-35` gives only the all-logs values; protocol 15 registers a
  replays-only summary, and `showcase` is constructed too: add "(30 decided verdicts; 0.8261 without the constructed
  all-paths day; the showcase day is also constructed)".
- **L3 (ledger provenance)**: config hashes at `CLAIMS_LEDGER.md:179-185` do not match the stamps: P13-06..09 ->
  `8a6062f84f48`, P15-01..03 -> `f62f67a82e9b`. Out of scope: 27 pre-freeze rows also differ (P13-01..05, EXP-01/02,
  P2C-06, BUS-01..07, BIZ-01..12, of which BIZ-08..12 are `000000000000`): a G4 item (frozen rows).
- **L4 (status and records)**: `docs/PHASE2_STATUS.md:12` -> "225 unchanged, P2D-10 wording corrected (team lead,
  1 Dec)"; `docs/process/findings/15_shared_learning.md:11` dated erratum (rural3 shared usable at 28 days); a
  SESSION_LOG line for the P2D-10 approval.
- **L5 (tests and labels)**: `tests/test_ui_scenarios.py:329-335` checks the route set, not the EXP-04 counts: add a
  count assertion; `ui/README.md:39`, `pitch/demo_script.md:22` "every route" -> "every route the simulator can produce
  on this day"; EXP-04 tag "development-only" optional ("never evidence" covers it).
- **Verified, no finding**: labels read only on the evaluation side (`shahid/sharing.py` reads no truth;
  `p15_explain_quality.py:258-259` refuses `*_eval.json`; checked by hand since `tests/test_no_leak.py` covers the
  detector only). I5: the guard changes parameters only; P15 and the all-paths day dispatch nothing; H5 goes to the
  investigator with an empty `automatic`.

## Scores and promises
Not re-scored (delta review); the G3 provisional scores stand. Promise 5 (shared learning) still "H13 not supported",
now with a post-hoc, development-only guard. Promise 2 (people study) still cut; P15 is a property of the texts.

## Housekeeping noted
The reviewer changed nothing. `phase2` moved to `0898066` during the review (T37 brief only). The uncommitted
`docs/ACTION_CATALOGUE.md` edit it saw was the orchestrator's pending T37 follow-up. Temporary clone
`%TEMP%\g3delta_clone` can be deleted.
