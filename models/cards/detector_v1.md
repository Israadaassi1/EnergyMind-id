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
