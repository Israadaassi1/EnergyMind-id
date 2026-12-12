# SHAHID

**Did the customers lose power, or only their data?**

![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB)
![Code: MIT](https://img.shields.io/badge/code-MIT-2E7D32)
![Dataset: ODbL](https://img.shields.io/badge/dataset-ODbL-6A5ACD)
![Data: simulated](https://img.shields.io/badge/data-SIMULATED-C8641B)

When smart meters go silent, a utility must choose between a repair crew and a data fix. SHAHID makes that call from
physical evidence: the energy that a meter at the transformer still sees. It decides when the evidence is clear,
abstains when it is not, and leaves every crew dispatch to a person.

IEEE TSYP14 EnergyMind Tunisia challenge, Phase 2. Every result is **SIMULATED** on public benchmark networks; there is
no utility data.

> **Judges:** start with **[READ_ME_FIRST.md](READ_ME_FIRST.md)** (ten minutes), then read the
> **[project report (PDF)](submission/Project_Report.pdf)**. Nothing to install: open
> **[web/shahid_demo.html](web/shahid_demo.html)** in a browser.

[![SHAHID offline web demo: the street, the transformer witness, the energy balance and the verdict](docs/figures/web_demo.png)](#try-it-without-installing)

**Contents:** [Deliverables](#deliverables) · [Try it](#try-it-without-installing) · [How it works](#how-it-works) · [Results](#results) · [What is built](#what-is-built) ·
[Quickstart](#quickstart) · [Reproduce](#reproduce) · [Repository map](#repository-map) ·
[Limitations](#limitations) · [Team](#team) · [Licences](#licences)

## Deliverables

| Deliverable | Finished file | Source |
|---|---|---|
| Project report | [submission/Project_Report.pdf](submission/Project_Report.pdf) | [report/](report/main.tex), [LaTeX package](submission/latex/Project_Report_LaTeX.zip) |
| Research paper (IEEE format) | [submission/Research_Paper.pdf](submission/Research_Paper.pdf) | [docs/paper/](docs/paper/main.tex), [LaTeX package](submission/latex/Research_Paper_LaTeX.zip) |
| Presentation | [PDF](submission/Presentation.pdf), [PowerPoint](submission/Presentation.pptx) | |
| Demo video | uploaded with the submission, not stored here | [video/](video/README.md) (with its sha256) |
| Application | operator console, started by the [quickstart](#quickstart) | [ui/](ui/README.md) |
| Web demo, offline | [web/shahid_demo.html](web/shahid_demo.html) | `ui/web/`, built by `python -m shahid.web_demo build` |
| Code and trained models | [shahid/](shahid/README.md), [models/](models/MANIFEST.yaml) | `python -m shahid.models verify` checks the models |
| Business case | Section X of the report | [docs/BUSINESS_CASE.md](docs/BUSINESS_CASE.md) |

## Try it without installing

Download **[web/shahid_demo.html](web/shahid_demo.html)** and open it in any recent browser. It is one file and works
offline.

| Tab | What you can do |
|---|---|
| **Watch a day** | play a simulated day, open any decision, read its evidence and who acts |
| **Break the grid yourself** | cut a feeder, a data concentrator or one meter at set times, then compare your event with the answer: right, unsure or wrong |
| **Try to cheat the log** | change or delete an old entry; the hash chain fails at that entry |
| **How it works** | the idea in three steps and the measured results |

Every verdict on the page is copied from stored runs of the real pipeline. It is a demonstration and gives no rate.
In two minutes, the [explainer video](docs/media/shahid_explainer.mp4) shows the same idea.

## How it works

```mermaid
flowchart LR
    A[Silent group<br/>of meters] --> B[Expected energy M<br/>from each meter's history]
    B --> C[Unexplained energy R<br/>transformer minus reporting meters]
    C --> D{Which cause fits?}
    D -->|R near zero| E[OUTAGE]
    D -->|R near M| F[COMMUNICATION FAILURE]
    D -->|not clear| G[UNCERTAIN]
    E --> P[A person decides]
    G --> P
    F --> H[Provisional, re-checked<br/>from the silence onset]
    H -->|readings do not arrive| P
```

Each hypothesis has a spread fitted on fault-free days, and their likelihood ratio gives the **evidence strength** (a
score, not a frequency). Inside a narrow band SHAHID abstains. Every verdict carries a plain-language explanation and a
hash-chained log entry.

The **escalation policy v1.2** then routes the verdict and never changes it. Evidence that fits neither cause goes to a
person, and silences of one or two meters are watched before anyone is alerted. No route dispatches a crew.

Read more: [method](docs/METHOD.md) · [policy](docs/policy_v1_2.md) · [what the system may do alone](docs/ACTION_CATALOGUE.md)

## Results

Frozen method, each evaluation run once (SIMULATED). *Coverage* is the share of events decided; the rest go to a person.

| Network | Coverage | Accuracy when deciding | False-outage rate | Missed-outage rate | Ledger |
|---|---|---|---|---|---|
| held-out urban (111 meters) | 0.723 | 0.995 | 0.000 | 0.009 | C7-01 |
| unused until this run, rural (118 meters) | 0.494 | 1.000 | 0.000 | 0.000 | CP11-T2f |
| unused until this run, rural (99 meters) | 0.6705 | 1.0 | 0.0 | 0.0093 | P2C-01, RPT-01 |
| unused until this run, semi-urban (41 meters) | 0.5265 | 1.0 | 0.0 | 0.0 | P2C-01, RPT-01 |

- **Safety, pooled over these four networks:** 2 of 391 outages missed (exact 95% interval 0.0006 to 0.0184) and none
  of 577 communication failures called an outage (0 to 0.0064). Descriptive, post hoc, on a simulated event mix
  (P14-15, P14-16).
- **The evidence is physical:** when the transformer readings are replaced by a copy shifted by seven days, outage
  recall falls to 0.103 (C7-06). Under the same safety limits trained classifiers missed at least 0.089 of the outages,
  SHAHID 0.036 (CLF-02).
- **Robustness:** theft and wrong customer maps break the frozen method. A tested change, the *robust balance*, cuts
  missed outages under 10 kW of simulated theft from 0.248 to 0.011 and abstains more. It is a study and not in the
  console (P17-01).
- **Escalation:** policy v1.2 closes no real outage automatically on any evaluated table (P11-12) and cuts the operator
  load on rural2 from 9.7992 to 4.5505 items per transformer-day (P11-09).
- **Not met:** the Phase 1 target of 1.93 items per transformer-day. On fault-free days the method also gives 9.3 to
  33.3 false outage verdicts per transformer-year (P14-04), which is why a person approves every outage.

All tables, including the negative results: [docs/RESULTS.md](docs/RESULTS.md).

## What is built

| Component | Status |
|---|---|
| Simulator, detector with abstention, baselines, explanations, hash-chained logs | built and tested |
| Escalation policy v1.2 with its re-check and small-group watch | built, runs in the console |
| Operator console: replayed days, queues, trust view, live injection of a simulated event | built; no operator has used it |
| Offline web demo, and a 3D presentation page of the same stored days | built |
| `python -m shahid.run`: the frozen pipeline on a utility's own files, behind an input guard | built; tested on simulated files only |
| Collective defence: signed bulletins between three simulated nodes | demonstration through a shared folder |
| Robust balance, meter-health and poisoning studies | measured as studies |
| Real-time operation, utility data, network transport between sites | not built |

Each item of the brief with its status and evidence: [docs/BRIEF_COVERAGE.md](docs/BRIEF_COVERAGE.md).

## Quickstart

Python 3.11 only (the console fails to start on Python `3.13`). Use a fresh virtual environment and run from the
repository root; the SimBench data ships inside the `simbench` package.

```
python -m pip install -r requirements.lock -r requirements-ui.lock
python -m pytest -q                   # every test
python -m shahid.check_numbers        # every document number against the claims ledger (exit 0)
python -m shahid.demo                 # outage, communication failure, abstention, one documented failure
python -m streamlit run ui/app.py --server.headless true --server.address localhost   # console
```

A guided tour of the console is in [ui/README.md](ui/README.md). The demo video is uploaded with the submission; it is
built from source and not stored here ([video/README.md](video/README.md) gives its sha256).

## Reproduce

| Goal | Command | Time |
|---|---|---|
| Check that the committed files match git HEAD | `python -m shahid.verify_repro --compare-only` | seconds |
| Rerun five stages and compare | `python -m shahid.verify_repro` | about 7 minutes (measured once) |
| Verify the frozen model artefacts | `python -m shahid.models verify` | seconds |
| Regenerate the core pipeline, `cp1` to `cp12`; each Phase 2 study has its own command in the ledger | `python -m shahid.reproduce` | one run took about two hours on four workers (CP11-REPRO); much longer on two |
| Run this quickstart in a fresh clone | `bash scripts/check_quickstart.sh` | the full test suite |

Keep `SHAHID_WORKERS` at 4 or below on a 32 GB machine. Commands and times per stage: [docs/REPRODUCE.md](docs/REPRODUCE.md).

**Every number is traced.** Each result in the documents has a row in the [claims ledger](docs/CLAIMS_LEDGER.md) with its
file, command and commit, and code checks both ends ([check_numbers](shahid/check_numbers.py),
[check_tables](shahid/check_tables.py)). Other numbers carry a reason in [docs/number_allowlist.yaml](docs/number_allowlist.yaml).
Study protocols are in [docs/process/protocols/](docs/process/protocols/). The original Phase 1 git history is lost, so the
order of those runs cannot be proven from git ([docs/process/LOST_HISTORY.md](docs/process/LOST_HISTORY.md)).

## Repository map

| Path | Content |
|---|---|
| [`submission/`](submission/README.md) | the finished report, research paper and slides, with their LaTeX packages |
| [`report/`](report/main.tex) | IEEE LaTeX source of the report (`cd report && latexmk -pdf main.tex`) |
| [`docs/`](docs/README.md) | method, results, claims ledger, limitations, studies, process records |
| `shahid/` | simulator, detector, baselines, explanations, policy, evaluation, studies, checks |
| [`ui/`](ui/README.md), `web/` | operator console (Streamlit); the built offline web demo |
| [`stage/`](stage/README.md) | source of the 3D presentation page |
| `configs/` | parameters, escalation table, demo days, business model |
| [`dataset/`](dataset/README.md) | simulated dataset, 24.6 MB tracked |
| [`results/`](results/README.md) | stamped result files |
| [`models/`](models/MANIFEST.yaml) | fitted artefacts with hashes, loaders and model cards |
| [`schemas/`](docs/INTEGRATION.md) | JSON Schemas of the integration contract |
| [`video/`](video/README.md) | the videos, built from source |
| `tests/`, `notebooks/`, `scripts/` | tests, executed notebooks, verification and study scripts |
| `proposal/`, [Phase 1 paper](SHAHID_Phase1_Proposal.pdf) | the frozen Phase 1 submission ([what changed since](CHANGELOG.md)) |

The other Markdown files at the root (`CLAUDE.md`, `AGENTS.md`, `SKILLS.md`, `GAPS.md`, `PLAN.md`, `PROGRESS.md`,
`DECISIONS.md`) are the team's working rules and logs. No judge needs them.

## Limitations

SHAHID needs **an energy meter at each transformer**; without one it cannot decide. It abstains on small silent groups,
misses many more outages with hourly readings, depends on a correct map of customers to transformers, and does not
detect faults inside one meter. Nothing has been tested on a real network or with operators. Read
[docs/LIMITATIONS.md](docs/LIMITATIONS.md) before any number.

## Team

Maether Guennichi, Israa Daassi, Zeineb Megaadi, Hiba Allah Msallem and Zeineb Almagbari, South Mediterranean University
(SMU), Tunis ([TEAM.md](TEAM.md)).

## Licences

Code: MIT ([LICENSE](LICENSE)). Dataset: ODbL 1.0, derived from the SimBench database
([dataset/LICENSE.md](dataset/LICENSE.md)). Reused packages: [docs/REUSE.md](docs/REUSE.md). Figures and tables contain
information from the SimBench database, made available under the ODbL 1.0.
