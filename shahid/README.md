# `shahid/`: the code, module by module

Everything here runs on SIMULATED data (SimBench networks, AC power flow). Each module starts with a docstring that
states what it does, its origin and its status; this page is the map. Run any module from the repository root with
`python -m shahid.<module>`.

## Where to start reading

If you read three files, read these:

1. [`detect.py`](detect.py): the frozen detector. For each silent meter group it weighs the unexplained energy at the
   transformer against the group's expected use, under two Student-t hypotheses, and returns OUTAGE, COMMS_FAILURE
   or UNCERTAIN. Its fitted parameters are `results/detector_params.json` ([models/MANIFEST.yaml](../models/MANIFEST.yaml)).
2. [`policy.py`](policy.py): escalation policy v1.2. It routes the frozen verdict and never changes it: who acts, when
   a communication-failure verdict is re-checked, and when a case goes to a person. The authority table is
   [configs/escalation.yaml](../configs/escalation.yaml).
3. [`explain.py`](explain.py): the verdict record, the template explanation (no generated text) and the
   hash-chained decision log with its head anchor.

## The pipeline, in order

| Step | Module | What it does |
|---|---|---|
| Truth | [`world.py`](world.py), [`grid.py`](grid.py) | per-customer load diversity, power-flow time series and topology of the SimBench grid |
| Events | [`scenario.py`](scenario.py), [`episodes.py`](episodes.py), [`inject.py`](inject.py) | outages and communication failures (and meter-side faults) placed into the simulated truth |
| Observation | [`observe.py`](observe.py) | what a utility head-end would receive: meter error and quantisation, random loss, delays, and when each stored reading arrives |
| Detection | [`detect.py`](detect.py) | the frozen version 1 detector (above) |
| Witness check | [`witness.py`](witness.py) | is the transformer meter fit to serve as the witness of this group? |
| Routing | [`policy.py`](policy.py) | escalation policy v1.2 (above) |
| Record and log | [`explain.py`](explain.py) | template explanation and hash-chained log (above) |
| Hand-off | [`outbox.py`](outbox.py), [`hooks/`](hooks/), [`runtime_hooks.py`](runtime_hooks.py) | one JSON ticket per routed item (`schemas/ticket.schema.json`); runtime hooks for reading-consistency and drift flags |
| Labels | [`evaluate.py`](evaluate.py) | episode-level scoring; reads labels on the evaluation side only (never imported by the detector, `tests/test_no_leak.py`) |

[`smoke.py`](smoke.py) runs the whole path once: simulate, observe, detect, compare with the truth.
[`run.py`](run.py) runs the same pipeline on your own files (`python -m shahid.run`): it checks them against the
input contract, drops and reports unknown meters and timestamps (the guard of [docs/INTEGRATION.md](../docs/INTEGRATION.md)),
then writes verdicts, the hash-chained log and outbox tickets per day.

## What a visitor runs

| Module | What it does |
|---|---|
| [`demo.py`](demo.py) | the quick demonstration: three typical cases and one documented failure |
| [`demo_day.py`](demo_day.py), [`demo_eval.py`](demo_eval.py) | replay one simulated day through the frozen pipeline for the console (`results/demo/`), and its simulation outcomes |
| [`live.py`](live.py) | the console's live injection: a simulated day recomputed with an event the presenter picks |
| [`web_demo.py`](web_demo.py) | the offline web demo `web/shahid_demo.html`, built from the committed replays and a precomputed event library |
| [`collective.py`](collective.py), [`bulletin.py`](bulletin.py), [`sharing.py`](sharing.py), [`signatures.py`](signatures.py) | shared learning between three simulated nodes: signed bulletins, a coordinator, tighten-only acceptance |
| [`business_model.py`](business_model.py) | the business case: operator workload, avoided false outage verdicts, compute and storage sizing |

The operator console itself is in [`ui/`](../ui/README.md).

## The studies behind the numbers

Each study writes stamped files to `results/`; every number the documents quote traces to one of them through the
[claims ledger](../docs/CLAIMS_LEDGER.md). Protocols are in [docs/process/protocols/](../docs/process/protocols/).

| Phase 1 checkpoints | Phase 2 protocols |
|---|---|
| `cp1_*` grid facts and load diversity | `p1_prior`, `p2_*`, `p2cache`, `p2eval`, `p5_split`: method variants on development data, and the confirmatory batch on the two untouched grids (`p2_confirm`, run once) |
| `cp3_checks`, `cp4_expected_load`, `cp5_gap`, `cp5_compare`: expected load, the fault-free balance gap, detector comparison and threshold choice | `p3_single_meter`, `p12_meter_health`: faults inside meters that still report |
| `cp6_sweep`, `cp6_summary`: detectability and robustness sweeps | `p7_reliability`: reliability of the evidence strength (`p7_people`, the people study, was cut and not run) |
| `cp7_heldout`: the held-out evaluation, run once | `p8_shared`, `p13_poisoning`: shared learning and poisoned shared parameters |
| `cp8_single_meter`, `cp10*`, `cp11*`, `cp12`, `records`: single-meter faults and post-hoc analyses of the frozen method | `p11_policy`, `p14_tables`, `p15_explain_quality`: the escalation policy, consolidated tables, explanation quality |

Baselines and comparisons: [`baselines.py`](baselines.py), [`iforest.py`](iforest.py),
[`classifier_study.py`](classifier_study.py); [`detect_v2.py`](detect_v2.py) is a separate registered method, not
the one that runs.

## Integrity tooling

| Module | What it guarantees |
|---|---|
| [`check_numbers.py`](check_numbers.py), [`check_tables.py`](check_tables.py) | every number in the judge-facing documents matches the claims ledger |
| [`stamp.py`](stamp.py), [`commits.py`](commits.py), [`ledger_commits.py`](ledger_commits.py) | every result file carries its commit, config hash and date, and every cited commit exists |
| [`models.py`](models.py), [`refit_check.py`](refit_check.py) | the frozen fitted artefacts match their hashes and can be refitted read-only |
| [`reproduce.py`](reproduce.py), [`verify_repro.py`](verify_repro.py), [`restamp.py`](restamp.py) | one command regenerates every result; the regenerated files are compared with the committed ones |
| [`leak_audit.py`](leak_audit.py), [`audit.py`](audit.py), [`audit_faults.py`](audit_faults.py), [`checker_limits.py`](checker_limits.py) | audits: no label leakage, each scenario changes what it claims, how permissive the number checker is |
| [`figures.py`](figures.py), [`make_docs.py`](make_docs.py), [`report_numbers.py`](report_numbers.py) | figures and `docs/RESULTS.md` regenerated from result files, never typed |
