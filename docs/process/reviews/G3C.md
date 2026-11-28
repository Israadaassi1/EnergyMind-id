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

## Follow-up: on-screen text of video/scenes (28 Nov)

| Round | Finding | Triage |
|---|---|---|
| 3 (43c3d38..1690636) | call-site extraction missed RULES rows, FAIL labels, ITEMS, pshow, tick labels | CONFIRMED: switched to every str constant except docstrings (69f4dba, e3c5000) |
| 4 (1690636..e3c5000), APPROVE | 20, 0.95, 40 matched unrelated ledger numbers (coincidental) | CONFIRMED: per-file allowlist citing configs/escalation.yaml (a4d845c) |
| 4 | on-screen R3 row said "ticket" only | CONFIRMED: fixed in T10 (6195619), "provisional ticket, re-checked" |
| 4 | stale known-gap note; no later-body-string test; long line | CONFIRMED, fixed in a4d845c |
| 4 | dead "reported first phase" test disjunct | REJECTED: it becomes live when T10 merges |

Gates: `VERIFY_FAST=1 run_all.sh G3C` PASS on a4d845c; tests/test_numbers.py 20 passed; check_numbers 8677
numbers, 0 unmatched.

**Verdict: APPROVE.** Before merge: the full `run_all.sh G3C`, then rerun check_numbers after T10 merges
(T10 adds narration text that this checker now reads).
