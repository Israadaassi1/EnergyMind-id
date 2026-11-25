# Model card: isolation_forest_baseline

**SIMULATED.** Every statement concerns simulated data (SimBench networks, AC power flow). No utility data,
no Tunisian data, no hardware.

## Isolation Forest baseline (not stored)
An Isolation Forest on observed-only features of a silent group, refitted for each grid on fault-free training weeks (`python -m shahid.iforest`); only its evaluation summary `results/iforest.json` is stored, with the chosen quantile.

## Fitted on
Fault-free training weeks of each grid; the quantile was chosen on validation weeks only.

## Status and intended use
Status: study baseline, added after the held-out test, not shipped. Its result is reported with that caveat.

## Limits
A comparison baseline, not an operating method. Simulated data only.
