# Model card: classifier_comparison

**SIMULATED.** Every statement concerns simulated data (SimBench networks, AC power flow). No utility data,
no Tunisian data, no hardware.

## Classifier comparison models (not stored)
Gradient-boosting and related classifiers of the post-hoc classifier study (`shahid/classifier_study.py`). They are trained inside the run; only metrics and predictions (`results/studies/classifier_comparison/summary.json`, `test_predictions.parquet`) are stored.

## Fitted on
Training weeks of the development families; selection on validation weeks; test once. Needs `requirements-dev.txt`.

## Status and intended use
Status: study (post-hoc), not shipped; labelled NOT PRE-SPECIFIED in its summary.

## Limits
Never used by the console or the detector. Results on simulated data cannot be read as field performance.
