# The pitcher's guide

Written for: the team. Internal; `scripts/export_submission.sh` leaves `docs/process/` out of the judge export.

[SHAHID_Pitcher_Guide.pdf](SHAHID_Pitcher_Guide.pdf) is a self-contained guide for a team member who joins only to
pitch. After one reading they should be able to give the 5-minute talk and the 3-minute demo, answer the judges'
questions and defend the design choices. Every result in it is SIMULATED on SimBench networks.

It was written at branch `phase2` commit `1171340` (6 December 2026) and updated for the submission tag `submission-2026-12-10` (10 December 2026): the withdrawn numbers (DECISIONS W9), the no-verdict windows, the live-injection limits and the submitted video. Only what is built today is in the body. Designs
that are not built get one labelled line each.

## Defence drill

[SHAHID_Defence_QA.md](SHAHID_Defence_QA.md) ([PDF](SHAHID_Defence_QA.pdf)) is for practising hostile questions: 20
dangerous ones with follow-ups and traps, the others by topic, a rapid-fire round, a score sheet and the points the
team lead must settle. Written 12 Dec 2026 to fit both final packages, `final-submission` (`a33f132`) and the judge
export built from `zeineb` (`ae3bfb9`); it says where they differ. The PAPER rows are in those branches' ledgers. On `phase2` the same study has its own rows since 12 Dec: PAPER-05 is P17-01, 06 is P17-02, 07 is P17-04, 03 is P17-05, 04 is P17-06, 08 is P17-07. The report on `phase2` no longer makes the statements of its part 6, points 2, 3, 4, 6 and 8. To check its numbers with both ledgers:

```
git show origin/final-submission:docs/CLAIMS_LEDGER.md > <scratch>/final_ledger.md
python -m shahid.check_numbers --doc docs/process/onboarding/SHAHID_Defence_QA.md --ledger <scratch>/final_ledger.md
```

The checker reports one unmatched number, the year of the data-protection law. Three more, costs rounded to thousands
of dinars (BIZ-07, BIZ-12), match only by accident, because the checker also reads the result file that D1 names; they
were checked by hand. The PDF is the
Markdown printed from a browser; print it again after an edit.

## Contents

| Part | File | What it holds |
|---|---|---|
| Front matter | `SHAHID_Pitcher_Guide.tex` | preamble, title page, contents, list of figures |
| 0-2 | `sections/s00_howto.tex` to `s02_problem.tex` | how to read it; one sentence and the 60-second and 3-minute versions; the problem |
| 3-4 | `s03_goals.tex`, `s04_trace.tex` | the four goals; the traceability table, requirement by requirement |
| 5-7 | `s05_arch.tex`, `s06_components.tex`, `s07_phases.tex` | architecture and data flow; one card per component; Phase 1 against Phase 2 |
| 8-9 | `s08_why.tex`, `s09_register.tex` | why this approach; the register of technical choices |
| 10 | `s10_edge.tex` | the edge-case table and decision tree; known limits |
| 11 | `s11_results.tex` | results, each with its ledger row and result file |
| 12 | `s12_pitch.tex` | slide-by-slide outline, demo beats, 25 Q&A, glossary |
| A, B | `sA_gaps.tex`, `sB_sources.tex` | gaps and items to confirm; sources and how the numbers were checked |
| Figures | `figs/fig01_pipeline.tex` to `fig10_evolution.tex` | ten TikZ diagrams; reused result figures are read from `results/figs/` and `docs/figures/` |

## Build

From this folder, run `pdflatex SHAHID_Pitcher_Guide.tex` twice: the second pass fills in the contents and the
cross-references. The tcolorbox `skins` and `breakable` libraries are not used, because this machine lacks
`tikzfill` and `pdfcol`, so a callout box cannot break across pages.

## How the numbers were checked

Every number is followed by its claims-ledger ID (`docs/CLAIMS_LEDGER.md`). The guide is outside the default scope of
`check_numbers`, so each file was checked on its own from the repository root:

```
python -m shahid.check_numbers --doc docs/process/onboarding/sections/<file>.tex
python -m shahid.check_numbers --doc docs/process/onboarding/SHAHID_Pitcher_Guide.tex
```

All 15 section files and the main file give 0 unmatched. The few numbers that are not results (sourced Tunisia facts
in section 2 and the commit id) have per-file entries in `docs/number_allowlist.yaml`. For the figures, TikZ
coordinates were stripped before checking, and every number in the visible text matched.

The checker matches against the whole ledger and is weak for two-decimal rates (ledger CHK-01). So a second, stricter
check was run (a scratch script, not in the repository). Every number written before a `\lid{ID}` was matched against
the rows of that ID only: exact, or rounded to the decimals written. Each miss was reviewed by hand. The check found
three wrong citations, which are corrected. The remaining misses are configuration values (their file is named
nearby), counts and ordinals, and numbers whose row is cited elsewhere in the same table row. When the guide
changes, check each new number against its cited row in the same way.

When a cited number changes, update the guide and rebuild the PDF. Appendix A lists what the sources do not settle.
