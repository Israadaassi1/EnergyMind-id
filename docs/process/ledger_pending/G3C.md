# G3C pending ledger rows

No new ledger rows proposed. check_numbers now reads comma thousands as one number and checks the SCENES text of video/narration.py.

Allowlist entries added (docs/number_allowlist.yaml): global 80000 and 450000 ([parameter], STEG press counts, proposal refs [1], [2], Phase 1 submitted text); per-file 120000 for video/STORYBOARD.md and video/narration.py ([derived], floor of BUS-06 120486 TND).

Comma numbers seen on phase2 (61e384c), for the orchestrator to recheck after T10 merges:
- video/STORYBOARD.md: 80,000 (lines 65, 69, 176, 391), 450,000 (65, 70, 177, 391), 10,000 (65, matches ledger), 120,000 (215)
- video/narration.py: 80,000, 450,000 (S02Context), 120,000 (S07Impact)
- docs/BUSINESS_CASE.md: 24,400 (matches ledger); proposal/sections/01_introduction.tex: 80,000, 450,000; 11_business.tex: 24,400
If T10 adds "about 53,000" or changes the 0.996 wording, rerun `python -m shahid.check_numbers`; a new unmatched 53000 needs a ledger row or allowlist entry.

Known gap: video/scenes/*.py on-screen labels (for example s02_context.py "450,000") are not in DOCS and so are not checked.

## Follow-up: on-screen scene text (video/scenes/*.py)
check_numbers now reads video/scenes/*.py through `scene_text()`: string literals in the first argument of Text, MarkupText, Tex, MathTex, Paragraph and the helpers T, chip, tag, caption, source (f-string literal parts and concatenations included; docstrings, colours, positions, run_time ignored). Before: 9755 numbers, 24 unmatched (raw source). After: 8664 numbers, 0 unmatched once s02_context.py 80000 and 450000 (per-file [parameter] entries, same STEG press reason) are allowlisted. T10 rewords the 450,000 label; the entry then goes unused and can be dropped.
Not checkable statically (label built from a variable, or a number computed at render time): f-strings with formatted values at s03_idea.py 54-55 (M, R values), s05_results.py 34, 41-42, 51-52, 87, 96 (coverage, rates, axis ticks), s06_governance.py (`pshow`, RULES table rows), s07_impact.py 36-37, 49 (N_SUB, SECONDS, COST), style.py 140, 187-189 (items_card values, PROMISE); labels fed by loops over data: s05 stats_ and baseline names, s06 RULES, s08_work.py cards (build/cards.json). Their literal parts are checked; the values come from constants and result files.
