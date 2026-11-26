# Model card: size_prior_p1

**SIMULATED.** Every statement concerns simulated data (SimBench networks, AC power flow). No utility data,
no Tunisian data, no hardware.

## Size-bin prior and logistic regression, P1 (all development data)
`results/p1/p1_params.json`: a prior of communication failure per silent-group size bin (`prior_by_size_bin`) and logistic-regression coefficients with intercept (`lr`), from protocol 01.

## Fitted on
Development grids only, as stated in protocol 01 (`docs/process/protocols/01_p1_size_prior.md`) and the stamp in the file.

## Status and intended use
Status: study, not shipped; the shipped detector uses a single prior. Kept so the size-prior study can be reproduced and audited.

## Limits
Evaluated on spent or development data only; any claim needs a new protocol. Small bins give noisy priors.
