# Model card: gap_noise_model

**SIMULATED.** Every statement concerns simulated data (SimBench networks, AC power flow). No utility data,
no Tunisian data, no hardware.

## Gap noise model (transformer-meter gap on fault-free days)
`results/cp5_gap.json`, key `fits`: constant, linear and quadratic fits of the gap between the transformer meter and the sum of the customer meters, with residual spread (standard deviation and a robust MAD-based spread). The frozen detector keeps the constant fit (`gap_const`, `gap_sd` in `results/detector_params.json`). A small regression table, not a trained network.

## Fitted on
Fault-free intervals of the development training weeks (stamp command `python -m shahid.cp5_gap`; the stamp in the file gives commit and config hash). No held-out network was used.

## Status and intended use
Status: frozen v1 input (the study output the detector gap values come from). Used to expect a small, constant meter-to-transformer loss when judging the unexplained energy R.

## Limits
Simulated losses only; real feeders have unmetered load and technical losses that are not modelled here. Frozen: change it only through a new artefact with a protocol.
