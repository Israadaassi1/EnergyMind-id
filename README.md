<div align="center">

# SHAHID

### Did the customers lose power, or only their data?

**When a group of smart meters goes silent, SHAHID asks the one witness that is still talking: the meter at their
transformer.**

![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![Data: SIMULATED](https://img.shields.io/badge/data-SIMULATED%20(SimBench)-f59e0b)
![Human in the loop](https://img.shields.io/badge/crew%20dispatch-always%20a%20person-ef4444)
![No LLM](https://img.shields.io/badge/explanations-templates%2C%20no%20LLM-6366f1)
![Offline demo](https://img.shields.io/badge/web%20demo-offline%2C%20no%20install-14b8a6)
![License: MIT](https://img.shields.io/badge/license-MIT-64748b)

IEEE TSYP14 EnergyMind Tunisia challenge &middot; Phase 2, on top of the frozen Phase 1 submission

[**Try it now, no install**](#try-it-now-no-install) &middot; [**Ten-minute path for judges**](READ_ME_FIRST.md) &middot;
[Results](#results) &middot; [How it works](#how-it-works) &middot; [Limits](docs/LIMITATIONS.md) &middot; [Changes since Phase 1](CHANGELOG.md)

</div>

> **Every result in this repository is SIMULATED** on public German benchmark networks (SimBench) with an AC power
> flow. There is no utility data, no Tunisian data and no deployed system. Every number in the documents is checked
> against a [claims ledger](docs/CLAIMS_LEDGER.md) by `python -m shahid.check_numbers`.

[![SHAHID offline web demo: the street, the transformer witness, the energy balance and the verdict](docs/figures/web_demo.png)](#try-it-now-no-install)

## Deliverables

| Deliverable | Finished file | Source |
|---|---|---|
| Project report | [submission/Project_Report.pdf](submission/Project_Report.pdf) | [report/](report/main.tex), LaTeX package [Project_Report_LaTeX.zip](submission/latex/Project_Report_LaTeX.zip) |
| Demo video | uploaded with the submission, not stored in the repository | [video/](video/README.md) |
| Research paper (IEEE format) | [submission/Research_Paper.pdf](submission/Research_Paper.pdf) | [docs/paper/](docs/paper/main.tex), LaTeX package [Research_Paper_LaTeX.zip](submission/latex/Research_Paper_LaTeX.zip) |
| Presentation | [submission/Presentation.pdf](submission/Presentation.pdf), [PowerPoint](submission/Presentation.pptx) | [pitch/](pitch/deck.md) |
| Solution code | [shahid/](shahid/) | |
| Trained models | [models/](models/MANIFEST.yaml) | |
| Application | [ui/](ui/README.md) | |
| Web demo (offline, no install) | [web/shahid_demo.html](web/shahid_demo.html) | [ui/web/](ui/README.md) |

Team: [TEAM.md](TEAM.md). Submission index: [submission/README.md](submission/README.md).

## The problem

When the meters under one MV/LV transformer go silent, their data cannot say why. An outage needs a crew;
a communication failure does not. A meter on the transformer's low-voltage side still counts the energy
of customers whose data stopped. SHAHID decides only when this evidence is clear, abstains otherwise, and
leaves every crew dispatch to a person.

<table>
<tr>
<td width="33%"><b>Power lost</b><br>The silent customers draw nothing, so the transformer reads about what the reporting meters add up to.</td>
<td width="33%"><b>Only data lost</b><br>The silent customers still draw their usual load: the transformer reads more than the reports add up to.</td>
<td width="33%"><b>Not clear</b><br>SHAHID does not guess. The case goes to a person with the evidence, an explanation and a sealed log entry.</td>
</tr>
</table>

## Try it now, no install

**[web/shahid_demo.html](web/shahid_demo.html)** is one self-contained file: download it and double-click it. It runs
in any recent browser, offline (its security policy forbids every network request), with nothing to install.

| Tab | What you do | What it proves |
|---|---|---|
| **Watch a day** | Play a simulated day; meters go quiet on the street map while the transformer keeps counting. Open a decision and drag its "what if" slider | the verdict, the evidence, the explanation and who acts, for every silent group; the slider recomputes the frozen detector's formula in your browser, tested against the Python code |
| **Break the grid yourself** | Cut power to a feeder, take down a data concentrator or silence one meter, at one of a fixed set of times of day | SHAHID is never told what you did; the reveal compares your event with its answer, right, unsure or wrong |
| **Try to cheat the log** | Change one word of an old decision, delete an entry or cut the tail | the hash chain fails at the exact entry, checked in your browser |
| **How it works** | Read the idea in three steps and the measured results | the same results table as below, and the command and commit that built every day on the page |

Every verdict, figure, explanation and route on the page is copied from the stored replays of the real pipeline
(`results/demo/` for the committed days; the console's live injection, `shahid.live`, for every event of the
attack library). It is a demonstration, never a rate. Rebuild it with `python -m shahid.web_demo build`; the tests
in [tests/test_web_demo.py](tests/test_web_demo.py) check that the page is current and that its JavaScript equals
the Python code. The full operator console runs with the [Quickstart](#quickstart).

The demo video of the working console is the short cut (Full HD, subtitled, SIMULATED throughout), uploaded with
the submission: it is built from source by `video/build.py --cut short` and not stored in the repository
([video/README.md](video/README.md) gives its sha256). Explainer video: [docs/media/shahid_explainer.mp4](docs/media/shahid_explainer.mp4).

## How it works

```mermaid
flowchart LR
    A[Smart meters go silent together] --> B[Silent group]
    T[Transformer meter: the witness] --> C
    B --> C{Energy balance:<br/>unexplained energy R<br/>against expected use M}
    C -->|R near zero| D[Power lost]
    C -->|R near M| E[Only data lost]
    C -->|not clear| F[Not sure]
    D --> H[A person decides on the crew]
    E --> G[Held provisional, re-checked<br/>against the stored readings]
    F --> H
    G -->|readings do not arrive| H
```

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

## Built for ordinary smart-meter data

| SHAHID needs | SHAHID does not need |
|---|---|
| an energy meter on the low-voltage side of each transformer | second-by-second waveform or frequency data from every home |
| energy readings every 15 minutes, the interval SHAHID was evaluated at | new hardware in customers' homes |
| a link that eventually delivers the meters' stored readings | labelled outages to train on: the spreads are fitted on fault-free days |
| a person who approves every crew dispatch | a cloud service or a language model: explanations are templates |

Why the evidence is physics, not pattern-matching: replacing the transformer series by a copy shifted by seven days
drops outage recall to 0.103 and raises missed outages to 0.513 (C7-06). Trained classifiers missed more outages
under the same safety limits: 0.089 (logistic regression), 0.179 to 0.196 (gradient boosting), 0.232 to 0.250
(neural network), against 0.036 for SHAHID (CLF-02).

## Safety and accountability by design

| Guarantee | Where it is enforced |
|---|---|
| The AI never dispatches a crew or contacts a customer | [configs/escalation.yaml](configs/escalation.yaml), `shahid/policy.py`, tests (check V6) |
| A confident "only data lost" verdict stays provisional and is re-checked against the stored readings | policy v1.2, [docs/policy_v1_2.md](docs/policy_v1_2.md) |
| Every decision is sealed in a hash-chained log with a separate head anchor | `shahid/explain.py`; verified in the console and in the web demo |
| Explanations are templates filled from the verdict record, never generated text | `shahid/explain.py` (check V8) |
| Labels are read only on the evaluation side | `tests/test_no_leak.py` (check V3) |
| Every number in a document traces to a result file, a command and a commit | [docs/CLAIMS_LEDGER.md](docs/CLAIMS_LEDGER.md), `shahid.check_numbers` |

## Deliverables

| Deliverable | Where |
|---|---|
| Project report | IEEE LaTeX source [report/main.tex](report/main.tex) (`cd report && latexmk -pdf main.tex`); PDF uploaded with the submission |
| Demo video | the console short cut, uploaded with the submission ([video/README.md](video/README.md)); explainer in `docs/media/` |
| Working application | operator console `ui/app.py` ([ui/README.md](ui/README.md)); offline web demo [web/shahid_demo.html](web/shahid_demo.html) |
| Code and trained models | [shahid/](shahid/), [models/MANIFEST.yaml](models/MANIFEST.yaml) (`python -m shahid.models verify`) |
| 5-minute pitch and 3-minute demo | [pitch/deck.md](pitch/deck.md), [pitch/demo_script.md](pitch/demo_script.md), [pitch/qa.md](pitch/qa.md) |
| Business case (bonus) | [docs/BUSINESS_CASE.md](docs/BUSINESS_CASE.md) |
| Integration contract | [docs/INTEGRATION.md](docs/INTEGRATION.md), JSON Schemas in `schemas/` |
| Shared learning across nodes | [docs/SHARING_PROTOCOL.md](docs/SHARING_PROTOCOL.md); three simulated nodes in the console's Collective view |
| Goal-by-goal coverage of the brief | [docs/BRIEF_COVERAGE.md](docs/BRIEF_COVERAGE.md) |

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
machine `SHAHID_WORKERS` must stay at 4 or below (more ran out of memory). It has not been timed from a clean clone
with this layout. Everything is SIMULATED.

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
| `shahid/` | simulator, detector, baselines, explanations, evaluation, studies, checks ([module map](shahid/README.md)) |
| `configs/` | assumptions and parameters, including the escalation table and the business model |
| `dataset/` | simulated dataset, ODbL 1.0 ([dataset/README.md](dataset/README.md)), 24.6 MB tracked |
| `results/` | stamped result files ([results/README.md](results/README.md)) |
| `models/` | every fitted artefact with its hash, loader and card ([models/MANIFEST.yaml](models/MANIFEST.yaml)) |
| `report/` | the Phase 2 report, IEEE LaTeX (`cd report && latexmk -pdf main.tex`) |
| `pitch/` | 5-minute deck, 3-minute demo script, speaker script, prepared answers, offline fallback kit |
| `schemas/` | JSON Schemas of the integration contract ([docs/INTEGRATION.md](docs/INTEGRATION.md)) |
| `docs/` | method, results, claims ledger, limitations, studies, process records ([index](docs/README.md)) |
| `ui/`, `video/` | operator console ([ui/README.md](ui/README.md)), web demo source (`ui/web/`); videos, rebuilt from source ([video/README.md](video/README.md)) |
| `web/` | the offline web demo, one HTML file built by `python -m shahid.web_demo build` |
| `stage/` | source of the 3D presentation page, built from the same stored days ([stage/README.md](stage/README.md)) |
| `tests/`, `notebooks/`, `proposal/` | tests, executed notebooks, paper source |

Phase 1 paper: [SHAHID_Phase1_Proposal.pdf](SHAHID_Phase1_Proposal.pdf). Documents index: [docs/README.md](docs/README.md).

## Licences

Code: MIT ([LICENSE](LICENSE)). Dataset: ODbL 1.0, derived from the SimBench database
([dataset/LICENSE.md](dataset/LICENSE.md)). Reused packages: [docs/REUSE.md](docs/REUSE.md). Figures and
tables contain information from the SimBench database, made available under the ODbL 1.0.
