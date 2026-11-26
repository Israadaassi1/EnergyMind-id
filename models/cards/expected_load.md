# Model card: expected_load

**SIMULATED.** Every statement concerns simulated data (SimBench networks, AC power flow). No utility data,
no Tunisian data, no hardware.

## Expected load of a silent meter (not stored)
Per-meter expected energy: same-slot mean of the last `history_days` of readings, anchored to the last pre-onset reading (`shahid/detect.py`, CP4). It is computed again for every silent group; no fitted file exists.

## Fitted on
Each meter own recent history at decision time. The estimator choice was studied on development training and validation weeks (`python -m shahid.cp4_expected_load`, result `results/cp4_expected_load.json`).

## Status and intended use
Status: frozen v1 method component, refitted at run time. Fit command in `models/MANIFEST.yaml`.

## Limits
Needs history; a meter with little history gives a weak estimate, and the group abstains when the expected energy is too small. Simulated profiles only.
