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
check_numbers reads every video/scenes/*.py through `scene_text()`: EVERY string constant of the module (f-string literal parts included) except module, class and function docstrings. Numbers in code (run_time, positions, colours as numbers) are not strings and are excluded. This covers helpers and literal tables (RULES, FAIL labels, ITEMS, pshow, tick labels). Result: LEVEL 1 checked 8677 numbers, 0 unmatched. The only per-file allowlist entries are s02_context.py 80000 and 450000 ([parameter], STEG press counts). check_numbers does not flag unused allowlist entries, so the 450000 entry stays and goes when T10 rewords the label.
Not checkable statically: values computed at runtime (f-string fields such as `{v:.3f}`, `{N_SUB}`, `{SECONDS:.1f}`, and data read from result files or build/cards.json); their sources are constants and stamped results.
