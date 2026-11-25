# Audit findings: defects, errors and weaknesses, by severity

**Status.** Audit of 14 and 15 November 2026 on the checkout at `shahid-tsyp14-main` (a zip
extract at the start; by the end, a subfolder of a new git repository, see Section 7). Standard applied: what a panel of power-systems engineers and ML
researchers would say about a professional submission, with a STEG engineer in the room. Each
finding carries a severity, the file or document section, and whether it was **verified by running**
something or **inferred from reading**. Ledger identifiers refer to
[../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md). The run record is in Section 7. Nothing in the repository
was modified by this audit except the creation of this folder; the one result file the demo rewrites
(`results/demo_summary.json`) was restored to its committed content.

Severity: **CRITICAL** = can cost a Phase 2 win on its own; **MAJOR** = costs points or credibility
with a competent judge; **MINOR** = would embarrass, cheap to fix.

## 1. Critical

### C-01. Goal 1 is covered in depth for one slice and not at all for two named items

- **Where.** [../BRIEF_COVERAGE.md](../BRIEF_COVERAGE.md) Goal 1 rows; proposal Section V-A.
- **What.** The brief's Goal 1 names degraded sensors, biased readings and falsified readings. The
  repository reports degraded and biased as TESTED, NOT DETECTED (C8-01: at most 20% of single-meter
  gain, bias and noise faults; P2C-06: gain times 0.5 detected 0.3467 on rural2) and falsified as
  NOT ADDRESSED. Sensor drift and falsified readings, both named in instruction II.2 as injection
  classes, are not injected in any committed dataset.
- **Why critical.** A competitor with a crude per-meter residual monitor will look more complete on
  G1 than a team with a better method and an honest negative result. Phase 2 scores Technical
  Approach at 20 points.
- **Status.** Inferred from reading; the negative results themselves are verified by their result
  files. Fix: [05_FEATURE_PROPOSALS.md](05_FEATURE_PROPOSALS.md) F-04.

### C-02. The safe escalation policy exists only in study code; the runtime executes the table the team calls unsafe

- **Where.** `shahid/explain.py` (`escalate`, lines 85 to 100): a first-match over `configs/escalation.yaml` with no re-check and no gate. `ui/state.py` (`recheck_pending`): the console shows a countdown; nothing fires. `shahid/p2eval.py` (`policy`) and `shahid/cp12.py` (`policy`): the gate and the re-check, evaluated on records only. [../LIMITATIONS.md](../LIMITATIONS.md) items 16 and the "Implementation status" paragraph.
- **What.** Rule R3 (`handled_by: AUTOMATED`, confident communication verdicts up to 40 meters) is
  the only automatic action and still closes a wrong verdict automatically: the committed demo log
  shows the 8-meter outage called a communication failure with probability 0.996 handled by R3
  (C9-01; verified by reading `results/decision_log_demo.jsonl`). In the `showcase` replay, a 2-meter
  group at 15:15 is auto-closed by R3 (verified by running on `results/demo/showcase.json`). The
  measured fix (escalating gate: 9.7992 to 4.1516 human items per transformer-day on rural2, false
  outage verdicts 14.959 to 0.4986 per transformer-year, no silent closure, P2C-04) is not wired.
- **Why critical.** The brief's Goal 3 is "decides transparently when it can act alone"; the
  prototype's only autonomous act is the one the team measured as harmful and documented as unsafe.
  "Prototype Functionality" (10 points) is scored on what runs.
- **Status.** Verified by reading the code paths and by running the policy check above. Fix: F-01.

### C-03. Operator load under the registered table makes the product undeployable as submitted

- **Where.** CP10-T1 (10.23 and 11.34 human items per transformer-day at 1% loss; 65.71 and 67.83 at
  10%); P2C-04; BUS-02 (121.7 review hours per day for a 149-substation district at 5 minutes per
  item); [../BUSINESS_CASE.md](../BUSINESS_CASE.md) Section 6.
- **What.** More than 99% of human items come from one- or two-meter silences caused by ordinary
  data loss (CP10-T1). The business case says this plainly. A STEG engineer will read it as "this
  floods my control room".
- **Why critical.** It is the first question an operator asks, and the answer today is "the fix is
  in study code". With F-01 the answer becomes a measured number (4.1516) and a policy a judge can
  switch on during the demo.
- **Status.** Verified from result files cited by the ledger. Fix: F-01, then F-09 for the cost side.

### C-04. The method fails at Tunisia's reported non-technical loss level

- **Where.** [../process/AUDIT.md](../process/AUDIT.md) Section 10 (missed outage 0.122 at 5 kW, 0.241 at 10 kW load-shaped unmetered energy on a transformer averaging about 43.8 kW, C3-04); TN-H4 (fails on all three grids at 5 kW); `configs/business.yaml` records 19.7% network losses as a FACT and declares losses out of scope.
- **What.** Press reports of September 2026 put STEG's non-technical losses at about 7% of production
  ([03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md), Section 2.4). The 5% missed-outage limit breaks
  between 2 and 3 kW of load-shaped unmetered energy, that is 5 to 7% of mean transformer energy. The
  nominal case of every result (no unmetered energy) is therefore not the Tunisian nominal case, and
  "out of scope" does not neutralise the objection, because illegal connections are load-shaped
  unmetered energy whether or not SHAHID tries to detect them.
- **Why critical.** It is the most Tunisian objection available to a STEG judge and it is supported
  by the team's own numbers.
- **Status.** Verified from result files; the Tunisian figure is a secondary source. Fix: F-03.

### C-05. The integrity toolchain fails on the checkout a judge is most likely to have

- **Where.** `shahid/check_numbers.py` LEVEL 4 (`shahid/commits.py`), `tests/test_hygiene.py`.
- **What.** In this checkout (no `.git`), `python -m shahid.check_numbers` reports LEVEL 1 to 3 clean
  (6675 document numbers, 1162 ledger numbers, 1092 estimates, 0 unmatched) and then exits 1 because
  every cited commit is "missing" (44 ledger commits, 45 stamp commits). The README quickstart lists
  this command as the fourth step. `tests/test_hygiene.py` skips its three tests without git, so the
  hygiene checks are silently unverified in the same checkout.
- **Why critical.** A GitHub "Download ZIP" has no history; a shallow clone has no cited commits
  either. The repository's strongest claim ("every number traces to a commit") produces a red exit
  code on exactly the checkout a hurried judge uses, and the README does not warn.
- **Status.** Verified by running, twice: once without git, once inside the new repository described
  in Section 7 (fresh history, 0 of 44 commits found, exit 1). Fix: F-13 (report "not a git
  checkout" and exit 0 outside git; inside git, either push the original history with every cited
  commit, or re-stamp the results and the ledger against the new history and record the mapping;
  state the limit in the README).

### C-06. The submission repository nests the project one folder down, so nothing in the README works from its root

- **Where.** Repository root (`c:\Study\shahid-tsyp14-main`, remote `github.com/Israadaassi1/EnergyMind`): a 12-byte `README.md` and the project under `shahid-tsyp14-main/`. Tracked paths all start with `shahid-tsyp14-main/` except that root README. `.github/workflows/tests.yml` is therefore at `shahid-tsyp14-main/.github/`, not at the repository root.
- **What.** On GitHub a judge lands on a one-line README. Every quickstart command (`pip install -r
  requirements.lock`, `python -m pytest -q`, `python -m shahid.check_numbers`, `python -m shahid.demo`,
  `streamlit run ui/app.py`) fails from the root because the package, the configs and the result
  files are one level down. GitHub Actions ignores workflows that are not under the root `.github/`
  folder, so the CI badge story in [../REPRODUCE.md](../REPRODUCE.md) does not apply to this
  repository. The relative links inside the project's documents still work; the entry does not.
- **Why critical.** "Quality & Clarity of Deliverables" is 10 points and this is the first thing a
  judge touches. It is also a ten-minute fix: move the project to the root (one `git mv`), or make the
  root README the entry page with the subfolder path in every command.
- **Status.** Verified by running `git ls-files` and listing the root. Fix: week 1 of
  [06_ROADMAP.md](06_ROADMAP.md), before anything else is pushed.

## 2. Major

### M-01. The hash chain is tamper-evident only against partial edits

- **Where.** `shahid/explain.py` (`append_log`, `verify_log`), `ui/oplog.py`.
- **What.** Each entry hashes its content and the previous hash; there is no key, no signature and no
  external anchor. Anyone who can write the file can rewrite every entry and recompute the chain;
  `verify_log` will pass. The proposal calls the record "tamper-evident", which holds only for an
  attacker who cannot recompute SHA-256.
- **Status.** Inferred from reading the code. Fix: F-08 (per-entry signature, daily anchored head).

### M-02. Simulation choices that make the headline rates optimistic, listed in one place

- **Where.** `shahid/episodes.py` line 42 (onsets on 15-minute rows), `shahid/observe.py`
  (`delivery`: backlog always delivered after a link failure; transformer series never late, never
  missing), `configs/cp5_episodes.yaml` (durations 4 to 16 intervals), `docs/ASSUMPTIONS.md`
  (A-COMMS, A-TCOMMS, A-COMMS-DURATION, A-PREVALENCE, A-ZONES-REAL).
- **What.** (a) Every event starts on a reading boundary, so the partial-interval mechanism that
  hides outages at coarse intervals (CAD-L2) cannot occur at 15 minutes; the team itself labels the
  15-minute missed-outage rate "probably optimistic" (proposal Section XII). (b) Communication
  failures always deliver their stored readings afterwards; the provisional re-check's entire
  benefit rests on that (CP12-T2b: at 8 hours it never fires because no simulated failure lasts
  longer). (c) The transformer meter never fails; mode C is on a side branch. (d) Durations of 1 to
  4 hours are unsourced. (e) One event per transformer-day with a 40/60 mix; precision on episodes
  is not field precision, and fault-free false outages are 32 to 40 per transformer-year (CP10-T2),
  with P(real outage given an outage verdict) of 0.016 at one real outage per transformer-year.
- **Why major.** Each item is documented somewhere; none is a hidden flaw. The risk is a judge who
  finds one of them and concludes the rest is hidden too. Fix: one table in the Phase 2 report
  that lists all five with their mitigations; (a) and (b) are partly addressable by F-14
  (post-competition).
- **Status.** Verified from code and configs.

### M-03. Late stored readings of the silent group count as reported energy

- **Where.** `shahid/detect.py` (`evidence`, line 79: `known = A[off:tau] <= tau`, then `Tl[w] - np.nansum(Ek[w], 1)` at line 112 includes the group's own late readings); CAD-L1; finding 12; P2C-05.
- **What.** When a silent group's stored readings arrive inside the decision window, they enter the
  "reported" sum while M still expects them to be missing; the residual collapses and the verdict
  flips to outage. Rare at 15 minutes (1 of 21 cases, CAD-L1) and frequent at 30 and 60 minutes.
  Evidence version 2 fixed it but failed its confirmatory test for another reason (the minute-based
  silence rule, P2C-05) and was not adopted.
- **Status.** Verified by reading; rates from the cadence study. Fix: F-14 (post-competition); say
  it in the report as a known flaw of the registered method.

### M-04. The confident-wrong mechanism has a measured fix that is not in the runtime

- **Where.** EXP-01 (38-meter group, posterior 0.9992, wrong); P2C-02 (split by feeder: 4 wrong confident verdicts to 0 on the untouched grids, safe on both); `shahid/p2cache.py` (the split exists only as a cached "mode").
- **What.** The split is recommended "as a configurable option for utilities whose concentrators
  follow the feeders" (finding 16) but `detect.py` has no such option and the console has no switch.
  Its price (random-meter communication failures abstained 0.973 of the time, P2C-02) is known.
- **Status.** Verified from result files and code. Fix: a `split_by_feeder` option in the policy
  layer or in `detect_v12` (fold into F-01 or F-03, about 4 hours).

### M-05. Shared learning is the weakest component against the brief's weighting

- **Where.** `shahid/p8_shared.py`; P2D-10; proposal Section VIII; [../EXTENDED_REPORT.md](../EXTENDED_REPORT.md) "Collective defence".
- **What.** The brief's Goal 4 lists three things to share (anomaly patterns, calibration insights,
  relevant knowledge) and a privacy design. SHAHID has: a privacy table (good), a negative result on
  calibration sharing (honest, and in practice a reason not to share), and PROPOSED text for the other
  two. There is no protocol document, no message schema, no second node, no coordinator code. The
  brief allows a documented design, so this is not a compliance failure; it is the component where a
  competitor can most easily look stronger with a day's work.
- **Status.** Verified by reading (the `grep` for a protocol document found none). Fix: F-05.

### M-06. Mid-range confidence is not a probability and the screen says so only in small print

- **Where.** P2D-09 (expected calibration error 0.494 over 6210 held-out silent groups; 0.043 on the 440 labelled episodes); `ui/panels/situation.py` ("current evidence strength, not validated accuracy"); `ui/panels/detail.py` ("Probability of a communication failure").
- **What.** The evidence card's headline label is "probability of a communication failure"; for
  abstained items that number is a 50/50-prior posterior that overstates the outage chance by an
  order of magnitude on fault-free data. The rail card has the caveat; the hero card does not.
- **Status.** Verified from the result file and the screenshot in `docs/figures/console_situation.png`.
  Fix: relabel the hero card ("evidence strength"); F-07 for a display-only calibrated number.

### M-07. The explanation text is not operator language, and nobody outside the team has read it

- **Where.** `shahid/explain.py` (`explain`); `docs/process/people_study/booklet_1.md`; protocol 07b (RESULTS PENDING).
- **What.** Examples from the committed demo run (verified by running `python -m shahid.demo`):
  "stopped reporting at 2016-01-28 04:15:00" (seconds, no weekday), "Over the 2 intervals checked"
  (intervals, not minutes), "visible share -0.01", "The transformer still shows -3.71 kWh that no
  reporting meter accounts for" (a negative amount of unexplained energy, physically meaningful but
  unexplained to the reader), "by method bayes". The faithfulness test is excellent; the text is
  for the team. The people study would measure this and has not been run.
- **Status.** Verified by running. Fix: F-06 first (as registered), then a template revision after
  the study, documented as a change.

### M-08. The console's resolution-limit warning fires on almost everything, including the demo's own headline outage

- **Where.** `ui/panels/detail.py` (`resolution`, lines 43 to 49 and 120 to 124); `results/demo/showcase.json`; `results/cp10.json` (`boundary.cp6_nominal.snr.x90_logistic` = 6.13).
- **What.** Recomputing the card's SNR for every group of the `showcase` day (verified by running):
  16 of 18 groups are "below the measured resolution limit", including the 37-meter feeder outage
  at 06:15 (SNR 3.54, posterior 0.0026, decided, correct) and the 20-meter concentrator failure at
  09:45 (SNR 2.26, posterior 1.0, decided, correct). The committed screenshot
  `docs/figures/console_queues.png` shows the warning under the outage verdict. A judge watching the
  demo sees a confident, correct, 37-meter outage labelled "treat with extra care". The CP10 limit
  was fitted on episodes across cells and is a population statement; the card applies it to single
  decided groups whose own posterior already encodes the evidence.
- **Status.** Verified by running. Fix: show the warning only on abstained or low-margin items, or
  replace it with the margin to the band edge; 2 hours.

### M-09. The business case has no price in it

- **Where.** `configs/business.yaml` (every `unit_costs` value except the minimum wage is null); [../BUSINESS_CASE.md](../BUSINESS_CASE.md) Section 6.
- **What.** Every one-off line is a formula; the recurring cost is a lower bound at the legal minimum
  wage of 2.713 TND per hour (BUS-06), which no grid operator earns. There is no benefit column
  (avoided truck rolls priced). The bonus point for "budget, solution implementation, production,
  continuous training, integration and deployment cost" is at risk, and the "Impact" third of the
  presentation has no number a judge can remember.
- **Status.** Verified by reading the config. Fix: F-09.

### M-10. Python version is not pinned and the environment story has a gap

- **Where.** `requirements.lock` (no Python pin), no `pyproject.toml` or `setup.py`, `README.md` ("Python 3.11"), `.github/workflows/tests.yml` (3.11), result stamps (3.11.7).
- **What.** This audit installed the lock on Python 3.13.5 (the only interpreter on the machine)
  without error, the demo reproduced DEMO-01 exactly (200 decided correctly, 139 abstained, 1 wrong,
  0 undetected), and the test suite result is in Section 7. Nothing declares the supported range;
  `python -m shahid.x` relies on the working directory being the repository root; Streamlit is
  outside the lock. The CI file's header comment says "NOT RUN until the branch is pushed" while
  [../REPRODUCE.md](../REPRODUCE.md) says the private CI passed on Ubuntu and Windows.
- **Status.** Verified by running (install, demo). Fix: F-13.

### M-11. Two studies cited in the headline results cannot be re-run from the main branch

- **Where.** [../tunisia/README.md](../tunisia/README.md) ("The code (`shahid.tunisia`, `shahid.deploy`) is not part of this branch"); [../studies/reporting_interval/README.md](../studies/reporting_interval/README.md) ("branch `cadence-study`"); ledger rows TN-* and CAD-* ("not on this branch").
- **What.** The reporting-interval limit (CAD-4) is in the README's limitations and in the video; the
  deployment modes (TN-H1 to TN-H3) are the whole Tunisia answer. A judge who clones `main` cannot
  reproduce either; a judge who downloads the zip cannot even see the branches. The cadence study's
  protocol was also "written before the run but not committed before it" (its own README).
- **Status.** Verified by reading (the modules are absent from `shahid/`). Fix: F-13.

### M-12. Fault-free false outage verdicts contradict the "0.000 false-outage rate" headline for a field reader

- **Where.** README results table ("False-outage rate 0.000"); CP10-T2 (40.1 and 32.1 fault-free false outage verdicts per transformer-year); CP12-T3 (base-rate effect).
- **What.** The two numbers measure different things (labelled communication failures called
  outages, against outage verdicts on fault-free data) and the documents explain it. The README
  table shows only the first. A field engineer reads "zero false outages", then finds "about 40 per
  transformer-year" three documents later.
- **Status.** Verified from result files. Fix: add the fault-free column to the README table and
  to the headline slide, with the gate's value next to it (0.4986 per transformer-year on rural2,
  P2C-04).

### M-13. The transformer meter prerequisite is unverified and the pitch has no plan B

- **Where.** P7 (ASSUMPTIONS), TN-H2 (UNSUPPORTED for 0.997 of episodes without it), [03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md) Section 2.2 (no public evidence, searched twice).
- **What.** The method has no fallback: without the series it abstains on everything. The business
  case prices the meter as a formula. If STEG's answer is "no, and not planned", SHAHID is a proposal
  for a measurement campaign, not a trust layer.
- **Status.** Verified from result files and the evidence review. Fix: say it in the first minute of
  the pitch as the prerequisite, price it (F-09), and show that the console says UNSUPPORTED rather
  than guessing (F-13 port of mode C).

### M-14. Half-hour readings are "inconclusive" and hourly readings are unsafe; STEG's interval is unknown

- **Where.** CAD-4 (missed outage 0.006, 0.036, 0.245 at 15, 30, 60 minutes); `shahid/detect.py` (96 slots per day hard-wired); `shahid/detect_v2.py` (interval-general, not adopted).
- **What.** If STEG's load profile is hourly, the registered method is outside its envelope by the
  team's own test, and the interval-general version failed its confirmatory batch (P2C-05).
- **Status.** Verified from result files. Fix: none buildable before the deadline beyond stating it;
  F-14 post-competition. Ask STEG (Q-08).

### M-15. The committed demo decision log is stale relative to the escalation configuration

- **Where.** `results/decision_log_demo.jsonl` (rule id `R3-confident-comms`), `configs/escalation.yaml` (rule id `R3-confident-comms-provisional`, added in CP10).
- **What.** The log that the README's `python -m shahid.demo` reads as "the documented failure" was
  written before R3 was made provisional; its escalation field names a rule that no longer exists in
  the configuration. The hash chain still verifies, so nothing is wrong with the chain; the record
  misdescribes the current policy.
- **Status.** Verified by reading the file (run record, Section 7). Fix: regenerate with
  `python -m shahid.explain` after F-01 and update ledger row C9-01's commit.

### M-16. Simulated load-shaped unmetered energy keeps flowing during outages

- **Where.** `shahid/scenario.py` (`simulate`: `u = unmetered_kwh(cfg["world"], w["lp"])`, then
  `t_true = trafo_kwh(truth) + u`); `shahid/world.py` (`unmetered_kwh` uses the baseline load `lp`).
- **What.** Unmetered energy is computed from the world's baseline load and added after the power
  flow, so it ignores physical events. During an outage it continues at full value, as if every
  unmetered load sat upstream of the opened line. That is right for public lighting or upstream
  theft and wrong for illegal connections behind the customers who lost supply. The failure under
  load-shaped unmetered energy (C-04) is measured under this one placement only, and the direction
  of the effect of the other placement on the missed-outage rate is not obvious.
- **Why major.** It is the mechanism behind the most Tunisian objection, and any fix (F-03) must be
  tested under both placements or a STEG judge can ask which one was simulated.
- **Status.** Verified by reading the code; its effect on the published cells is not measured. Fix:
  a "distributed" placement option, specified in [10_PROTOCOL_DRAFTS.md](10_PROTOCOL_DRAFTS.md)
  (draft 11).

### M-17. No untouched grid is left for a Phase 2 confirmatory test

- **Where.** Protocol 00 Section 2; protocol 05; `results/cp1_simbench_facts.json`.
- **What.** All five usable scenario-0 SimBench LV grids have produced detector outcomes. Any
  Phase 2 method change (F-03) or new detector (F-04) can only be confirmed on partly new data. The
  best remaining option is the storage-free scenario-1 variants of urban6 and rural2 (same
  topology, different loads and PV), which must be labelled as such.
- **Status.** Verified from the grid facts and the protocol record. Plan:
  [10_PROTOCOL_DRAFTS.md](10_PROTOCOL_DRAFTS.md), Section 0.

## 3. Minor

| # | Finding | Where | Status |
|---|---|---|---|
| m-01 | `pandas` FutureWarning in `demo_day.py` (`pivot_table` on a categorical) is documented but unfixed; a future pandas changes the result | [../LIMITATIONS.md](../LIMITATIONS.md) item 28 | inferred |
| m-02 | `docs/COMPLIANCE.md` is marked superseded yet stays in the checker's `DOCS` list and the docs index | `shahid/check_numbers.py` line 21; `docs/README.md` | verified by reading |
| m-03 | README results table mixes three- and four-decimal rates in one column (0.723 against 0.6705) | `README.md` | verified by reading |
| m-04 | The number checker cannot catch a wrong two-decimal rate (CHK-01: 100% of random two-decimal numbers match); the documents say so, a judge may not read that far | `results/checker_limits.json` | verified from the file |
| m-05 | `tests/test_hygiene.py` passes vacuously (skips) outside git | `tests/test_hygiene.py` line 15 | verified by reading |
| m-06 | The console's latency tile shows "6 int" (intervals), not minutes | `ui/panels/situation.py` line 45; screenshot | verified from the screenshot |
| m-07 | The showcase day's abstention tile reads 75% (6 of 8 groups); it is a constructed day and the tile needs narration | `docs/figures/console_situation.png`; A-UI-SHOWCASE | verified from the screenshot |
| m-08 | Notebook 02 has three code cells and reads as a stub next to the rest | `notebooks/02_outage_vs_comms_walkthrough.ipynb` | verified by reading cell counts |
| m-09 | The proposal is an anonymous submission; the Phase 2 report needs author names if allowed (Q-04) | `SHAHID_Phase1_Proposal.pdf` | verified by reading |
| m-10 | Two study READMEs cite SHA-256 file hashes and modification times as provenance because the protocol was not committed before the run | [../studies/reporting_interval/PROVENANCE.md](../studies/reporting_interval/PROVENANCE.md) | verified by reading |
| m-11 | `docs/literature/REVIEW.md` leaves two trust references unquoted ("quotes not yet fetched") and one search returned HTTP 403 | [../literature/REVIEW.md](../literature/REVIEW.md) | verified by reading |
| m-12 | The hardware bench parts list is "STILL PENDING (team)" since the proposal | [../PRELIMINARY_DESIGN.md](../PRELIMINARY_DESIGN.md), placeholders table | verified by reading |
| m-13 | The operator log is written inside `ui/` rather than under `results/` or a runtime folder; fine for a preview, odd for a product | `ui/app.py` line 24 | verified by reading |
| m-14 | Streamlit 1.65-specific calls (`st.html`, `bind="query-params"`, `st.metric(chart_data=...)`) tie the console to one version that is outside the lock file | `ui/app.py`, `ui/panels/situation.py` | inferred |
| m-15 | Three "ponytail" and "shortcut" comments remain in the source (`world.py`, `demo_day.py`); harmless, but a judge will ask what they mean | `shahid/world.py` line 18, `shahid/demo_day.py` line 52 | verified by grep |

## 4. Technical correctness: what was checked and found sound

For balance, the things a hostile reviewer would try and that hold up (all verified by reading the
code, some by running):

- **Leakage.** `detect.py` imports only numpy, pandas and scipy, reads four observed and context
  tables, and never names truth or labels; `tests/test_no_leak.py` guards `open`, `read_parquet` and
  `np.load`. The leak audit's controls are convincing: a transformer series shifted by seven days
  drops outage recall from 0.641 to 0.103 (C7-06). The decisions come from the transformer physics.
- **Decision-time semantics.** Evidence arrays are masked by arrival time at every decision time
  (`known = A <= tau`); history uses earlier rows only; the backlog arrives after the decision.
- **Hold-out discipline.** Thresholds frozen (`results/detector_params.json`, 6 October) before the
  held-out run (7 October); five grids, two of them never used for any detector outcome before the
  confirmatory batch; protocols committed before runs (00 to 10). The development grid's "test weeks"
  are correctly labelled as held-out period only.
- **Evaluation matching.** One registered rule (same onset, Jaccard at least 0.5) for every table
  after CP12; the earlier onset-only rule was retired with its changed numbers listed.
- **Baselines.** Four structural and energy baselines plus an Isolation Forest, all on identical
  inputs, and a supervised comparison with ablations, seeds, a shuffled-label control and Platt
  calibration under the same safety rule (CLF study). The naive baseline is reported as better on
  balanced score (0.832 against 0.712, AUDIT Section 2), which is the opposite of cherry-picking.
- **Calibration honesty.** Reliability measured at the extremes (C7-05) and over all silent groups
  (P2D-09), with the unfavourable result reported.
- **Energy conservation.** Verified to about 1e-8 MW at the truth level (`tests/test_balance.py`);
  the outage re-solve against naive subtraction differs by 0.18% at the median (C3-01).
- **Number integrity.** LEVEL 1 to 3 pass in this checkout (Section 7); every table of the proposal
  matches verbatim (205 numbers, 0 unmatched).

## 5. The four components, weighed

| Component | Depth today | Brief weight | Verdict |
|---|---|---|---|
| G1 detection | Deep on one slice (silent groups), measured on five grids; negative results on the rest | the longest list of items in the brief | **Second weakest by breadth.** The depth is the project's identity; the breadth gap is cheap to narrow (F-04) |
| G2 confidence and explanation | Probability, faithful template, hash chain, calibration measured | four items, all addressed | Strongest by implementation; weakest by validation (no reader outside the team, M-07) |
| G3 escalation and governance | Table, measured harm, console preview, trust devices | four items | Strong on paper, **weak at runtime** (C-02, C-03): the measured safe policy is not what runs |
| G4 shared learning | Privacy table, one negative proof of concept, proposed items | three items plus privacy; design-only allowed | **Weakest.** Nothing runs between two nodes; no protocol document (M-05) |

Relative to how the brief weights them (four goals of roughly equal prominence, with G1 carrying the
longest list), the order of risk is G4, then G3 at runtime, then G1 breadth, then G2 validation.

## 6. Product and demo, as a judge with ten minutes

- **Minute 0 to 2 (README).** Clear, honest, with a results table and a video thumbnail. The
  quickstart's fourth command exits 1 in a zip checkout (C-05). The results table omits the
  fault-free false-outage column (M-12).
- **Minute 2 to 5 (explainer video, 88 s).** Good: one idea, one chart, one results card, every
  number traced in the storyboard. The hook ("34 meters go silent") and the witness metaphor land.
- **Minute 5 to 9 (console).** Launches, answers on its port, renders every view headless (Section 7).
  The screen is polished and control-room-like. Three things a judge will notice: the amber
  "SIMULATED REPLAY" chip (good), the 75% abstention tile on the opening day (m-07), and the
  resolution-limit warning under a confident correct outage (M-08). Approving an item grows the chain;
  the tamper test is convincing. Nothing arrives; nothing is live (C-02).
- **Minute 9 to 10 (docs).** About 700 kB of Markdown and a 62 kB ledger. There is no two-page
  entry point; `docs/README.md` is an index of 25 documents. A judge who opens `CLAIMS_LEDGER.md`
  first will respect it and not finish it.
- **Demo path for the pitch.** The short cut (2:54) is well built around the showcase day. The
  honest twist (a wrong verdict, flagged fast approval, tamper test) is a strength to keep. It needs
  the live path (F-02) to stop being a recording of a replay.

## 7. Engineering quality and run record

**Environment.** Windows 11, Python 3.13.5 (the only interpreter present; the repository targets
3.11), a fresh virtual environment from `requirements.lock` plus `streamlit==1.65.0`. Install
succeeded with no resolver error. `SHAHID_WORKERS=2`.

| Command | Result | Notes |
|---|---|---|
| `pip install -r requirements.lock streamlit==1.65.0` | OK | numpy 2.4.6, pandas 2.3.3, pandapower 3.5.5, numba 0.68.0, streamlit 1.65.0 |
| `python -m shahid.check_numbers` | **exit 1** | LEVEL 1: 6675 numbers, 0 unmatched. LEVEL 2: 1162, 0 unmatched. LEVEL 3: 1092 estimates, 0 violations. Allowlist: 63 entries, all tagged. LEVEL 4: 0 found, 44 ledger and 45 stamp commits missing because the checkout has no git history (C-05) |
| `python -m shahid.check_tables` | exit 0 | 7 tables, 205 numbers, 0 unmatched |
| `python -m shahid.demo` | exit 0, about 30 s | Four explanations printed; whole-year count 200 / 139 / 1 / 0 equals DEMO-01 exactly on Python 3.13. The rewritten `results/demo_summary.json` was restored to its committed content |
| `streamlit run ui/app.py --server.headless true` | OK | HTTP 200 on its port after 2 s, health endpoint "ok", no warning in the log; server stopped afterwards |
| `python -m pytest -q` | see below | run with `SHAHID_WORKERS=2` on Python 3.13 |

**Test suite.** `python -m pytest -q` with `SHAHID_WORKERS=2` on Python 3.13.5: **63 passed, 1 failed,
20 warnings, 350.7 s**. The one failure was `tests/test_hygiene.py::test_internal_markdown_links_resolve`,
caused by this audit itself: files in `docs/phase2/` linked to `02_AUDIT_FINDINGS.md` before it was
written, and the hygiene test saw them because the working copy had been placed under a git
repository during the audit (Section 7, "Git state"). Re-running `tests/test_hygiene.py` and
`tests/test_numbers.py` after every file of this folder existed: **9 passed**. No test of the
simulator, detector, explanations, console or number integrity failed on Python 3.13. The slowest
tests are the simulator-backed ones (`test_phase2.py`: 109 s and 92 s; `test_smoke.py`: 62 s). The 20
warnings are two `RuntimeWarning: Mean of empty slice` in `shahid/detect.py` (lines 85 and 90, empty
same-slot history at the start of a short scenario) and the documented pandas `FutureWarning` in
`shahid/demo_day.py` (m-01).

**Git state (changed during the audit).** The audit started in a checkout with no git history
(`git rev-parse` failed). Partway through, the working copy became a subfolder of a new repository at
the parent directory, with three commits dated 14 November 2026 and a remote at
`github.com/Israadaassi1/EnergyMind`. That repository's history is fresh: the checker still finds 0 of
the 44 ledger commits and 45 stamp commits (verified by re-running `check_numbers` under it; exit 1).
This is the Phase 2 submission repository as far as the audit can tell, so C-05 applies to it
directly, and the layout finding C-06 was added on that basis.

**Code structure.** Flat package of 80 modules, one entry point per study (`python -m shahid.<stage>`),
every result stamped, every number checked. Study modules outnumber product modules about five to
one, which is right for Phase 1 and wrong for a product: the detector (`detect.py`, 248 lines),
explanations (`explain.py`, 156 lines) and the console (`ui/`, about 1200 lines) are the product;
the rest is evidence. Phase 2 should add a `policy.py` and a `live.py` and leave the studies alone.

**Tests.** 14 files; the valuable ones are the no-leak guard, the explanation faithfulness test, the
chain tamper test, the frozen-equality tests for every new code path (`test_phase2.py`,
`test_lr_band.py`) and the headless console tests. There is no test of `escalate` beyond one rule
and no test that the configuration's rule set matches the documents (M-15 would have been caught).

**Reproducibility.** Strong on the main branch (177 of 178 files identical in a fresh clone,
CP11-REPRO2); broken for the two side-branch studies (M-11); dependent on git history for the
integrity checker (C-05).

**Dependency hygiene.** Full lock, licences registered in [../REUSE.md](../REUSE.md), dataset under
ODbL with attribution; Streamlit outside the lock by decision 0006 (defensible, but the console is
now a deliverable, so it belongs in the lock or in a second lock file).

**What would embarrass the team if a judge cloned the repo.** The red exit of the quickstart's
fourth command (C-05); the stale rule name in the demo log (M-15); the two missing study modules
(M-11); the "ponytail" comments (m-15); a `docs/COMPLIANCE.md` that says it is superseded (m-02).
Everything else a judge finds is already written down by the team, which is the repository's best
quality.

## 8. Numbers in this folder that the checker cannot trace

`python -m shahid.check_numbers --doc` was run on every file in `docs/phase2/`. The unmatched tokens
are, by file: dates and years (2004, 2017, 2020 to 2035), article identifiers inside URLs, Tunisian
facts from the sources cited in [03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md) (for example 19.7, 164,
528, 630, 230), the Python version 3.13 of this audit's environment, the checker's own counts and the test
suite's run time quoted in this file (6675, 350.7), source line counts (248, 230), and 175 (a sum of
effort estimates in [05_FEATURE_PROPOSALS.md](05_FEATURE_PROPOSALS.md)). No measured result of the project
appears among them; every result number in this folder is next to its ledger identifier. The files
are not in the checker's `DOCS` list, so the repository's `check_numbers` and `check_tables` and the
test suite are unaffected by them (verified: Section 7 was run after this folder was created).
