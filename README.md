# SHAHID: did the customers lose power, or only their data?

SHAHID decides whether silent smart meters lost power or only stopped reporting, from the energy a meter
at their transformer still sees. IEEE TSYP14 EnergyMind Tunisia challenge, Phase 2 work on top of the frozen Phase 1 submission.
Phase 1 paper: [SHAHID_Phase1_Proposal.pdf](SHAHID_Phase1_Proposal.pdf). Changes since Phase 1: [CHANGELOG.md](CHANGELOG.md). Documents: [docs/README.md](docs/README.md).
**Judges: start with [READ_ME_FIRST.md](READ_ME_FIRST.md), a ten-minute path.**

[![Explainer: the transformer meter as witness, the two hypotheses and the verdict](docs/media/shahid_explainer_preview.webp)](docs/media/shahid_explainer.mp4)

Explainer (simulated data). The demo video of the working console is the short cut (Full HD, subtitled,
SIMULATED throughout), uploaded with the submission: it is built from source by `video/build.py --cut short`
and not stored in the repository ([video/README.md](video/README.md) gives its sha256). To run the console
yourself, follow the Quickstart below and the walkthrough in [ui/README.md](ui/README.md).

## Deliverables

| Deliverable | Finished file | Source |
|---|---|---|
| Project report | [submission/Project_Report.pdf](submission/Project_Report.pdf) | [report/](report/main.tex), LaTeX package [Project_Report_LaTeX.zip](submission/latex/Project_Report_LaTeX.zip) |
| Demo video | `submission/Demo_Video.mp4` | [video/](video/README.md) |
| Research paper (IEEE format) | [submission/Research_Paper.pdf](submission/Research_Paper.pdf) | [docs/paper/](docs/paper/main.tex), LaTeX package [Research_Paper_LaTeX.zip](submission/latex/Research_Paper_LaTeX.zip) |
| Presentation | [submission/Presentation.pdf](submission/Presentation.pdf), [PowerPoint](submission/Presentation.pptx) | [pitch/](pitch/deck.md) |
| Solution code | [shahid/](shahid/) | |
| Trained models | [models/](models/MANIFEST.yaml) | |
| Application | [ui/](ui/README.md) | |

Team: [TEAM.md](TEAM.md). Submission index: [submission/README.md](submission/README.md).

## What it does

When the meters under one MV/LV transformer go silent, their data cannot say why. An outage needs a crew;
a communication failure does not. A meter on the transformer's low-voltage side still counts the energy
of customers whose data stopped. SHAHID decides only when this evidence is clear, abstains otherwise, and
leaves every crew dispatch to a person.

## How it works

1. Silent group: meters that stop reporting together.
2. Expected energy M: the group's consumption predicted from each meter's history.
3. Unexplained energy R: the transformer reading minus the energy of the meters still reporting.
4. Two hypotheses: an outage predicts R near zero, a communication failure R near M, each with a spread
   fitted on fault-free days.
5. Decide or abstain: the likelihood ratio gives a score, the evidence strength (not a frequency). Inside a narrow band SHAHID abstains and
   sends the case to a person, with the evidence, an explanation and a hash-chained log entry.
6. Escalate (policy v1.2, Phase 2): the frozen verdict is routed, never changed. Evidence that fits
   neither cause goes to a person; one- and two-meter silences are watched before anyone is alerted; a
   provisional communication-failure verdict is re-checked from the silence onset and sent to a person if
   the meters' stored readings do not arrive. No route dispatches a crew.

Details: [docs/METHOD.md](docs/METHOD.md) and [docs/policy_v1_2.md](docs/policy_v1_2.md). What the system may do
alone: [configs/escalation.yaml](configs/escalation.yaml) and [docs/ACTION_CATALOGUE.md](docs/ACTION_CATALOGUE.md).

## Results

Frozen method, each evaluation run once.

| Network | Coverage | Accuracy when deciding | False-outage rate | Missed-outage rate | Ledger |
|---|---|---|---|---|---|
| held-out urban (111 meters) | 0.723 | 0.995 | 0.000 | 0.009 | C7-01 |
| untouched rural (118 meters) | 0.494 | 1.000 | 0.000 | 0.000 | CP11-T2f |
| never used, rural (99 meters) | 0.6705 | 1.0 | 0.0 | 0.0093 | P2C-01, RPT-01 |
| never used, semi-urban (41 meters) | 0.5265 | 1.0 | 0.0 | 0.0 | P2C-01, RPT-01 |

Coverage is the share of events decided; the rest go to a person. Failures are measured the same way:
[docs/RESULTS.md](docs/RESULTS.md).

Pooled over these four networks, the frozen method missed 2 of 391 outages (exact 95% interval 0.0006 to
0.0184) and called none of 577 communication failures an outage (0 to 0.0064): descriptive, post hoc, on a
simulated event mix (P14-15, P14-16). On fault-free days it still gives 9.3 to 33.3 false outage verdicts
per transformer-year (P14-04), which is why a person approves every outage.

Policy v1.2 closes no real outage automatically on any evaluated table (P11-12) and cuts the operator load
on rural2 from 9.7992 to 4.5505 items per transformer-day (P11-09). It does not reach the Phase 1 target of
1.93; the report says so and shows the trade-off with waiting time.

## Real vs. simulated

Every result is **SIMULATED** on public German benchmark networks (SimBench) with an AC power flow. There
is no utility data, no Tunisian data and no hardware, and nothing runs in real time.

Implemented: simulator, detector with abstention, baselines, explanations, hash-chained logs, escalation
table and a replay console ([ui/README.md](ui/README.md)) that no operator has used yet; the console can also inject a
simulated outage or communication failure and recompute the day on demand (not real-time data). Proposed: shared
learning beyond a proof of concept. The meter-count gate and the 8-hour re-check are executed by policy v1.2 (`shahid/policy.py`, [docs/policy_v1_2.md](docs/policy_v1_2.md)) and shown in the console, which runs profile v1_2m (development-only); no operator has tested them. The console score is an evidence strength, not a frequency; shared parameters are accepted tighten-only (P13-06 to P13-09), designed after the poisoning result.

## Limitations

SHAHID needs **an energy meter at each transformer**; without one it cannot decide. It abstains on small
silent groups, misses more outages with hourly readings, and does not detect faults inside one meter.
Under its registered escalation table it sends many low-value items to a person. Read
[docs/LIMITATIONS.md](docs/LIMITATIONS.md) before any number.

## Quickstart

Python 3.11 only (newer Pythons are not supported: the console fails to start on Python `3.13`, so CI and `pyproject.toml` pin 3.11), fresh virtual environment,
run from the repository root; SimBench data ships inside the `simbench` package.

```
python -m pip install -r requirements.lock -r requirements-ui.lock
python -m pytest -q                   # every test
python -m shahid.check_numbers        # every document number against the claims ledger (exit 0)
python -m shahid.demo                 # outage, communication failure, abstention, one documented failure
python -m streamlit run ui/app.py --server.headless true --server.address localhost   # console
```

`python -m shahid.models verify` checks the frozen model artefacts in [models/](models/MANIFEST.yaml).
`scripts/check_quickstart.sh` runs the commands above in a fresh clone of `HEAD`.
`scripts/export_submission.sh --dry-run` lists the judge-facing whitelist; `--build <dir>` builds it locally as a one-commit repository (no remote is created; the team lead publishes it).

Full reproduction: [docs/REPRODUCE.md](docs/REPRODUCE.md).

## One-command reproduce

```
python -m shahid.reproduce            # every stage in order, regenerates every result and figure
```

Expected runtime: **about two hours** on one 4-worker Windows laptop. This is an ESTIMATE. Its basis is
the full `python -m shahid.verify_repro --all` run of ledger row CP11-REPRO (which runs `shahid.reproduce`),
6 600 s in the main working copy; the long stages (`cp6_sweep`, `cp7_heldout`) dominate, and on a 32 GB
machine `SHAHID_WORKERS` must stay at 4 or below (more ran out of memory). It has not been timed from a
clean clone with this layout: task T04 will measure it and replace this estimate. Everything is SIMULATED.

Shorter checks, none of which rewrite a committed result file or the ledger-cited `repro_check*.json`
(reports go to the untracked `results/local/`):

| Check | Command | Time |
|---|---|---|
| Compare the committed quick-check files with git HEAD, no rerun | `python -m shahid.verify_repro --compare-only` | seconds |
| Quick check: rerun cp1_diversity, cp3_checks, cp5_gap, the decision-log demo and the fault-free dataset, compare | `python -m shahid.verify_repro` | about 7 minutes (measured once, this machine) |

Details and per-stage times: [docs/REPRODUCE.md](docs/REPRODUCE.md).

## Integrity

Each result in the documents and the paper traces to a [claims ledger](docs/CLAIMS_LEDGER.md) row (result
file, command, commit). Other numbers carry a reason in [docs/number_allowlist.yaml](docs/number_allowlist.yaml).
[check_numbers](shahid/check_numbers.py) and [check_tables](shahid/check_tables.py) check every judge-facing
document (this README, READ_ME_FIRST, the docs, the report sections, the pitch kit and the video storyboard)
against the ledger, and each ledger row against the result files and decision logs it cites.
Protocols written from now on are committed before their runs ([docs/process/protocols/](docs/process/protocols/),
[docs/eval_protocol.md](docs/eval_protocol.md)). The original git history is lost, so the order of the earlier (Phase 1) runs
cannot be proven from git: [docs/process/LOST_HISTORY.md](docs/process/LOST_HISTORY.md).

## Repository map

| Path | Content |
|---|---|
| `submission/` | the finished report, research paper and presentation |
| `shahid/` | simulator, detector, baselines, explanations, evaluation, studies, checks |
| `configs/` | assumptions and parameters, including the escalation table and the business model |
| `dataset/` | simulated dataset, ODbL 1.0 ([dataset/README.md](dataset/README.md)), 24.6 MB tracked |
| `results/` | stamped result files ([results/README.md](results/README.md)) |
| `models/` | every fitted artefact with its hash, loader and card ([models/MANIFEST.yaml](models/MANIFEST.yaml)) |
| `report/` | the Phase 2 report, IEEE LaTeX (`cd report && latexmk -pdf main.tex`) |
| `pitch/` | 5-minute deck, 3-minute demo script, speaker script, prepared answers, offline fallback kit |
| `schemas/` | JSON Schemas of the integration contract ([docs/INTEGRATION.md](docs/INTEGRATION.md)) |
| `docs/` | method, results, claims ledger, limitations, studies, process records ([index](docs/README.md)) |
| `ui/`, `video/` | operator console ([ui/README.md](ui/README.md)); videos, rebuilt from source ([video/README.md](video/README.md)) |
| `tests/`, `notebooks/`, `proposal/` | tests, executed notebooks, paper source |

## Licences

Code: MIT ([LICENSE](LICENSE)). Dataset: ODbL 1.0, derived from the SimBench database
([dataset/LICENSE.md](dataset/LICENSE.md)). Reused packages: [docs/REUSE.md](docs/REUSE.md). Figures and
tables contain information from the SimBench database, made available under the ODbL 1.0.
