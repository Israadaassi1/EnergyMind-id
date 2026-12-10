# Model card: detector_v1 (frozen Bayesian likelihood-ratio detector, parameters)

**SIMULATED.** Every statement below concerns simulated data (SimBench networks with an AC power flow).
There is no utility data, no Tunisian data and no hardware.

## What it is
The parameters of the frozen Phase 1 detector (`shahid/detect.py`, method `bayes`), stored in
`results/detector_params.json`: the fitted noise model of the transformer-meter gap (`gap_const`,
`gap_sd`, lead-time autocorrelation `rho_by_lead` and spread multipliers `sigma_mult_by_lead`), the
Student-t degrees of freedom `t_df`, the prior of a communication failure `prior_comms`, and the
decision thresholds per method (for `bayes`: `abstain_band` and `min_expected_kwh`). It is a small JSON
file, not a trained network: there are no weights and nothing is learned at run time.

## Fitted on
Fault-free simulated days of the development networks only (stamp command
`python -m shahid.cp5_compare`; the stamp inside the file records the commit and config hash). The
held-out and later "never used" networks were not used to fit or select these parameters (protocols in
`docs/process/protocols/`).

Not every parameter in the file is fitted:
- **Set by hand, not fitted:** `t_df` (the Student-t degrees of freedom) and `prior_comms` (the prior of a
  communication failure) are defaults written in `shahid/detect.py` (`DEFAULTS`) and stored unchanged; neither
  the fit nor the CP5 selection changes them.
- **A normal quantile under a Student-t likelihood:** each spread multiplier in `sigma_mult_by_lead` is the
  one-sigma quantile of a normal distribution taken over the absolute standardised errors
  (`shahid/detect.py:246`), while the likelihood that uses it is a Student-t.
- **`gap_acf1` uses more than the training weeks:** the lag-1 autocorrelation of the gap is computed over every
  fault-free row from the first training row on (`shahid/detect.py:212-220`: the pair mask drops only the rows
  before it), so it also draws on the validation and test weeks of the same fault-free data, unlike `gap_sd`,
  which uses training rows only. A read-only re-fit on training rows only gives a slightly different value; no
  ledger row records the difference, so no number is quoted.

All three are frozen quirks of v1, kept as they are (`docs/LIMITATIONS.md` item 33).

**Refit without overwriting (audit I-06).** The fit command above rewrites this file and re-selects the thresholds.
`python -m shahid.refit_check` reruns only its fit (the same baseline world and training rows, through
`shahid.detect.fit`) into `results/local/refit/`, compares the result with the `fitted` block of this file, and exits
0 when they agree: exactly on the reference laptop, to a relative tolerance on another machine. It refuses to
write under `results/` outside `results/local/`. It does not re-select the thresholds, and agreement on the hand-set
values shows only that they are stored, not that they were fitted. On the reference laptop the refit at `phase2`
(3 Dec 2026) equals the stored values exactly (SIMULATED). That run is recorded in
`docs/process/verification_log.jsonl` (task T46), not as a result file: its output stays in the untracked
`results/local/refit/`, so rerun the command to see it.

## Status and intended use
Status: frozen v1 (shipped).

Given a silent group, the expected energy M and the unexplained energy R, return P(communication
failure) and either decide (outage or communication failure) or abstain and pass the case to a person.
Used by the demo, the replay console and the evaluation scripts. It never dispatches a crew or
disconnects a customer; every dispatch is a human decision (`configs/escalation.yaml`).

## Limits
- Needs an energy meter at the transformer; without one it cannot decide.
- Known flaw, kept in the record: with unequal Student-t spreads the ratio favours the communication
  failure far in the tails, and the shipped method has no "neither hypothesis fits" guard
  (a Phase 2 audit finding). A guarded version is development work, not this file.
- Fitted on simulated, not real, noise: the spreads are assumptions about a real feeder, not measurements.
- Frozen: do not edit it. A change is a new artefact with its own protocol and a "Changes since Phase 1"
  entry.
