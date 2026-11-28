# G3C review record: check_numbers reads comma thousands and the narration

Written for: the team lead and the G3 reviewer. Internal process record, not a deliverable.
Origin: pre-G3 dry run finding M6 (28 Nov). Branch p2/G3C. Reviewer: read-only Haiku `reviewer`.

## Round 1 (61e384c..4c2d419): CHANGES_REQUIRED

| Severity | Where | Finding | Triage |
|---|---|---|---|
| major | shahid/check_numbers.py:52-57 | a string-valued SCENES entry is iterated by character, so its numbers are skipped silently | CONFIRMED, fixed in 490be45 |
| minor | shahid/check_numbers.py:55 | bare AttributeError on a tuple target | CONFIRMED, fixed in 490be45 |
| major | tests/test_numbers.py | failure paths untested | CONFIRMED, tests added in 490be45 |
| major | docs/number_allowlist.yaml | 80000 and 450000 allowed globally | CONFIRMED, made per-file with the proposal's bib keys in 490be45 |
| minor | DOCS | video/scenes/*.py labels unchecked | REJECTED for now: recorded as a known gap in ledger_pending/G3C.md |

## Round 2 (4c2d419..490be45): APPROVE

| Severity | Where | Finding | Triage |
|---|---|---|---|
| minor | shahid/check_numbers.py:62-64 | non-dict or computed SCENES gives an unclear error | CONFIRMED, fixed by the orchestrator in 43c3d38 |
| nit | tests/test_numbers.py | import inside a test | REJECTED: no effect |
| pre-existing major | shahid/check_numbers.py:44 | the commit-hash skip also skipped every plain integer of 7+ digits in every checked document | CONFIRMED, fixed in 43c3d38 (a hex letter is required); one number surfaced, OSTI 1860827, allowlisted as an identifier; test added |

Gates (orchestrator): `VERIFY_FAST=1 run_all.sh G3C` PASS on 4c2d419, 490be45 and 43c3d38; check_numbers
LEVEL 1 8632 numbers, 0 unmatched; LEVEL 4 NEW 0.

**Verdict: APPROVE.** Before merge: the full `run_all.sh G3C`, then rerun check_numbers after T10 merges
(T10 adds narration text that this checker now reads).
