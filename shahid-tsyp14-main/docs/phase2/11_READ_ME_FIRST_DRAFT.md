<!-- DRAFT for the Phase 2 submission (F-10). Written 17 November 2026 for the competition jury.
     Before publishing: move to docs/READ_ME_FIRST.md, link it from line 1 of README.md, fill or delete
     every [PHASE 2: ...] marker, add the page to the DOCS list of shahid/check_numbers.py so its
     numbers are checked, and re-run the checker. Every number below carries its ledger row today. -->

# SHAHID in ten minutes

**Every result in this repository is SIMULATED** on public German benchmark networks (SimBench) with
an AC power flow. There is no utility data, no Tunisian data and no deployed system.

## The question

Smart meters report every 15 minutes. When a group of them under one MV/LV transformer goes silent,
the operator must choose between a repair crew (the customers lost power) and a data technician (only
their messages stopped). The meter data alone cannot tell the two apart. A wrong call either wastes a
truck roll or leaves customers in the dark.

## The idea: the transformer as witness

A meter on the transformer's low-voltage side still counts the energy of customers whose data stopped,
and no longer counts the energy of customers who lost power.

1. Meters that go silent at the same moment form one silent group.
2. Each meter's own history predicts what the group would draw if it still had power: **M**.
3. The transformer reading minus the meters still reporting gives the unexplained energy: **R**.
4. An outage predicts R near zero; a communication failure predicts R near M. A Student-t likelihood
   ratio turns the two into a probability.
5. SHAHID decides only when that probability is outside a narrow band; otherwise it abstains and sends
   the case to a person with the evidence, an explanation and a hash-chained log entry.

There is no black box: the decision rests on two energies in kWh that an operator can check against the
transformer reading. The fitted parameters in `results/detector_params.json` are the model.

## What was measured

Method and thresholds frozen on one network, then each evaluation run once.

| Evaluation (SIMULATED) | Share decided | False outages | Missed outages | Ledger |
|---|---|---|---|---|
| Three evaluations: development test weeks, held-out urban, untouched rural | 0.49–0.72 | 0.00–0.00 | 0.00–0.01 | CP12-T5 |
| Never-used rural network (99 meters) | 0.6705 | 0.0 | 0.0093 | P2C-01, RPT-01 |
| Never-used semi-urban network (41 meters) | 0.5265 | 0.0 | 0.0 | P2C-01, RPT-01 |

The rest goes to a person. Against the alternatives, on identical inputs:

- **Trained classifiers missed more outages** under the same safety limits: 0.089 (logistic
  regression), 0.179–0.196 (gradient boosting) and 0.232–0.250 (neural network) of validation outages,
  against 0.036 for SHAHID (CLF-02).
- **The decisions come from the transformer physics:** replacing the transformer series by a copy
  shifted by seven days drops outage recall from 0.641 to 0.103 (C7-06, results/leak_audit.json).
- **The limit is measured, not hidden:** the right cause is given 90% of the time once the expected
  silent energy is about 6 times its uncertainty (SNR 6.1, 5.2–7.3, CP10-T3). Below that, SHAHID abstains.

## What it may do alone, and what it may not

Crew dispatch and customer contact always need a person (`configs/escalation.yaml`). The only automatic
action is a data-quality ticket for a confident communication verdict. As first written, that rule
closed real outages without a person in 0.9 to 1.8% of cases, and in 24.1% under heavy load-shaped
unmetered energy (CP10-T0); it was made provisional. A meter-count gate that escalates instead of
closing cut human items from 9.7992 to 4.1516 per transformer-day and false outage verdicts from 14.959
to 0.4986 per transformer-year on a never-used network, with no outage closed silently (P2C-04).
[PHASE 2: state here whether the gate and the re-check now run in the live system (F-01).]

## Where it fails (read this before any number)

- **It needs an energy meter at each transformer.** Without one, every energy-balance method answers
  "unsupported" for 0.997 of events (TN-H2). Whether STEG substations have one is not public.
- **It needs quarter-hour readings.** Missed outages are 0.006, 0.036 and 0.245 at 15, 30 and
  60-minute readings (CAD-4).
- **Unmetered energy that follows the load breaks it.** At 5 kW on a transformer averaging about
  44 kW, missed outages reach 0.122 (development grid, [process/AUDIT.md](../process/AUDIT.md)
  Section 10). [PHASE 2: result of version 1.2 (F-03), positive or negative.]
- **Tiny silent groups produce false outage verdicts on fault-free data:** about 40 per
  transformer-year on the held-out grid under the registered table (CP10-T2), which the gate removes.
- **No operator has used the console.** [PHASE 2: result of the registered people study (F-06).]

## Verify it yourself (Python 3.11)

```
pip install -r requirements.lock streamlit==1.65.0
python -m pytest -q                  # every test
python -m shahid.check_numbers       # every document number against the claims ledger
python -m shahid.demo                # outage, communication failure, abstention, one documented failure
streamlit run ui/app.py              # console replay of simulated days
```

A fresh clone reproduced 177 of 178 result files identically (CP11-REPRO2).
[PHASE 2: replace the next sentence once F-13 is done.] In a download without git history,
`check_numbers` passes its content checks and then reports the cited commits as missing.

## Where to look next

| If you have | Open |
|---|---|
| 2 minutes | the explainer video, `docs/media/shahid_explainer.mp4` |
| 5 minutes | the console (`streamlit run ui/app.py`), scenario `feeder_outage_morning` |
| 15 minutes | [RESULTS.md](../RESULTS.md) sections 0 to 3, then [LIMITATIONS.md](../LIMITATIONS.md) |
| an hour | [EXTENDED_REPORT.md](../EXTENDED_REPORT.md) and [CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md) |
