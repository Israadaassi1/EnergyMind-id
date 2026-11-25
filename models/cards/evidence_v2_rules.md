# Model card: evidence_v2_rules

**SIMULATED.** Every statement concerns simulated data (SimBench networks, AC power flow). No utility data,
no Tunisian data, no hardware.

## Evidence rules and abstain band, detector v2 candidate
`results/p2/v2_params.json`: the evidence rules of the v2 candidate (`rules`: stored evidence, own-meter and onset exclusion, silence and window lengths in minutes) and its abstain band (`frozen.band`), selected by `python -m shahid.p2_v2 select`.

## Fitted on
Development validation data (protocol 02); selection output is in `results/p2/v2_select.json`.

## Status and intended use
Status: development-only. It was registered for the confirmatory batch of protocol 05 and is not the shipped detector. The grids that batch used are spent, so a later change to it is development work only.

## Limits
Not a frozen method. It inherits the known flaw of the likelihood ratio in the tails (see `detector_v1`).
