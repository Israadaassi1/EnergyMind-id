# G3F: the G3 review's documents-only fixes H1 and L3 (worker-writer, Sonnet)

Estimate 1-2 worker-hours. Branch `p2/G3F` from `phase2`; worktree `C:/Study/shahid-wt-G3F`. Documents only; no code,
config or result changes. The review is `docs/process/reviews/G3.md`. Everything is SIMULATED.

1. **H1, provenance of the policy v1.2 numbers after addendum E.** Protocol 11 (addendum E, lines 299-301) makes every
   number of the addendum E rerun development-only, the scenario-1 variants included. In `report/sections/05_escalation.tex`
   (around line 119 and the table) and `report/sections/11_limitations.tex` (around line 31):
   - say that the 25 Nov stage C run was v1_2m's first check on the scenario-1 variants, and that the values now shown
     come from the addendum E rerun and are development-only;
   - do not call the urban6 row "held-out" without saying it was already used (it is the Phase 1 held-out grid, reused);
   - add one sentence on safety and leakage: the fix only moves cases towards a person, 0 real outages are closed
     automatically (P11-19), and the fix was triggered by synthetic property tests, not by grid data.
2. **H1, the re-check rule.** In `report/sections/05_escalation.tex` (around lines 62 and 74-75) describe the addendum E
   rule: a communication case may not close while a meter whose late readings so far are all near zero has fewer than
   two of them; if that is still so at the re-check horizon, the case goes to a person. Name addendum E once.
3. **L3.** `report/sections/09_results.tex` (around line 130) "met on semiurb4 only": add that semiurb4 is a spent grid
   and the value is a development-only rerun.
4. **Ledger tags (proposal only).** In `docs/process/ledger_pending/G3F.md` give the exact new claim text for P11-09,
   P11-20 and P11-21 with "after addendum E, development-only" in the tag; the orchestrator applies it.
5. Keep every number as it is (no number changes); `check_numbers` and `check_tables` exit 0; LaTeX row terminators
   intact (write LaTeX with the Edit tool, not through shell heredocs, which halve backslashes).
Run `VERIFY_FAST=1 bash scripts/verify/run_all.sh G3F`, stop, report in at most 15 lines.
