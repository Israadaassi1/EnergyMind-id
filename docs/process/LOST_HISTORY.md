# Lost history: what this repository can and cannot prove

All results are **SIMULATED** (SimBench networks, AC power flow). This note is about provenance only.

## What happened

The original Phase 1 git history is lost. This repository starts with a bulk import of the Phase 1 working
tree on 14 Nov 2026 (commit `98971fc`, 530 files). Everything before it, including the commits that the
result stamps and the claims ledger cite, is gone. Phase 0 (`docs/process/phase0/0.1.md`) found:

- 44 ledger commits and 45 stamp commits cited but missing from git (none resolves);
- the branches `cadence-study` and `tunisia-study`, cited by 23 ledger rows, exist nowhere, and so do
  `shahid/cadence.py` and `shahid/tunisia.py`;
- the commit of the submitted proposal is recorded nowhere.

The Phase 1 result files, the code and the dataset are intact and identical to the import.

## What this means

- **The Phase 1 run order cannot be proven from git.** The submitted proposal's contribution 5 says
  protocols were "committed before each confirmatory run". The protocols carry a registration date and the
  result stamps carry a clock time, and they are consistent with that order, but the clock is written by
  the same code and cannot be verified. The claim is therefore **unproven, not disproven**. Phase 2
  protocols are committed before their runs in this repository, and `scripts/verify/v4_protocol_order.py`
  checks that order from git.
- **The ledger's commit column is unverifiable for those rows.** The numbers themselves are still checked
  against the result files they cite (`check_numbers`, levels 1 to 3).
- **Rows that cannot be regenerated.** The code of the cadence and Tunisia studies is absent, so their
  result files can be read but not rerun. Files in this class: `results/studies/reporting_interval/mechanisms.json`,
  `results/studies/reporting_interval/posthoc.json` (both also lack a top-level stamp and are left as
  they are), `results/studies/reporting_interval/summary.json`, `results/tunisia/tn_eval.json` and
  `results/tunisia/tn_safe_gate.json`.
  `docs/studies/reporting_interval/PROVENANCE.md` records what is known about the cadence runs (file
  times and hashes, not proof).

## How the checks handle it

- `python -m shahid.check_numbers` LEVEL 4 compares the missing cited commits with the committed baseline
  `scripts/verify/level4_baseline.txt` (the set of hashes that were already missing when the history was
  lost). It exits 0 only if every missing commit is listed there. A commit that is cited and missing, but
  not in the baseline, still fails, so a new unresolvable citation cannot slip in. The baseline is never
  edited to make a check pass.
- Commits created from now on are in git and must resolve.
- Open question for the team lead: if the original repository or a clone turns up, the baseline shrinks and
  the Phase 1 order becomes checkable; otherwise the report states the limitation plainly.
