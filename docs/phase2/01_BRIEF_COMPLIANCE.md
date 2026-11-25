# Brief compliance matrix (Phase 2 audit, 14 November 2026)

**Status of this document.** Audit, not a result. Every number below is quoted from a ledger row
(identifiers such as `CP10-T1` refer to [../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md)) or from a named
result file. Everything measured is SIMULATED on German SimBench grids. This file is not in the
`DOCS` list of `shahid/check_numbers.py`, so the repository's number checker does not scan it; the
ledger identifiers next to each number are its traceability. Days and point values come from the
challenge brief (`EnergyMind Tunisia` PDF, pages 1 to 3).

**How to read the status column.**

| Status | Meaning |
|---|---|
| MET | code exists and a stamped result or a committed artefact covers the brief's wording |
| PARTIAL | covered for a subset of the brief's wording, or built but not measured |
| MISSING | nothing exists, or only a design note |
| N/A | the brief lists it as a hint, not a requirement |

The brief is quoted verbatim in the second column so the reading can be checked.

## 1. Scope and challenge goal

| # | Brief wording (verbatim) | Status | Evidence in the repository | Gap for Phase 2 |
|---|---|---|---|---|
| S1 | "build the trust layer of Tunisia's energy systems: an AI that detects when data or equipment is failing, faulty, or feeding the system false information, and decides transparently when it can act alone and when a human must decide" | PARTIAL | Detector for silent groups (`shahid/detect.py`), abstention band, escalation table (`configs/escalation.yaml`), hash-chained log (`shahid/explain.py`) | "feeding the system false information" (falsified readings) is NOT ADDRESSED ([../BRIEF_COVERAGE.md](../BRIEF_COVERAGE.md), Goal 1). "Faulty" single meters are TESTED, NOT DETECTED (C8-01, P2C-06) |
| S2 | "design and build an AI-driven trust layer for a chosen part of the energy system: Microgrid / Factory power line / Smart-metered neighborhood / Simulated grid segment" | MET | One LV neighbourhood under one MV/LV transformer, simulated (proposal Section III; [../data_contract.md](../data_contract.md)) | None. The proposal states the slice and its non-goals |
| S3 | "The solution must address four goals" | PARTIAL | G1 to G3 implemented and measured; G4 design plus a proof of concept (P2D-10) | G4 is the weakest goal (Section 5 of this file) |
| S4 | "Tunisia's grid faces growing strain from: Seasonal peaks; Fast-expanding renewable energy; Increasing smart meters; Growing numbers of IoT devices" | PARTIAL | PV scale cells 0 to 3 times SimBench (C6 cells, TN-H4); rotating cuts discussed as assumption A-ROTCUT (untested) | No seasonal-peak scenario: a summer week with air-conditioning load is not simulated because the profiles are German ([../LIMITATIONS.md](../LIMITATIONS.md) item 4); no upstream (MV) event handling |

## 2. Goal 1: anomaly and bias detection

| # | Brief wording (verbatim) | Status | Evidence | Gap for Phase 2 |
|---|---|---|---|---|
| G1.1 | "Monitor incoming energy and grid data such as: Voltage • Current • Power Quality • Smart-Meter Readings" | PARTIAL | Smart-meter energy readings with arrival times and one transformer series ([../data_contract.md](../data_contract.md)). Interval voltage is simulated and stored but unused by the detector; tested in protocol 06: at most 0.0533 detection (P2C-06) | Current and power quality are OUT OF SCOPE by design (15-minute energy carries no waveform). Voltage is emitted, but the benchmark holds the upstream voltage fixed, so any voltage result is optimistic |
| G1.2 | "Detect: Equipment faults" | PARTIAL | An OUTAGE verdict detects loss of supply to a line section; the cause is not diagnosed (CP12-T5: outage recall 0.42 to 0.67 at coverage 0.49 to 0.72) | No fault-type diagnosis; no single-phase outage; no fuse dynamics ([../anomaly_generation.md](../anomaly_generation.md), "Not modelled") |
| G1.3 | "Degraded sensors" | MISSING (negative result reported) | CP8: gain, bias and noise on one meter detected in at most 20% of cases (C8-01); per-meter gap regression detects gain times 0.5 in 0.3467 of cases on rural2 (P2C-06) | Drift (slow gain change over weeks) is not injected in any committed dataset; no detector for it |
| G1.4 | "Biased readings" | MISSING (negative result reported) | Same study: bias of minus 0.05 kWh detected in 0.0067 of cases (P2C-06) | Same |
| G1.5 | "Corrupted or falsified readings" | PARTIAL | Missing and delayed readings are the detector's core input (silent groups). Wrong values: TESTED, NOT DETECTED (C8-01). Falsified readings: NOT ADDRESSED; no adversarial model exists | A judge reading "feeding the system false information" will look for this row first. The design note in [../PRELIMINARY_DESIGN.md](../PRELIMINARY_DESIGN.md) 5.1 (persistent transformer-gap attribution) is not built |
| G1.6 | "Natural equipment failures" | PARTIAL | Same as G1.2 (loss of supply). Communication-equipment failure (concentrator) is detected as COMMS_FAILURE: comms recall 0.54 to 0.75 (CP12-T5) | Transformer-meter failure is assumed never to happen (A-TCOMMS); mode C of the Tunisia study answers UNSUPPORTED for 0.997 of episodes (TN-H2), which is the right behaviour but not a detection |
| G1.7 | "The system must distinguish between: Genuine Grid Event e.g. real surge or outage & Data-Quality Problem because they require different responses" | MET (for silent groups) | This is the whole method: outage against communication failure, with abstention (C7-01, CP11-T2f, P2C-01). Five grids, false-outage rate 0.0 on labelled communication failures on all of them | "Surge" (overvoltage) is not covered. The distinction is made only for silent groups, not for meters that keep reporting wrong values |

## 3. Goal 2: confidence scores and explainability

| # | Brief wording (verbatim) | Status | Evidence | Gap for Phase 2 |
|---|---|---|---|---|
| G2.1 | "Output a confidence score" | PARTIAL | Posterior P(comms) per verdict (`shahid/detect.py`, `score`). Reliable at the extremes on held-out episodes (C7-05). Over all 6210 held-out silent groups the mid-range is not calibrated: expected calibration error 0.494 (P2D-09) | The number the console shows on abstained items is evidence strength under a 50/50 prior, not a probability of the cause. The console says so; a judge may still call it miscalibrated |
| G2.2 | "Provide a plain-language explanation" | PARTIAL | Template explanation, every number from the verdict record, enforced by `tests/test_explain.py` | Usefulness never measured: the people study (protocol 07b) is registered, materials generated, RESULTS PENDING. The text contains raw timestamps with seconds, "visible share -1.62" and "by method bayes" ([02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md) M-07) |
| G2.3 | "Maintain an auditable decision log" | MET | Append-only JSON lines, SHA-256 hash chain, tamper test (C9-01, `tests/test_explain.py`); operator log with the same chaining (`ui/oplog.py`) | The chain has no external anchor or key, so a rewrite of the whole file is undetectable (M-01) |
| G2.4 | "Record what was detected, concluded and why" | MET | `verdict_record`: evidence in kWh, probability, runner-up cause, abstention reason, escalation rule | None |
| G2.5 | "Teams are encouraged to use interpretable approaches such as: SHAP • LIME • Rule-backed Models • Interpretable Ensembles" | MET | Likelihood-ratio test on two physical quantities; rule-backed escalation; SHAP used only to inspect the comparison classifiers (CLF study) | None required. The pitch should say in one sentence why a two-number physical test needs no SHAP |
| G2.6 | "Avoid black-box scoring where the reasoning cannot be examined" | MET | Interpretable by construction; the classifier study shows trained models missed more outages under the same limits (CLF-02) | None |

## 4. Goal 3: human-AI escalation and governance

| # | Brief wording (verbatim) | Status | Evidence | Gap for Phase 2 |
|---|---|---|---|---|
| G3.1 | "Define thresholds for automatic corrective actions" | PARTIAL | `configs/escalation.yaml` R1 to R5; the only automatic action is a provisional data-quality ticket (R3). Its harm was measured: 0.9% to 1.8% of real outages closed nominally, 24.1% under 10 kW load-shaped unmetered energy (CP10-T0) | The R3 re-check and the meter-count gate are evaluated in study code only (`shahid/cp12.py`, `shahid/p2eval.py`) and are **not executed** by `explain.escalate`. The runtime escalation is therefore the version 1 table the team itself calls unsafe as written ([../LIMITATIONS.md](../LIMITATIONS.md) item 16) |
| G3.2 | "Define situations requiring human approval" | MET | R1, R2, R4, R5: every outage verdict and every abstention goes to a person; crew dispatch always needs a human | Operator load under this table is 9.7992 human items per transformer-day on rural2 (P2C-04), 121.7 review hours per day for a 149-substation district at 5 minutes per item (BUS-02). Not deployable as registered |
| G3.3 | "Provide an operator interface for rapid review, override or approval" | PARTIAL | Streamlit console (`ui/`): three queues never merged, evidence card, approve / override (reason required) / defer / escalate, network map, audit view, shift report; headless render tests | Replays stored simulated days only; no live or streaming path; no operator has used it; actions have no effect on anything downstream |
| G3.4 | "Address both over-trust and under-trust of AI" | PARTIAL | `ui/panels/trust.py`: alternative cause shown, random audit sample of automatic closures (A-UI-AUDIT), fast-approval flag (A-UI-FAST), track record per verdict class, overrides recorded with outcome | Devices exist; their effect on people is unmeasured. The track record uses simulated labels as stand-ins for field confirmation (decision 0007) |

## 5. Goal 4: shared learning across the noosphere

| # | Brief wording (verbatim) | Status | Evidence | Gap for Phase 2 |
|---|---|---|---|---|
| G4.1 | "Design and document how multiple nodes could share: Anomaly patterns; Calibration insights; Relevant knowledge" | PARTIAL | Design table in [../EXTENDED_REPORT.md](../EXTENDED_REPORT.md) ("Collective defence") and proposal Section VIII; proof of concept `shahid/p8_shared.py`: sharing noise-shape parameters brought a negligible gain (P2D-10) | "Anomaly patterns" (failure signatures) and "relevant knowledge" (operator-confirmed outcomes) are PROPOSED, not built. There is no message schema, no protocol document, no second node running anywhere |
| G4.2 | "Nodes may represent: Factories • Neighborhoods • Microgrids" | MET | Node = one MV/LV transformer neighbourhood | None |
| G4.3 | "The design must address privacy: What is shared? What remains local? Why?" | MET (design) | Table of shared and local items with reasons; interval consumption treated as personal data under Organic Law 2004-63 ([../BUSINESS_CASE.md](../BUSINESS_CASE.md) Section 3) | A documented sharing protocol (the brief's hint III.d) does not exist as a document |
| G4.4 | "A working single-node prototype is required. Multi-node sharing may remain a documented design." | MET | Single node: fitted on its own fault-free history, run on five grids | The brief permits design-only; a two-node demonstration would still differentiate ([05_FEATURE_PROPOSALS.md](05_FEATURE_PROPOSALS.md) F-05) |

## 6. Challenge instructions

| # | Brief wording (verbatim) | Status | Evidence | Gap |
|---|---|---|---|---|
| I.1 | "Each team defines the specific slice of the energy system it will monitor and designs the solution to address all four Challenge Goals" | MET | Proposal Section III | None |
| II.1 | "Real fault/anomaly-labeled grid data is rare, so simulation is expected" | MET | Simulator (`shahid/world.py`, `shahid/observe.py`, `shahid/scenario.py`) with an AC power flow | None |
| II.2 | "Teams may inject: Synthetic faults; Sensor drift; Biased readings; Falsified readings into real or realistic baseline data" | PARTIAL | Synthetic faults (outage, communication failure, load change, unmetered energy, meter error, delay, loss): yes. Bias and gain: study only (CP8, protocol 06), not in a committed dataset. **Sensor drift: not injected anywhere. Falsified readings: not injected anywhere** | Two of the four named injection classes are absent. This is a cheap gap to close in the simulator (F-01) |
| II.3 | "from: Public sources; STEG open data; Simulated equivalents" | MET | SimBench public benchmark (ODbL) | No STEG open data exists for this problem (evidence review, item L1); say so in the report |
| II.4 | "Teams must document how the anomalies were generated" | MET | [../anomaly_generation.md](../anomaly_generation.md), class by class, with measured generator properties (C3-01 to C3-04) | None |
| III.a | Hints: "Isolation Forest; Autoencoders; One-Class SVM; Statistical outlier methods" | N/A (hints) | Isolation Forest baseline (CP10-T6: flags events with AUC 0.95, cannot attribute cause, AUC 0.41); the statistical test is the method; supervised classifiers compared (CLF) | Autoencoder and one-class SVM not tried; not required. The report should state the reason: cause attribution, not anomaly flagging, is the problem |
| III.b | Hints: "SHAP; LIME; Rule-backed scoring; Readable decision logs" | N/A | Rule-backed escalation; readable log; SHAP in the classifier study | None |
| III.c | Hints: "Rule-based thresholds; Confidence-based routing" | N/A | Both in `configs/escalation.yaml` | None |
| III.d | Hints: "Lightweight multi-agent concepts; Federated concepts; Documented sharing protocol" | N/A (but G4 is weak) | None of the three exists as code; "federated" sharing of noise parameters is rejected by the proof of concept (P2D-10) | A documented sharing protocol is the cheapest of the three to add |
| III.e | "Evaluation: Detection precision/recall; False-positive rate; Explanation quality; Response latency" | PARTIAL | Recall per cause with coverage (C7-01, CP12-T5); false-outage rate and fault-free false outages per meter-day (P2C-01; 32 to 40 per transformer-year, CP10-T2); latency median 2 intervals (C7-01), 30 / 60 / 105 minutes at 15 / 30 / 60-minute readings (CAD-2) | Explanation quality: faithfulness only; the people study is pending. Precision is reported, and the documents rightly refuse to present it as field precision (A-PREVALENCE) |

## 7. Phase 2 deliverables and scoring

From the brief's Phase 2 section (page 2) and its scoring table (page 3).

| # | Brief wording (verbatim) | Status today | What exists | What is missing |
|---|---|---|---|---|
| D1 | "Full Project Report covering: Complete workflow; Escalation logic; Collective-defense design" | PARTIAL | [../EXTENDED_REPORT.md](../EXTENDED_REPORT.md) has all three sections, generated and number-checked | It is a Phase 1 record. Phase 2 needs an updated report with the Phase 2 work, in the organisers' format (unknown: ask them), and with the pending people-study result or an explicit "not run" |
| D2 | "GitHub Repository containing: Full solution code; Trained models; Application files" | PARTIAL | Code, `results/detector_params.json` (the fitted parameters are the model), `ui/` | "Trained models" will be read literally by some judges. The report must state in one line that the fitted probabilistic parameters are the model and that trained classifiers were tested and rejected (CLF-02). Tunisia and cadence study code lives on other branches ([02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md) M-11) |
| D3 | "Demo Video showcasing the working solution" | PARTIAL | `video/` builds a 4:51 summary and a 2:54 short cut from source; the explainer is committed in `docs/media/` | The committed video shows the Phase 1 console; it must be rebuilt after the Phase 2 features land. Only the explainer is tracked; the demo cuts are not |
| D4 | "5-Minute Presentation summarizing: Project; Results; Impact" | MISSING | Storyboard and narration exist for the video; no slide deck | Build the deck from the storyboard (F-10) |
| P1 | "Pitching: English; 5 min presentation; 3 min demo" | MISSING | The short video cut was designed for a 3-minute slot | Live demo plan, rehearsal, fallback recording |
| Sc1 | "Technical Approach: 20 points" | — | Strongest area: frozen method, five grids, registered protocols, negative results | Risk: judges may weigh breadth across the G1 items over depth on one |
| Sc2 | "Prototype Functionality & Features: 10 points" | — | Console preview, demo scenarios, replay | Risk: "replay of stored days" reads as a mock-up. Needs a live path (F-02) |
| Sc3 | "Live Presentation Quality: 5 points" | — | — | Rehearsal plan ([06_ROADMAP.md](06_ROADMAP.md)) |
| Sc4 | "Quality & Clarity of Deliverables: 10 points" | — | Strongest area: ledger, generated results, reproduction | Risk: volume. About 700 kB of documents; a judge needs a two-page entry point |
| B1 | "Having at least one PES member / IES member / YP member / both PES and IES: 1 point each" | UNKNOWN | Team composition is not in the repository | Confirm memberships before the deadline ([07_RISKS_AND_OPEN_QUESTIONS.md](07_RISKS_AND_OPEN_QUESTIONS.md), Q-01) |
| B2 | "Covering the business scope — budget, solution implementation, production, continuous training, integration and deployment cost: 1 point" | PARTIAL | [../BUSINESS_CASE.md](../BUSINESS_CASE.md) covers every heading; every unit cost is a formula with a null value | At least one sourced price per cost line is needed for the point to be safe (F-09) |
| T1 | "Maximum: 5 members per team" | UNKNOWN | — | Confirm |
| T2 | "Phase 2 Final Submission Deadline: 12/12/2026" | — | 28 days from this audit | [06_ROADMAP.md](06_ROADMAP.md) |

## 8. Summary count

| Section | MET | PARTIAL | MISSING | N/A or unknown |
|---|---|---|---|---|
| Scope and goal | 1 | 3 | 0 | 0 |
| Goal 1 | 1 | 4 | 2 | 0 |
| Goal 2 | 4 | 2 | 0 | 0 |
| Goal 3 | 1 | 3 | 0 | 0 |
| Goal 4 | 3 | 1 | 0 | 0 |
| Instructions | 4 | 2 | 0 | 4 |
| Deliverables | 0 | 4 | 3 | 6 |

The two MISSING rows under Goal 1 (degraded sensors, biased readings) are honest negative results,
which the brief does not penalise explicitly, but a competitor who shows even a crude drift detector
will look more complete on G1. The two MISSING injection classes (drift, falsified readings) are the
cheapest gaps in this table to close.
