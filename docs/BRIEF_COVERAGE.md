# Brief coverage: EnergyMind Tunisia brief → this repository

One row per item of the challenge brief. Everything measured is **SIMULATED** on German SimBench
low-voltage grids; there is no utility data, no Tunisian data and no hardware. Ledger IDs refer to
[CLAIMS_LEDGER.md](CLAIMS_LEDGER.md). Every number below is a ledger value.

**Status words.**

| Status | Meaning |
|---|---|
| IMPLEMENTED+MEASURED | code exists and a stamped result is recorded |
| TESTED — NOT DETECTED | a detector was implemented and measured; it does not detect the item (negative result) |
| TESTED — NOT USEFUL IN SIMULATION | implemented and measured; the simulated signal carries no usable information |
| IMPLEMENTED | code exists; no measurement of the brief's criterion |
| DESIGN-ONLY | a written design exists ([PRELIMINARY_DESIGN.md](PRELIMINARY_DESIGN.md), the extended report); nothing built |
| OUT OF SCOPE | deliberately excluded, with the reason |
| NOT ADDRESSED | nothing exists |

## Goal items A1.1 to A4.6: what is built, and how a juror checks it (T37, 1 Dec 2026)

Derived from the repository after T26 to T36 were merged, not from the earlier plan. Everything is **SIMULATED**.
Every check below is a command or file key that was run or opened when this table was written, except where it says
"console": console steps were not clicked through here; the headless render tests named beside them were run. Commands
run from the repository root.

| Status | Meaning |
|---|---|
| BUILT | merged, tested, reachable from `ui/app.py` or `python -m shahid.demo` |
| BUILT-STUDY | measured by study code; not on the runtime path |
| PARTIAL | part of the item is built, the rest is named in the row |
| DESIGN-ONLY | a written design exists; nothing built |
| CUT | decided not to do, with the reason |

CONSTRUCTED evidence (the `all_paths` day, EXP-04) shows that a path fires; it never gives a rate. The explanation
metrics of protocol 15 measure faithfulness, counterfactual presence and readability; they do not measure
usefulness. The tighten-only guard widens intervals; it does not guarantee fewer outage verdicts.

| Item | How a juror checks it | Ledger | Status |
|---|---|---|---|
| A1.1 Grid event or data problem | `python -m shahid.demo`; console: scenario `feeder_outage_morning`, then `concentrator_comms` | CP12-T5, DEMO-01, P2C-01 | BUILT |
| A1.2 Drift | `results/p12/dev.json`, keys `E2_E5_by_setting` (`drift_*`) and `hypotheses` (`H12b_*`): drift is a measured negative; the runtime drift flag (T44) repeats this negative result in every flag text | P12-02, P12-03, P12-05 | BUILT-STUDY |
| A1.3 Bias: offset, gain, under-reporting | `results/p12/dev.json`, `E2_E5_by_setting` (`offset_*`, `gain_*`); classes in `docs/anomaly_generation.md`; small biases mostly not detected | P12-02, P12-05, P2C-06 | BUILT-STUDY |
| A1.4 Replay and frozen readings | console: scenario `all_paths`, lane Meter health; `python -m pytest -q tests/test_ui_meter_health.py`; rates in `results/p12/dev.json` | P12-02, P12-03 | BUILT (rules R1 and R2) |
| A1.5 Witness fault gives "unsupported" | `python -m pytest -q tests/test_witness.py`; console: `all_paths` day, item "Unsupported". Development-only, no measured detection rate | C6-04 (related stress), EXP-04 (path) | BUILT |
| A1.6 Meter health in policy, log and console | console: lane Meter health on `all_paths`, then the Audit view (Verify chain); `python -m pytest -q tests/test_ui_meter_health.py`. M1 and M2 also run at replay time as a flag only (`shahid/hooks/t44_drift.py`, kind `drift_flag`, lane Runtime flags) when a scenario's runtime config sets `drift_monitor` and its world holds the minimum history of `t44_drift.min_weeks`; never on the committed 15-day days, so no stored day shows it; `python -m pytest -q tests/test_t44_drift.py` | P12-01 to P12-06, EXP-04 | PARTIAL |
| A1.7 Upstream and planned shedding | console: `all_paths` day, item "Upstream item". It cannot tell a planned cut from a fault on its own. An announced planned-work entry (runtime key `planned_work`) sends a silent group whose meters are all announced, with its onset in the announced window, to the lane Planned work (inform only, rule P-planned-work, T43), unless the detector calls it a communication failure, which keeps its re-check; the announcement is a runtime config entry, not a real feed, and no rate is measured: `python -m pytest -q tests/test_t43_consistency.py` (`docs/ACTION_CATALOGUE.md`, H2) | EXP-04 (path) | PARTIAL |
| A1.8 Classes documented, not-modelled stated | `docs/anomaly_generation.md`, the class table and "Not modelled" | none | BUILT |
| A1.9 Demand surge or bad reading | console: scenario `surge_or_bad_reading` (a CONSTRUCTED day), lane Runtime flags: the reading ten times too high is flagged by rule V2, the demand surge is not; the bad reading also tips a concurrent one-meter communication failure to a wrong outage verdict, still handed to a person (a negative result, kept: `docs/LIMITATIONS.md` item 34); `python -m pytest -q tests/test_t43_consistency.py`. A path, never a rate; a demand surge, not a voltage transient | none | BUILT (CONSTRUCTED) |
| A2.1 A strength on every event | console: every item card shows an evidence strength, except items whose verdict is withheld; `python -m pytest -q tests/test_ui_panels.py` | C7-05, P2D-09 | BUILT |
| A2.2 Meaning of the score | console: situation panel ("a score, not a frequency"); calibration limit in P2D-09 | P2D-09 | BUILT |
| A2.3 Template explanation per event type | console: item card; `python -m pytest -q tests/test_explain.py tests/test_demo_route.py` | C9-01, C9-03 | BUILT |
| A2.4 Counterfactual | console: item card, "What would change the call"; `python -m pytest -q tests/test_explain.py`; the demo prints one | P15-02 | BUILT |
| A2.5 Anchored log | console: Audit view, Verify chain, then the tamper test; `python -m pytest -q tests/test_ui_oplog.py`. The head anchor is unsigned and sits next to the log, so whoever can write both files can truncate the tail undetected (LIMITATIONS item 37) | C9-01 | BUILT |
| A2.6 Explanation quality | `python -m pytest -q tests/test_p15.py`; `results/p15/explain_quality.json`. Faithfulness, counterfactual share, readability: not usefulness. The people study is CUT (no outside participants before the numbers freeze) | P15-01 to P15-03, development-only | BUILT-STUDY; people study CUT |
| A3.1 One authority source | `configs/escalation.yaml`, `configs/policy_v1_2.yaml`; `python -m pytest -q tests/test_policy.py` | P11-01 | BUILT |
| A3.2 What runs is what was measured | `python -m pytest -q tests/test_ui_scenarios.py -k recheck` | P11-09, P11-16, P11-18 | BUILT |
| A3.3 Situations H0 to H6, HU; never dispatches | `docs/ACTION_CATALOGUE.md`; `python -m pytest -q tests/test_policy.py -k "dispatch or never_automated or h5"`. H0 has no detector; H1 is limited to outages | P11-01, P11-12, P11-19 | PARTIAL |
| A3.4 Approve, override, defer, escalate, logged | console: item card buttons, then the Audit view; `python -m pytest -q tests/test_ui_oplog.py` | C9-01 | BUILT |
| A3.5 Over-trust | console: Trust view (fast-approval flag, audit sample, approving a fits-neither item); the effect is not measured | none | BUILT (devices) |
| A3.6 Under-trust | console: Trust view (overriding strong evidence, track record behind the evaluation switch); the effect is not measured | none | BUILT (devices) |
| A3.7 Load against time to a person | report table `tab:tradeoff`; `results/p14/tradeoff.json`, `families.cp5/table.recheck_curve`; `results/p11/policy_eval.json`, `families.cp5.human_items_per_transformer_day`. The Phase 1 promise of 1.93 is not met | P11-09, P11-10, P11-16, P11-17, P11-21, P11-24, TRD-01 to TRD-06 | BUILT-STUDY |
| A3.8 Every path on one day | console: scenario `all_paths`, cursor to 23:45; `python -m pytest -q tests/test_ui_scenarios.py -k all_paths`. A constructed day: a path, never a rate | EXP-04 | BUILT (CONSTRUCTED) |
| A4.1 Shared, local, why | `docs/SHARING_PROTOCOL.md` section 1; report table `tab:sharing`; proof of concept `results/p8/shared.json` (negligible gain); three simulated nodes exchange only signed bulletins through a shared folder: `python -m shahid.collective poisoned` (also `honest`, `tampered`, `privacy`); console view Collective; `python -m pytest -q tests/test_collective.py`. A demonstration, not a measurement | P2D-10 | BUILT (three simulated nodes, files) |
| A4.2 Privacy basis, what stays local | `docs/SHARING_PROTOCOL.md` sections 1 and 5: readings and identifiers never leave the node; the law in force is Organic Law no. 2004-63 of 27 July 2004 (French text on the statistics institute's site, ins.tn); the bill the proposal cites was in committee on 20 May 2026 and its adoption is not confirmed; the INPDP site and the Journal Officiel reference were not reachable, and no compliance claim is made (section 5 of the sharing protocol) | none | PARTIAL |
| A4.3 Schema and privacy test | `python -m pytest -q tests/test_bulletin.py`; `schemas/bulletin.schema.json`; the coordinator excludes a bulletin carrying a meter id (`python -m shahid.collective privacy`) | none | BUILT (file transport) |
| A4.4 Tighten-only in code | `python -m pytest -q tests/test_sharing.py`; `results/p13/tighten.json`. Used by the poisoning study and by every node of the Collective view (`tests/test_collective.py`: no node's interval narrows, also under a poisoned bulletin with a valid key). It widens intervals; it does not promise fewer outage verdicts | P13-06 to P13-09 | BUILT |
| A4.5 Robust aggregation, its limit, parameter sharing | `results/p13/poisoning.json`, keys `breaking_f` and `h13`; report table `tab:poison`; `results/p8/shared.json` | P13-01 to P13-05, P2D-10 | BUILT-STUDY |
| A4.6 Signing, coordinator, multi-node | `python -m shahid.bulletin example` (HMAC signature); `docs/SHARING_PROTOCOL.md`. A coordinator and a three-node exchange on files are built (`python -m shahid.collective poisoned` (also `honest`, `tampered`, `privacy`); console view Collective; `python -m pytest -q tests/test_collective.py`): one demo HMAC key per node, every exclusion logged, the median published only from three accepted bulletins, else every node keeps its local fit. Ed25519 keys and a network transport are DESIGN-ONLY | none | PARTIAL |
| All: one pipeline, one table, one log | `python -m shahid.demo`, then the console `all_paths` day, then the Audit view (READ_ME_FIRST path). Live injection: the console recomputes a simulated day with an injected event on demand (`tests/test_live.py`), the stored pipeline unchanged; it refuses events the frozen detector cannot decide (`tests/test_live_validate.py`); nothing runs in real time. Offline web demo, no install: `web/shahid_demo.html` replays the same stored days and a library of injected events precomputed by the same pipeline, and re-checks the log chain in the browser (`tests/test_web_demo.py`) | EXP-04, C9-01 | BUILT (replay) |

Status changes since the 29 Nov plan: to BUILT: A1.1, A1.4, A1.5, A1.8, A2.1 to A2.4, A3.1, A3.2, A3.4 to A3.6, A3.8 and the
all-items row; A1.6 and A1.7 from NOT BUILT to PARTIAL; A2.6 from CUT to BUILT-STUDY (only the people study stays CUT);
A4.3 from DESIGN-ONLY to BUILT; A4.4 from NOT BUILT to BUILT-STUDY; A4.1 from PARTIAL to DESIGN-ONLY (the proof of concept
measured a negligible gain). The other rows keep their status.

## Goal 1: anomaly and bias detection

| Brief item | Status | Evidence | Brief metric in our metrics | Phase 2 plan for the gap |
|---|---|---|---|---|
| Genuine grid event vs. data-quality problem | IMPLEMENTED+MEASURED | `shahid/detect.py`; frozen version 1 over three evaluations: coverage 0.49–0.72, false-outage rate 0.00–0.00, missed-outage rate 0.00–0.01 (CP12-T5); never-used grids rural2 and semiurb4: missed 0.0093 and 0.0, false 0.0 and 0.0 (P2C-01); a demand surge set beside a reading that is too high: constructed day `surge_or_bad_reading` (SURGEDAY; a path, no rate), where the bad reading also misleads the verdict on a concurrent silence (`docs/LIMITATIONS.md` item 34); under load-shaped theft and wrong customer maps, where version 1 misses up to 0.248, the robust balance misses 0.011 or less and abstains more (P17-01, a study, not in the console) | precision/recall per cause, at stated coverage | calibration on utility data; merged-group handling (split by feeder, P2C-02) |
| Equipment faults and natural failures | IMPLEMENTED+MEASURED (as loss of supply only) | an outage verdict detects that a group lost supply; the cause of the fault is not diagnosed (CP12-T5) | outage recall 0.42–0.67 at coverage 0.49–0.72 (CP12-T5) | none planned: cause diagnosis needs protection or SCADA data. Faulty or silent transformer meter: IMPLEMENTED (development-only, not measured): "unsupported" or one upstream item, human only (protocol 11 addendum F); wired into the replay and the console (Unsupported, Upstream item), demonstrated on the constructed all-paths day, never measured |
| Degraded sensors (noise) | IMPLEMENTED+MEASURED (study-code monitor, under-reporting only); drift TESTED — NOT DETECTED | single-meter study `shahid/cp8_single_meter.py`: at most 20% of injected faults detected (C8-01) | detection rate at 1% false alarms per check | protocol 12 weekly meter-health monitor (`shahid/p12_meter_health.py`, `configs/p12_monitor.yaml`): under-reporting by half detected 0.89 in development against a no-injection baseline 0.047 (P12-02), but drift of 2% per week is not detected (H12b, P12-03, P12-05); neighbour voltage and per-meter regression give at most 0.0533 (P2C-06); needs field voltage data |
| Biased readings (gain, offset) | IMPLEMENTED+MEASURED (study-code monitor, under-reporting only); small biases TESTED — NOT DETECTED | gain 0.5–1.5× and small biases on one meter: at most 20% detected (C8-01); per-meter gap regression detects gain × 0.5 in 0.3467 of cases on rural2 (P2C-06) | detection rate at measured false-alarm rate | monitor of protocol 12: half under-reporting caught within 14 days in 0.527 of development episodes (P12-03) but only 0.34 on the scenario-1 variant, so H12a is not supported there (P12-05); its bias rules M1 and M2 are not findings in the console (only the replay and frozen rules R1 and R2 run there); they appear only as runtime flags on a world with enough history (T44), never on the committed days |
| Corrupted readings | IMPLEMENTED+MEASURED (missing, delayed); wrong values TESTED — NOT DETECTED | missing and delayed readings form silent groups and are classified (CP12-T5); wrong values: C8-01 | comms recall 0.54–0.75 (CP12-T5) | value-consistency rules built and tested (T43), opt-in runtime key `consistency`: V1 negative energy on a meter with no PV, V2 customer energy above the transformer energy beyond the declared measurement error (`configs/defaults.yaml`, `meter.*` and `tmeter.*`); flags in the lane Runtime flags, never verdicts; no rate measured; since SURGEDAY V2 also checks an interval whose missing meters have no PV (they cannot export), and the constructed day `surge_or_bad_reading` shows it flag a reading ten times too high but not a demand surge the transformer meter also sees; the detector does not read the flag, and on that day the bad reading tips a concurrent communication failure to a wrong outage verdict; a connection-rating rule and a register rule are not checkable on this data (`python -m pytest -q tests/test_t43_consistency.py`) |
| Falsified readings | IMPLEMENTED+MEASURED (replay and under-reporting only, study code); replay and frozen-register rules also IMPLEMENTED in the console replay (weekly review, H5 and H4 items; no committed demo day has a finding); adversarial falsification NOT ADDRESSED | protocol 06 uses gain and bias as falsification stand-ins (P2C-06); protocol 12 routes replayed days (R1_REPLAY) to H5 and low readings (M_LOW) to H4 or H5, human only (P12-02); the replay rule found 0.547 of replayed days in development; no adversarial falsification model exists | detection rate | adversarial model and per-meter attribution (DESIGN-ONLY) |
| Voltage | TESTED — NOT USEFUL IN SIMULATION | interval voltage is simulated; neighbour-voltage detection at most 0.0533 on rural2 (P2C-06); the benchmark holds upstream voltage fixed | detection rate | field voltage data |
| Current | OUT OF SCOPE | 15-min energy readings carry no waveform quantities | — | needs a different data source |
| Power quality | OUT OF SCOPE | same reason as current | — | needs a different data source |

## Goal 2: confidence scores and explainability

| Brief item | Status | Evidence | Brief metric in our metrics | Phase 2 plan for the gap |
|---|---|---|---|---|
| Confidence score | IMPLEMENTED+MEASURED | posterior P(comms), shown to the operator as "evidence strength for a communication failure (a score from zero to one, not a frequency)", `shahid/detect.py` (`score`); reliable at the extremes (C7-05); mid range not calibrated over all silent groups, calibration error 0.494 (P2D-09) | reliability per probability bin | the console labels mid-range values as evidence strength, not accuracy; recalibration on utility data |
| Plain-language explanation | IMPLEMENTED+MEASURED (faithfulness, counterfactual share, readability proxy: protocol 15, faithfulness 1.0, counterfactual present 0.8, Flesch reading ease median 58.42, P15-01 to P15-03, development-only); usefulness not measured | `shahid/explain.py`; `tests/test_explain.py` checks that every number comes from the verdict record; a counterfactual ("what would change the call": the unexplained energy at which the verdict flips, solved on `detect.score`, up to the balance guard) | explanation quality: faithfulness by test; counterfactual thresholds checked by test; usefulness by people study | people study, protocol 07b, registered; not run: cut on 29 Nov 2026, no outside participants could be recruited before the numbers freeze |
| Auditable decision log | IMPLEMENTED+MEASURED | SHA-256 hash chain, `shahid/explain.py` (`append_log`, `verify_log`); tamper test in `tests/test_explain.py`; operator log `ui/oplog.py` (C9-01) | chain verifies; one edit breaks it; the anchor is unsigned (LIMITATIONS item 37) | log retention policy with the utility; anchor in a separate store |
| Record of what was detected, concluded and why | IMPLEMENTED+MEASURED | `verdict_record`: evidence, probability, alternative cause, abstention reason (C9-01) | — | — |
| Interpretable approach | IMPLEMENTED+MEASURED | likelihood-ratio test on one energy balance; trained classifiers missed more outages under the same limits (CLF-02) | — | — |

## Goal 3: human-AI escalation and governance

| Brief item | Status | Evidence | Brief metric in our metrics | Phase 2 plan for the gap |
|---|---|---|---|---|
| Thresholds for automatic action | IMPLEMENTED+MEASURED | `configs/escalation.yaml`; the only automatic handling holds a confident communication verdict as provisional with a re-check (the table permits a data ticket; the console's item card names every rule's action and, for this case, the ticket kind `concentrator_ticket` (`ui/state.py` `action_line`, `tests/test_ui_action_line.py`), but no committed replay writes one: the outbox is written at replay time only when an outbox folder is given, T42, and no outage-management system has read it); the first automatic rule closed real outages and was made provisional (CP10-T0) | outages closed without a human | the R3 re-check and the meter-count gate (P2C-04) are executed by policy v1.2 (`shahid/policy.py`) and the replay console; not validated with operators |
| Situations requiring human approval | IMPLEMENTED+MEASURED | rules R1, R2, R4, R5; every crew dispatch needs a person; human items per transformer-day 9.7992 under version 1 on rural2 (P2C-04) | human items per transformer-day | the escalating gate lowers this to 4.1516 on rural2 (P2C-04); under policy v1.2 it is 4.5505, so the 1.93 promise is not met (P11-09) |
| Operator interface | IMPLEMENTED (preview) | `ui/` Streamlit console replaying simulated days: three queues, evidence card, audit view; headless render tests in `tests/test_ui_panels.py`; no operator has used it | — | operator trials |
| Over-trust and under-trust | IMPLEMENTED (devices); effect not measured | `ui/panels/trust.py`: alternative cause with every verdict, audit sample of automatic closures (comms verdicts handled automatically, re-check and watch closures), fast-approval flag, flags for approving a fits-neither item and for overriding strong evidence (both counted), track record per verdict class | override rate, approval time (not measured) | operator trials with the registered measures |

## Goal 4: shared learning across nodes

| Brief item | Status | Evidence | Brief metric in our metrics | Phase 2 plan for the gap |
|---|---|---|---|---|
| What is shared, what stays local, and why | design table; proof of concept IMPLEMENTED+MEASURED; bulletin schema, signing and a three-node exchange on files IMPLEMENTED (a demonstration, `shahid/collective.py`) | design: extended report "Collective defence" and [PRELIMINARY_DESIGN.md](PRELIMINARY_DESIGN.md) 5.4; proof of concept `shahid/p8_shared.py`: sharing noise-shape parameters brought a negligible gain (P2D-10); closed bulletin schema `schemas/bulletin.schema.json` with a test that no meter id, reading or customer field can be shared, HMAC signing in `shahid/bulletin.py` (Ed25519 per node PROPOSED) | interval coverage and fault-free false outages at a new node | share frozen thresholds (DESIGN-ONLY); anonymous failure signatures IMPLEMENTED on files from operator decisions (`shahid/signatures.py`; a demonstration, no measured benefit) |
| Defence against poisoned shared parameters | IMPLEMENTED+MEASURED (development-only) | protocol 13: six simulated peers, the mean and trimmed mean break at 2 poisoned peers, the median at 3 (P13-02, P13-04); tighten-only acceptance `shahid/sharing.py` (addendum B, designed after that result): no rule broke up to 3 of 6, at a measured cost in abstention (P13-06 to P13-09) | decisions flipped by poisoned peers; fault-free outage verdicts per meter-day | a confirmation on data not used to design the guard |
| Node types: neighbourhoods, factories, microgrids | DESIGN-ONLY (neighbourhood substation built; factory and microgrid nodes not simulated) | [SHARING_PROTOCOL.md](SHARING_PROTOCOL.md) section 6: the witness, what may be shared and what differs per type; pooling by type, factory privacy | — | simulate one factory and one microgrid node |
| Single-node prototype | IMPLEMENTED+MEASURED | one transformer, one detector fitted on its own fault-free history (C7-01, CP11-T2f) | — | — |

## Evaluation named by the brief

| Brief item | Status | Evidence | Our metric |
|---|---|---|---|
| Precision and recall | IMPLEMENTED+MEASURED | held-out urban6: outage recall 0.670, comms recall 0.755 at coverage 0.723 (C7-01) | recall per cause, with coverage; precision on labelled episodes is not field precision |
| False-positive rate | IMPLEMENTED+MEASURED | false-outage rate 0.0 on both never-used grids (P2C-01); fault-free 0.0004 and 0.0006 per meter-day (P2C-01) | false-outage rate; fault-free false outages per meter-day |
| Explanation quality | IMPLEMENTED+MEASURED (faithfulness, counterfactual share, readability proxy); usefulness not measured (people study not run) | `tests/test_explain.py`; protocol 15, `results/p15/explain_quality.json` (P15-01 to P15-03, development-only); protocol 07b registered | faithfulness share; counterfactual share; Flesch reading ease; people study (cut) |
| Latency | IMPLEMENTED+MEASURED | median decision latency 2 intervals after silence (C7-01); the reading-interval study is no longer quoted (its code is lost, `docs/process/LOST_HISTORY.md`) | intervals from silence to verdict |

## Phase 1 deliverables

| Deliverable | Status | Evidence |
|---|---|---|
| Proposal: scope, objectives, data and anomaly plan, design per goal | IMPLEMENTED | `proposal/` LaTeX source and its PDF build |
| Repository with dataset and code | IMPLEMENTED+MEASURED | `dataset/`, `shahid/`, `tests/`; fresh-clone reproduction 177 of 178 result files identical (CP11-REPRO2) |
| Dataset regenerable | IMPLEMENTED+MEASURED | one command per folder, `dataset/README.md`; fault-model check AU-05 |
| Anomaly generation documented | IMPLEMENTED | [anomaly_generation.md](anomaly_generation.md); single-meter fault classes in `shahid/cp8_single_meter.py` |
| README with quickstart, licence | IMPLEMENTED | `README.md`, `LICENSE` (MIT), `dataset/LICENSE.md` (ODbL 1.0) |
