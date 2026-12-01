# G3-delta: review of the additive rows after the numbers freeze (reviewer-gate, Opus, fresh context, read-only)

Written for: the gate reviewer. G3 passed on 29 Nov (`docs/process/reviews/G3.md`); numbers were frozen at `a7da254`.
On 1 Dec the team lead allowed additive, development-only ledger rows until Thu 3 Dec 20:00, with a delta review
(`docs/process/SESSION_LOG.md`, 1 Dec). Everything is SIMULATED. Review the state of `phase2` at the commit the
orchestrator names; change nothing; write `docs/process/reviews/G3delta.md` (the orchestrator commits it).

## Scope: the 14 new rows only
TRD-01..06 (T35), P13-06..09 (T31), EXP-04 (T29), P15-01..03 (T33), and every document sentence that cites them.

## Acceptance (each a command or a file check)
1. No row that existed at the freeze changed or disappeared: compare every ledger row id and text of
   `git show a7da254:docs/CLAIMS_LEDGER.md` with HEAD (expected: 225 unchanged, 0 removed, 14 added, and one
   approved wording correction: P2D-10, commit `949430d`, team lead 1 Dec: "no condition inside the usable band" was
   over-broad; `results/p8/shared.json` has rural3 shared usable at 28 days; the clause now names the H8 window
   (at most 4 days); values and the H8 verdict unchanged). Check that correction against the result file.
2. `python -m shahid.check_numbers` exit 0 (LEVEL 1-3 0 unmatched, LEVEL 4 NEW 0); `python -m shahid.check_tables` exit 0.
3. Each new row's result regenerates by its command identically (stamps ignored): `p14_tables tradeoff`,
   `p13_poisoning tighten`, `p15_explain_quality`; `demo_day all_paths` is covered by the T29 tests (it rewrites
   stamps). Light runs only; report wall time.
4. Protocol order from git: protocol 13 addendum B (`ad3b630`) before `shahid/sharing.py` and `results/p13/tighten.json`;
   protocol 15 (`057dc0b`) before `shahid/p15_explain_quality.py` and `results/p15/explain_quality.json`. T35 is a
   re-tabulation without a protocol: check that it adds no statistic and fills no null.
5. Honesty (I4): every citing sentence says development-only (and CONSTRUCTED for EXP-04); none presents P15 as a
   usefulness or trust measure; none says a poisoner can only push towards abstention; the guard of P13-06..09 is
   said to be designed after the protocol 13 results were seen; P13-09's counts (allowlisted in
   `docs/number_allowlist.yaml`) match `cost_guarded_minus_unguarded`.
6. Harsh-judge read: would a juror who reads only the report's sections 05, 06, 07 and 11 be misled by any new number?

## Output
`docs/process/reviews/G3delta.md`: PASS / PASS WITH FIXES / FAIL, each finding with file:line, severity
(blocker, high, low) and the exact fix. At most two pages.
