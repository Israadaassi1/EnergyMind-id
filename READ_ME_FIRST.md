# SHAHID in ten minutes

**Every result here is SIMULATED**: public German benchmark networks (SimBench) and an AC power flow. There is
no utility data, no Tunisian data and no deployed system.

## What it is

When the smart meters under one MV/LV transformer go silent, an operator must choose between a repair crew
(the customers lost power) and a data technician (only their messages stopped). SHAHID reads the energy that
a meter at the transformer still counts: meters that lost power add nothing, meters that only lost their
link still draw their usual load. It decides when that evidence is clear, abstains otherwise, and leaves every
crew dispatch to a person.

## Three prerequisites

1. An independent energy meter on the low-voltage side of each transformer.
2. Readings every 15 minutes.
3. A communication path that eventually delivers the meters' backlog of readings.

## Five commands (Python 3.11, repository root)

```
python -m pip install -r requirements.lock -r requirements-ui.lock
python -m shahid.models verify       # frozen model artefacts match their hashes
python -m shahid.check_numbers       # every document number against the claims ledger, about 1 minute
python -m shahid.demo                # outage, communication failure, abstention, one documented failure
python -m streamlit run ui/app.py --server.headless true --server.address localhost
```

Then, if you have time: `python -m pytest -q` (several minutes), `python -m shahid.verify_repro` (about
7 minutes) and `python -m shahid.reproduce` (the core pipeline: one run took about two hours on four workers, much longer on two; [docs/REPRODUCE.md](docs/REPRODUCE.md)).
In the console, open the scenario `feeder_outage_morning`.

No time to install? Open [web/shahid_demo.html](web/shahid_demo.html) in any browser, offline: the same stored
SIMULATED days, a library of precomputed power cuts and data failures to try, and the decision log to tamper with
([ui/README.md](ui/README.md), section Web demo).

## Where each deliverable lives

| Deliverable | Where |
|---|---|
| Report | [submission/Project_Report.pdf](submission/Project_Report.pdf); source `report/main.tex` (build: `cd report && latexmk -pdf main.tex`); full engineering record [docs/EXTENDED_REPORT.md](docs/EXTENDED_REPORT.md) |
| Repository | this one; map in [README.md](README.md); documents in [docs/README.md](docs/README.md); the judge export is a one-commit copy built by `scripts/export_submission.sh --build` |
| Models | [models/MANIFEST.yaml](models/MANIFEST.yaml) and `models/cards/`; the fitted parameters are `results/detector_params.json` |
| Console | `ui/app.py` ([ui/README.md](ui/README.md)), a replay of simulated days |
| Web demo | [web/shahid_demo.html](web/shahid_demo.html): one offline page, no install; built by `python -m shahid.web_demo build` |
| Video | the demo video of the console (the short cut, Full HD, subtitled), uploaded with the submission and built by `video/build.py --cut short` (its sha256 in [video/README.md](video/README.md)); the explainer `docs/media/shahid_explainer.mp4` |
| Research paper | [submission/Research_Paper.pdf](submission/Research_Paper.pdf) (IEEE format); source `docs/paper/main.tex`; its numbers in ledger rows PAPER-01 to PAPER-12 |
| Pitch | [submission/Presentation.pdf](submission/Presentation.pdf), [PowerPoint](submission/Presentation.pptx) (5-minute deck) |
| Integration | [docs/INTEGRATION.md](docs/INTEGRATION.md), JSON Schemas in `schemas/` |

## Goal coverage

[docs/BRIEF_COVERAGE.md](docs/BRIEF_COVERAGE.md) lists every goal item (A1.1 to A4.6) with the command, console step or
file key that checks it, its ledger rows and a status: BUILT, BUILT-STUDY, PARTIAL, DESIGN-ONLY or CUT; the
table there is the count. Cut: the people study of the explanations. The console view Collective runs three
simulated nodes that exchange signed bulletins through a shared folder (a demonstration, not a measurement).
The console can also inject a simulated outage or communication failure and recompute the day on demand
(Live injection, [ui/README.md](ui/README.md)): a demonstration of the same pipeline, not real-time data. It
accepts only events the frozen detector can decide (at least 30 minutes long, starting by 22:30) and refuses
the others with one sentence.
The all-paths day is constructed: it shows that each path fires, never a rate. All SIMULATED.

## What was measured

Method and thresholds frozen on one network, then each evaluation run once (all SIMULATED).

| Evaluation | Share decided | False outages | Missed outages | Ledger |
|---|---|---|---|---|
| Three evaluations (development test weeks, held-out urban, untouched rural) | 0.49 to 0.72 | 0.00 | 0.00 to 0.01 | CP12-T5 |
| Never-used rural network (99 meters) | 0.6705 | 0.0 | 0.0093 | P2C-01, RPT-01 |
| Never-used semi-urban network (41 meters) | 0.5265 | 0.0 | 0.0 | P2C-01, RPT-01 |
| Pooled over the four networks not used for design (descriptive) | | 0 of 577 | 2 of 391 | P14-15, P14-16 |

The rest goes to a person. Trained classifiers missed more outages under the same safety limits: 0.089
(logistic regression), 0.179 to 0.196 (gradient boosting), 0.232 to 0.250 (neural network), against 0.036
for SHAHID (CLF-02). Replacing the transformer series by a copy shifted by seven days drops outage recall
to 0.103 and raises missed outages to 0.513 (C7-06), so the decisions come from the transformer physics.

## What it may do alone

Crew dispatch and customer contact always need a person ([configs/escalation.yaml](configs/escalation.yaml),
[docs/ACTION_CATALOGUE.md](docs/ACTION_CATALOGUE.md)). The only automatic handling is to hold a confident
communication verdict as provisional and re-check it later; the table permits a data ticket, which the console's item card names (kind `concentrator_ticket`) but no committed replay writes. The first version of that rule
closed real outages without a person in 0.9 to 1.8% of cases, and in 24.1% under heavy load-shaped
unmetered energy (CP10-T0), so it was made provisional. Policy v1.2 never closes a real outage without a
person on the stored families, by construction in this simulator (P11-01) and sends the ones version 1 called communication failures to a person
after a median of 8.0 h on 7 of 8 development families (P11-04). It is executed by `shahid/policy.py` and the replay console
(see [docs/policy_v1_2.md](docs/policy_v1_2.md) and [docs/ACTION_CATALOGUE.md](docs/ACTION_CATALOGUE.md)); no operator has used it.
The console runs profile v1_2m, the policy we propose (development-only: P11-16, P11-18). Its score is an evidence strength, not a frequency, and each item says what would change the call. It also holds a witness check, a weekly meter-health review, an audit sample of automatic closures and a re-check trade-off table (TRD-01 to TRD-06, development-only). Shared parameters are accepted tighten-only (P13-06 to P13-09, development-only, designed after the poisoning result); the bulletin is a signed closed schema, exchanged between three simulated nodes through a shared folder in the Collective view.

## Limits

| Limit | Measured | Ledger |
|---|---|---|
| No transformer energy meter | the method has no witness: policy v1.2 sends the silence to a person (route `U-witness-unsupported`); whether STEG substations have one is not public | `docs/policy_v1_2.md` |
| Hourly readings | unsafe: missed-outage rate 0.264, against 0.016 with quarter-hour readings (post hoc) | P17-07 |
| Small silent groups | below an SNR of 6.1 it abstains; on fault-free days version 1 still gives 9.3 to 33.3 false outage verdicts per transformer-year | CP10-T3, P14-04 |
| Operator load | 4.5505 human items per transformer-day on rural2 under v1.2, against the Phase 1 promise of 1.93: not met | P11-09 |
| Load-shaped unmetered energy, wrong customer maps | break the balance; the robust balance, a study that is not in the console, cuts missed outages under 10 kW of theft from 0.248 to 0.011 and abstains more; see [docs/LIMITATIONS.md](docs/LIMITATIONS.md) items 13, 39 and 40 | C6-05, P17-01, P17-05 |
| No operator has used the console | the registered people study was not run (cut 29 Nov 2026: no outside participants before the numbers freeze) | none |

Read [docs/LIMITATIONS.md](docs/LIMITATIONS.md) before any number.

## How a number is traced

Every result number in the documents has a row in [docs/CLAIMS_LEDGER.md](docs/CLAIMS_LEDGER.md): the result
file, the command and the commit. Other numbers carry a reason in [docs/number_allowlist.yaml](docs/number_allowlist.yaml).
`python -m shahid.check_numbers` checks documents against the ledger and the ledger against the result files.
The original git history of Phase 1 is lost, so the order of the earlier runs cannot be proven from git
([docs/process/LOST_HISTORY.md](docs/process/LOST_HISTORY.md)); a fresh clone reproduced 177 of 178 result
files identically on 10 Oct 2026 (CP11-REPRO2, a dated record of commit 5ecffc9); on 8 Dec 2026
`scripts/check_quickstart.sh` passed in a fresh clone of the current code.

> Cited commits (ledger rows, result stamps) resolve only in the development repository, which the team can show on request; here `check_numbers` LEVEL 4 uses `scripts/verify/level4_baseline.txt`.

> Registered protocols and dated records keep their original text, so a few of them name internal planning files (under `docs/phase2/` or `docs/process/`) that this export leaves out; those stay in the development repository and can be shown on request.
