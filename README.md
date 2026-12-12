<div align="center">

<a href="#try-it-now-no-install"><img src="docs/brand/banner.svg" width="100%" alt="SHAHID: did the customers lose power, or only their data? A street of homes whose smart meters went silent, while the transformer meter keeps counting as the witness. SIMULATED on SimBench."></a>

![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![Data: SIMULATED](https://img.shields.io/badge/data-SIMULATED%20(SimBench)-f59e0b)
![Power flow: pandapower](https://img.shields.io/badge/power%20flow-pandapower%20AC-7c3aed)
![Human in the loop](https://img.shields.io/badge/crew%20dispatch-always%20a%20person-ef4444)
![No LLM](https://img.shields.io/badge/explanations-templates%2C%20no%20LLM-6366f1)
![Hash-chained log](https://img.shields.io/badge/decision%20log-hash--chained-0ea5e9)
![Offline demo](https://img.shields.io/badge/web%20demo-offline%2C%20no%20install-14b8a6)
![License: MIT](https://img.shields.io/badge/license-MIT-64748b)

**IEEE TSYP14 &middot; EnergyMind Tunisia challenge &middot; Phase 2**, built on the frozen Phase 1 submission

[**Try it now, no install**](#try-it-now-no-install) &middot; [**Ten-minute path for judges**](READ_ME_FIRST.md) &middot;
[How it works](#how-it-works) &middot; [The decision rule](#the-decision-rule-in-equations) &middot; [Results](#results) &middot;
[Engineering rigour](#engineering-rigour) &middot; [Limits](docs/LIMITATIONS.md) &middot; [Changes since Phase 1](CHANGELOG.md)

</div>

> [!IMPORTANT]
> **Every result in this repository is SIMULATED** on public German benchmark networks (SimBench) with an AC power
> flow. There is no utility data, no Tunisian data and no deployed system. Every number in the documents is checked
> against a [claims ledger](docs/CLAIMS_LEDGER.md) by `python -m shahid.check_numbers`.

## In one paragraph

When the smart meters under one MV/LV transformer go silent together, their data cannot say why. An outage needs a
crew; a communication failure does not. SHAHID asks the one meter that is still talking: the energy meter on the transformer's low-voltage side, which keeps counting the energy of
customers whose data stopped, and stops counting the energy of customers who lost power. A physics-based energy
balance, scored under two heavy-tailed hypotheses, gives a verdict only when the evidence is decisive; otherwise
SHAHID abstains. Every decision is explained by a template, sealed in a hash-chained log, and every crew dispatch is
left to a person.

## At a glance

<table>
<tr>
<td width="25%" align="center"><h3>0 of 577</h3>simulated communication failures called an outage, pooled over four networks<br><sub>P14-16</sub></td>
<td width="25%" align="center"><h3>2 of 391</h3>simulated outages missed by the frozen method, same pool<br><sub>P14-15</sub></td>
<td width="25%" align="center"><h3>1.0</h3>accuracy on the events it decided (0.5265 to 0.6705 of them; the rest went to a person), on two networks never used before the freeze<br><sub>P2C-01</sub></td>
<td width="25%" align="center"><h3>0.103</h3>outage recall once the witness is replaced by a week-old copy: the evidence is physics<br><sub>C7-06</sub></td>
</tr>
</table>

<sub>Descriptive, post hoc, on a simulated event mix; the label under each figure is its claims-ledger row. The price
of these numbers is abstention: see [Results](#results) and [Limitations](#limitations).</sub>

[![SHAHID offline web demo: the street, the transformer witness, the energy balance and the verdict](docs/figures/web_demo.png)](#try-it-now-no-install)

<details>
<summary><b>Contents</b></summary>

- [Deliverables](#deliverables)
- [The problem](#the-problem)
- [Try it now, no install](#try-it-now-no-install)
- [How it works](#how-it-works) &middot; [The decision rule, in equations](#the-decision-rule-in-equations) &middot; [Architecture](#architecture)
- [Results](#results) &middot; [Why physics, not pattern-matching](#why-physics-not-pattern-matching)
- [Safety and accountability by design](#safety-and-accountability-by-design)
- [Engineering rigour](#engineering-rigour)
- [Real vs. simulated](#real-vs-simulated) &middot; [Limitations](#limitations)
- [Quickstart](#quickstart) &middot; [One-command reproduce](#one-command-reproduce)
- [Technology](#technology) &middot; [Repository map](#repository-map) &middot; [Team and licences](#team-and-licences)

</details>

## Deliverables

| Deliverable | Finished file | Source |
|---|---|---|
| Project report | [submission/Project_Report.pdf](submission/Project_Report.pdf) | IEEE LaTeX [report/](report/main.tex) (`cd report && latexmk -pdf main.tex`), package [Project_Report_LaTeX.zip](submission/latex/Project_Report_LaTeX.zip) |
| Research paper (IEEE format) | [submission/Research_Paper.pdf](submission/Research_Paper.pdf) | [docs/paper/](docs/paper/main.tex), package [Research_Paper_LaTeX.zip](submission/latex/Research_Paper_LaTeX.zip) |
| Presentation (5-minute pitch) | [submission/Presentation.pdf](submission/Presentation.pdf), [PowerPoint](submission/Presentation.pptx), [3D HTML](submission/SHAHID_Pitch_Deck.html) | |
| Demo video | the console short cut, uploaded with the submission, not stored in the repository | [video/](video/README.md), rebuilt from source |
| Working application | operator console `ui/app.py` | [ui/](ui/README.md) |
| Web demo (offline, no install) | [web/shahid_demo.html](web/shahid_demo.html) | [ui/web/](ui/README.md), `python -m shahid.web_demo build` |
| 3D presentation stage | built locally ([stage/README.md](stage/README.md)) | [stage/](stage/README.md) |
| Solution code | [shahid/](shahid/README.md) | |
| Trained models | [models/MANIFEST.yaml](models/MANIFEST.yaml) (`python -m shahid.models verify`) | |
| Business case (bonus) | [docs/BUSINESS_CASE.md](docs/BUSINESS_CASE.md) | |
| Integration contract | [docs/INTEGRATION.md](docs/INTEGRATION.md), JSON Schemas in [schemas/](schemas/) | |
| Shared learning across nodes | [docs/SHARING_PROTOCOL.md](docs/SHARING_PROTOCOL.md); three simulated nodes in the console's Collective view | |
| Goal-by-goal coverage of the brief | [docs/BRIEF_COVERAGE.md](docs/BRIEF_COVERAGE.md) | |

Team: [TEAM.md](TEAM.md). Submission index: [submission/README.md](submission/README.md). Explainer video:
[docs/media/shahid_explainer.mp4](docs/media/shahid_explainer.mp4).

## The problem

When the meters under one MV/LV transformer go silent, their data cannot say why. An outage needs a crew;
a communication failure does not. A meter on the transformer's low-voltage side still counts the energy
of customers whose data stopped. SHAHID decides only when this evidence is clear, abstains otherwise, and
leaves every crew dispatch to a person.

<img src="docs/brand/energy_balance.svg" width="100%" alt="The energy balance, illustrated. R is the transformer reading minus the reporting meters, compared with M, the expected use of the silent homes. Power lost: R is near zero, and a person approves any crew. Only data lost: R is near M; the verdict is provisional and re-checked on the stored readings. In between: SHAHID abstains and sends the evidence to a person with a sealed log entry. Illustration only, not measured values.">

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

Three ways to see the same pipeline:

| Surface | For whom | What is special |
|---|---|---|
| **Operator console** (`ui/app.py`, Streamlit) | the operator on shift | queues; approve, override, defer or escalate; the operator log and the shift report; live injection that recomputes a simulated day on demand ([ui/README.md](ui/README.md)) |
| **Offline web demo** ([web/shahid_demo.html](web/shahid_demo.html)) | anyone, no install | the replays, a "break the grid" game against SHAHID, a tamper test of the hash-chained log |
| **3D stage** ([stage/README.md](stage/README.md)) | a live pitch | the network in 3D with energy flowing out of the witness; it reads each replay through the console's own logic, so it shows the same class, evidence and route at every replay time |

The demo video of the working console is the short cut (Full HD, subtitled, SIMULATED throughout), uploaded with
the submission: it is built from source by `video/build.py --cut short` and not stored in the repository
([video/README.md](video/README.md) gives its sha256).

## How it works

<img src="docs/brand/pipeline.svg" width="100%" alt="The SHAHID pipeline in eight stages. Simulated world: truth (AC power flow), events (faults placed), observation (head-end view). Decision: detection (two hypotheses, abstention band), witness check. Accountability: routing (who acts), sealed log, JSON ticket hand-off. Labels reach only the evaluation side; every crew dispatch is a person's decision.">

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

The method has the four parts the proposal names: a **learned consumption model** (step 2), a **learned noise
model** (the normal transformer-to-meters gap and its spread, fitted on fault-free history), **probabilistic
reasoning with a physical constraint** (step 4: energy is conserved at the transformer) and **selective prediction**
(step 5). Details: [docs/METHOD.md](docs/METHOD.md) and [docs/policy_v1_2.md](docs/policy_v1_2.md). What the system
may do alone: [configs/escalation.yaml](configs/escalation.yaml) and [docs/ACTION_CATALOGUE.md](docs/ACTION_CATALOGUE.md).

### The decision rule, in equations

For a silent group $G$ with onset $t_0$, the evidence is summed over the window $W$ of intervals after the onset,
from observed data only (readings that have arrived by the decision time). This is the code of
[shahid/detect.py](shahid/detect.py) (`evidence` and `score`), written out:

```math
R \;=\; \sum_{t \in W} \Big[\, E_{\mathrm{T}}(t) \;-\; \sum_{i\ \mathrm{reporting}} E_i(t) \;-\; g_0 \;-\; \hat\mu_{\mathrm{other}}(t) \Big]
\qquad
M \;=\; \sum_{t \in W} \Big[\, \sum_{i \in G} \bar E_i(\mathrm{slot}\ t) \;+\; \rho_{\ell(t)}\,\delta \Big]
```

- $E_{\mathrm T}$ is the transformer meter; $g_0$ is the median transformer-to-meters gap over the recent fully
  reported intervals (line losses, unmetered load); $\hat\mu_{\mathrm{other}}$ estimates other meters that are merely
  late or lost at random.
- $\bar E_i$ is meter $i$'s mean over the same 15-minute slot of its history; $\delta$ is how far the group was from
  that history just before it went silent, carried forward with a decay $\rho_\ell$ fitted per lead time on
  fault-free data.

Two hypotheses, scored with Student-t likelihoods (the residuals are heavy-tailed):

```math
H_{\mathrm{outage}}:\; R \sim t_\nu\!\left(0,\ \sigma_O\right)
\qquad
H_{\mathrm{comms}}:\; R \sim t_\nu\!\left(M,\ \sigma_C\right),
\qquad
\sigma_C^2 \;=\; \sigma_O^2 + \sigma_M^2
```

$\sigma_O$ combines the gap noise, summed over the window as an AR(1) process, with the uncertainty of the other
missing meters; $\sigma_C$ adds the forecast uncertainty $\sigma_M$ of the silent group. Then

```math
\Lambda = \log t_\nu(R;\,M,\sigma_C) - \log t_\nu(R;\,0,\sigma_O),
\qquad
p = \operatorname{sigmoid}\!\big(\Lambda + \operatorname{logit}\pi\big)
```

```math
\text{verdict} =
\begin{cases}
\text{COMMUNICATION FAILURE} & p \ge 1-\alpha \\
\text{OUTAGE} & p \le \alpha \\
\text{UNCERTAIN, to a person} & \text{otherwise, or when } |M| \text{ is too small for the balance}
\end{cases}
```

$\nu$ and the prior $\pi$ are set by hand. The abstention band $\alpha$ was chosen on development validation data as
the setting that abstains least within fixed ceilings on missed outages, false outages and fault-free false
outages (DESIGN CHOICE). Every value is frozen in [results/detector_params.json](results/detector_params.json) and
hashed in [models/MANIFEST.yaml](models/MANIFEST.yaml); on a new network only the fault-free quantities are refitted.
$p$ is an **evidence strength, not a frequency**: [docs/METHOD.md](docs/METHOD.md),
[docs/LIMITATIONS.md](docs/LIMITATIONS.md).

### Architecture

Each stage of the pipeline is one module of [shahid/](shahid/README.md). The detector reads only what an operator
would have; the labels exist only on the evaluation side.

| Step | Module | What it does |
|---|---|---|
| Truth | `world.py`, `grid.py` | per-customer load diversity, power-flow time series and topology of the SimBench grid |
| Events | `scenario.py`, `episodes.py`, `inject.py` | outages and communication failures (and meter-side faults) placed into the simulated truth |
| Observation | `observe.py` | what a utility head-end would receive: meter error and quantisation, random loss, delays, and when each stored reading arrives |
| Detection | [detect.py](shahid/detect.py) | the frozen version 1 detector (above) |
| Witness check | `witness.py` | is the transformer meter fit to serve as the witness of this group? |
| Routing | [policy.py](shahid/policy.py) | escalation policy v1.2: who acts, when a communication-failure verdict is re-checked, when a case goes to a person |
| Record and log | [explain.py](shahid/explain.py) | the verdict record, the template explanation and the hash-chained log with its head anchor |
| Hand-off | `outbox.py`, `hooks/`, `runtime_hooks.py` | one JSON ticket per routed item (`schemas/ticket.schema.json`); runtime hooks for reading-consistency and drift flags |
| Labels | `evaluate.py` | episode-level scoring; never imported by the detector (`tests/test_no_leak.py`) |

`python -m shahid.run` runs the same pipeline on a utility's own files, behind an input guard that checks them
against the contract of [docs/INTEGRATION.md](docs/INTEGRATION.md) and reports unknown meters and timestamps.
Shared learning between three simulated nodes (`collective.py`, `bulletin.py`, `sharing.py`, `signatures.py`)
uses signed bulletins and accepts shared parameters tighten-only.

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

### Why physics, not pattern-matching

Replacing the transformer series by a copy shifted by seven days drops outage recall to 0.103 and raises missed
outages to 0.513 (C7-06): without the witness, there is no evidence. Trained classifiers missed more outages under
the same safety limits: 0.089 (logistic regression), 0.179 to 0.196 (gradient boosting), 0.232 to 0.250 (neural
network), against 0.036 for SHAHID (CLF-02). The comparison was run after the method was frozen and does not change
it ([docs/studies/classifier_comparison/README.md](docs/studies/classifier_comparison/README.md)).

### Built for ordinary smart-meter data

| SHAHID needs | SHAHID does not need |
|---|---|
| an energy meter on the low-voltage side of each transformer | second-by-second waveform or frequency data from every home |
| energy readings every 15 minutes, the interval SHAHID was evaluated at | new hardware in customers' homes |
| a link that eventually delivers the meters' stored readings | labelled outages to train on: the spreads are fitted on fault-free days |
| a person who approves every crew dispatch | a cloud service or a language model: explanations are templates |

## Safety and accountability by design

| Guarantee | Where it is enforced |
|---|---|
| The AI never dispatches a crew or contacts a customer | [configs/escalation.yaml](configs/escalation.yaml), `shahid/policy.py`, tests (check V6) |
| A confident "only data lost" verdict stays provisional and is re-checked against the stored readings | policy v1.2, [docs/policy_v1_2.md](docs/policy_v1_2.md) |
| Every decision is sealed in a hash-chained log with a separate head anchor | `shahid/explain.py`; verified in the console and in the web demo |
| Explanations are templates filled from the verdict record, never generated text | `shahid/explain.py` (check V8) |
| Labels are read only on the evaluation side | `tests/test_no_leak.py` (check V3) |
| Every number in a document traces to a result file, a command and a commit | [docs/CLAIMS_LEDGER.md](docs/CLAIMS_LEDGER.md), `shahid.check_numbers` |

## Engineering rigour

A claim is only as good as the machinery that checks it, so SHAHID treats its own documents as code under test.

| Layer | What it guarantees | Where |
|---|---|---|
| **Claims ledger** | every result in the documents and the paper traces to a ledger row (result file, command, commit); other numbers carry a reason | [docs/CLAIMS_LEDGER.md](docs/CLAIMS_LEDGER.md), [docs/number_allowlist.yaml](docs/number_allowlist.yaml) |
| **Number and table checks** | every judge-facing document (this README, READ_ME_FIRST, the docs, the report sections, the video storyboard) is checked against the ledger, and each ledger row against the result files and decision logs it cites | [check_numbers](shahid/check_numbers.py), [check_tables](shahid/check_tables.py) |
| **Stamped results** | every result file carries its commit, config hash and date; files are regenerated by their command, never edited | `shahid/stamp.py`, [results/README.md](results/README.md) |
| **Frozen models** | every fitted artefact has a hash, a loader and a model card, and can be refitted read-only | [models/MANIFEST.yaml](models/MANIFEST.yaml), `shahid/models.py`, `shahid/refit_check.py` |
| **Evaluation hygiene** | protocols committed before their runs; held-out and confirmatory grids never used for selection; no label leakage | [docs/process/protocols/](docs/process/protocols/), [docs/eval_protocol.md](docs/eval_protocol.md), `tests/test_no_leak.py`, `shahid/leak_audit.py` |
| **Reproducibility** | one command regenerates every result and figure, and the regenerated files are compared with the committed ones; seeds are fixed | `shahid/reproduce.py`, `shahid/verify_repro.py`, [docs/REPRODUCE.md](docs/REPRODUCE.md) |
| **Replays as regression tests** | the committed demo days are replayed in a scratch clone and must match by value, including the two documented failures, which must stay reproducible | `scripts/verify/scenarios.sh`, [configs/demo_scenarios.yaml](configs/demo_scenarios.yaml) |
| **Fresh-clone check** | the Quickstart below runs exactly as written in a clean clone | `scripts/check_quickstart.sh` |
| **Continuous integration** | the test suite on Ubuntu and Windows, Python 3.11 | [.github/workflows/tests.yml](.github/workflows/tests.yml) |
| **Self-tested checks** | each verification check is shown to catch a deliberate break | `scripts/verify/selftest.sh` |

Protocols written from now on are committed before their runs. The original git history is lost, so the order of the
earlier (Phase 1) runs cannot be proven from git: [docs/process/LOST_HISTORY.md](docs/process/LOST_HISTORY.md).
Negative results stay in: the documented failures are part of the demo, and [docs/LIMITATIONS.md](docs/LIMITATIONS.md)
lists every known weakness.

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

## Technology

| Area | Stack |
|---|---|
| Power-system simulation | [pandapower](https://www.pandapower.org/) (AC power flow) on [SimBench](https://simbench.de/) low-voltage networks |
| Numerics and statistics | NumPy, pandas, SciPy (Student-t likelihoods), numba, PyArrow, networkx |
| Baselines and comparisons | scikit-learn (Isolation Forest, logistic regression, gradient boosting, neural network) |
| Operator console | Streamlit (pinned in `requirements-ui.lock`) |
| Web demo and 3D stage | plain JavaScript, one offline HTML file each; the stage uses three.js, bundled by esbuild |
| Reports and figures | matplotlib, IEEE LaTeX |
| Integration | JSON Schemas for tickets and inputs ([schemas/](schemas/)) |
| Quality | pytest, the claims-ledger checks, GitHub Actions |

Versions are pinned in [requirements.lock](requirements.lock) and [requirements-ui.lock](requirements-ui.lock); reused
packages and their licences: [docs/REUSE.md](docs/REUSE.md).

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
| `schemas/` | JSON Schemas of the integration contract ([docs/INTEGRATION.md](docs/INTEGRATION.md)) |
| `docs/` | method, results, claims ledger, limitations, studies, process records ([index](docs/README.md)); README artwork in [docs/brand/](docs/brand/README.md) |
| `ui/`, `video/` | operator console ([ui/README.md](ui/README.md)), web demo source (`ui/web/`); videos, rebuilt from source ([video/README.md](video/README.md)) |
| `web/` | the offline web demo, one HTML file built by `python -m shahid.web_demo build` |
| `stage/` | source of the 3D presentation page, built from the same stored days ([stage/README.md](stage/README.md)) |
| `tests/`, `notebooks/`, `proposal/` | tests, executed notebooks, paper source |

Phase 1 paper: [SHAHID_Phase1_Proposal.pdf](SHAHID_Phase1_Proposal.pdf). Documents index: [docs/README.md](docs/README.md).

## Team and licences

Team: [TEAM.md](TEAM.md).

Code: MIT ([LICENSE](LICENSE)). Dataset: ODbL 1.0, derived from the SimBench database
([dataset/LICENSE.md](dataset/LICENSE.md)). Reused packages: [docs/REUSE.md](docs/REUSE.md). Figures and
tables contain information from the SimBench database, made available under the ODbL 1.0.

<br>

<div align="center">
<img src="docs/brand/footer.svg" width="100%" alt="SHAHID: the transformer meter is the witness. SIMULATED on SimBench. IEEE TSYP14 EnergyMind Tunisia, Phase 2.">
</div>
