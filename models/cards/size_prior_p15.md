# Model card: size_prior_p15

**SIMULATED.** Every statement concerns simulated data (SimBench networks, AC power flow). No utility data,
no Tunisian data, no hardware.

## Size-bin prior and logistic regression, P1.5 (split variant)
Same structure as `size_prior_p1` (`results/p1/p15_params.json`), fitted with the split variant of protocol 01 (`python -m shahid.p1_prior --split`).

## Fitted on
Development training split only, as stated in protocol 01 and the stamp in the file.

## Status and intended use
Status: study, not shipped.

## Limits
As `size_prior_p1`. The two files differ in fitted values; neither replaces the frozen detector.
