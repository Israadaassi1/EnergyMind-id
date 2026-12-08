# Skill routing — SHAHID / EnergyMind
Invoke by name; do not re-litigate mid-run. If routing is wrong, fix this table in
the same commit. CLAUDE.md wins over this file.
Every result a skill touches is SIMULATED on SimBench (CLAUDE.md I4).

| Situation | Skill |
|---|---|
| Reviewing a diff or hot path before merge (mandatory) | /engineering:code-review |
| A scenario crashes or returns wrong output | /engineering:debug |
| Deciding what a new feature must be tested on | /engineering:testing-strategy |
| Structural choice with real alternatives | /engineering:architecture |
| Judge-facing README and reproduction steps (Phase 4) | /engineering:documentation |
| Checking metrics before they reach the pitch | /data:validate-data |
| Any chart or figure for the report | dataviz |
| Reading the brief and proposal PDFs | anthropic-skills:pdf |

Out of scope this window: roadmap, sprint planning, competitive brief, user
research. They do not move the Phase 2 score.

## Checked against this repository (8 Dec 2026)
- All eight skill names above exist in the session's skill list (checked 8 Dec).
- A skill guides the work; it never replaces the verify gate in CLAUDE.md (`scripts/verify/run_all.sh`,
  the scenario suite, the fresh-clone check). Skill output is advice until a gate command exits 0.
- "A scenario returns wrong output" means it differs from its committed replay, not that a verdict is
  wrong: `feeder_outage` (a confident wrong verdict) and `both_at_once` (the outage is missed) are
  documented failures that must stay reproducible (CLAUDE.md, invariant 3).
- dataviz decides how a figure looks; the figure itself is still produced by its stamped command
  (`python -m shahid.figures` and the study modules, I7), never drawn by hand.
- /data:validate-data checks a metric against its `docs/CLAIMS_LEDGER.md` row and the results file the row
  cites; `python -m shahid.check_numbers` stays the gate (I2).
- The PDFs: the submitted Phase 1 proposal is the repository copy `SHAHID_Phase1_Proposal.pdf` (10 pages).
  The brief, the 13 Oct draft `PROPOSAL.pdf` (not a commitment) and `SHAHID_Engineering_Handbook_v1.pdf`
  are kept outside the repository by the team lead; cite them by file name and page.
- oh-my-claudecode skills that persist, commit, push or loop stay forbidden (CLAUDE.md, Plugin section).
