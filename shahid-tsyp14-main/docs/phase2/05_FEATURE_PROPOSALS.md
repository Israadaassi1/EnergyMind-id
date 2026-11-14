# Feature proposals for Phase 2, ranked

**Frame.** Every proposal below had to pass two tests: it raises the score against a named criterion
of the brief (Technical Approach 20, Prototype Functionality 10, Deliverables 10, Presentation 5,
bonus 5), and it is buildable before 12 December 2026 by this team. Anything that fails the second
test is marked POST-COMPETITION. Nothing here changes the frozen version 1 method or any reported
number: new behaviour is a separately named version or a policy layer, under a registered protocol
([../process/protocols/00_common_frame.md](../process/protocols/00_common_frame.md)).

**Capacity assumption (to be corrected by the team).** The audit brief left team size and hours
blank. The plan assumes four people at about ten hours a week for four weeks, about 160 person-hours,
with one laptop able to run overnight simulations at two workers. Effort estimates are person-hours
and are ESTIMATES. Ledger identifiers refer to [../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md).

**Ranking rule.** Score gain per hour, with a penalty for anything that weakens the project's honesty
about simulated data. Rank 1 is first.

## Ranked table

| Rank | ID | Proposal | Criterion served | Effort (h) | Risk | Verdict |
|---|---|---|---|---|---|---|
| 1 | F-01 | Wire the escalating gate and the R3 re-check into the runtime escalation step | G3; Prototype 10; Technical 20 | 14 | low | BUILD |
| 2 | F-10 | Phase 2 deliverable set: report chapter, two-page judge entry, deck, video rebuild, rehearsals | Deliverables 10; Presentation 5 | 32 | low | BUILD |
| 3 | F-03 | Load-dependent gap baseline (version 1.2) for non-technical losses, registered and evaluated once | G1; Technical 20; Tunisia credibility | 26 | medium | BUILD |
| 4 | F-02 | Live mode: readings streamed by arrival time through an incremental detector into the console | Prototype 10; G3 | 26 | medium | BUILD |
| 5 | F-04 | Inject sensor drift and falsified readings; package the per-meter gap regression as a weekly meter-health monitor with its measured false-alarm rate | G1 breadth; brief II.2 | 20 | medium | BUILD |
| 6 | F-06 | Run the registered people study (protocol 07b) and report it | G2 explanation quality; Technical 20 | 10 | low | BUILD |
| 7 | F-05 | Two-node demonstration: signed bulletin of thresholds and failure signatures, plus an upstream coordinator for rotating cuts, with a written sharing protocol | G4; Technical 20 | 22 | medium | BUILD (coordinator is first to cut) |
| 8 | F-13 | Judge-proof reproducibility: port the Tunisia and cadence code to `main`, graceful commit check outside git, `requires-python`, one verification command | Deliverables 10 | 10 | low | BUILD |
| 9 | F-09 | Business scope with one sourced unit price per cost line and a crew-hour value model | Bonus 1; Impact | 8 | low | BUILD |
| 10 | F-08 | Signed and anchored audit log (per-entry signature, daily head-hash anchor, verify command) | G2.3; Technical 20 | 7 | low | BUILD |
| 11 | F-07 | Contrastive explanation ("what the transformer would have had to show for the other verdict") and a display-only calibrated probability with an operator-set base rate | G2.1, G2.2 | 10 | low | BUILD if time |
| 12 | F-11 | Tunisia-oriented sensitivity cells: small substations by feeder subsetting, summer-afternoon scaling, rotating-cut family | Technical 20; Tunisia credibility | 14 plus overnight compute | medium | BUILD if time |
| 13 | F-12 | Low-voltage DC hardware bench (two feeders, relays, INA226 sensors, ESP32 nodes) running the unchanged detector | Prototype 10; "IoT" in the brief | 40 plus procurement | high (lead time) | CONDITIONAL: only if every part is in hand by 21 November; otherwise POST-COMPETITION |
| 14 | F-14 | Evidence accounting version 2b (late own readings and partial onsets, with a two-reading silence rule) | G1 correctness | 24 | medium | POST-COMPETITION (version 2 failed its confirmatory test, P2C-05; a new variant needs a new protocol and untouched grids, which are exhausted) |
| 15 | F-15 | Language-model assistant on the console ("ask the evidence") | G2.2 | 20 | high | POST-COMPETITION (cannot satisfy the faithfulness test without a grounding layer; a wrong number in a pitch is worse than no assistant) |
| 16 | F-16 | Autoencoder and one-class SVM comparators | brief hint III.a | 12 | low | POST-COMPETITION (the Isolation Forest already shows that anomaly flagging is not the problem, CP10-T6) |

Total for ranks 1 to 10: about 175 hours. Rank 11 and below are above the capacity assumption and
sit beyond the cut line of [06_ROADMAP.md](06_ROADMAP.md) unless the team is larger.

## Detailed proposals

### F-01. Wire the escalating gate and the R3 re-check into the runtime

- **What.** A policy layer `shahid/policy.py` that takes version 1 verdicts plus arrival times and
  produces the escalation outcome the study code already computes (`shahid/p2eval.py`, `policy`):
  WATCH for groups under 3 meters with a 1-hour timeout, escalate (never close) when meters resume
  without the onset reading, provisional communication tickets confirmed only when the stored
  readings arrive. `explain.escalate` calls it; `configs/escalation.yaml` gains the gate rule and
  the re-check becomes executed, not described. The console shows WATCH items in their own state
  and a re-check countdown that actually fires.
- **Criterion.** G3.1 and G3.2 move from PARTIAL to MET; "Prototype Functionality" gains the one
  behaviour judges will probe ("what does it do on its own?").
- **Why it differentiates.** The numbers already exist and are confirmatory: human items per
  transformer-day 9.7992 to 4.1516 on rural2 and false outage verdicts per transformer-year 14.959 to
  0.4986 (P2C-04), with no outage closed silently. Most teams will show an escalation table; SHAHID
  can show one whose automatic rule was measured, found harmful, corrected, and now runs.
- **Effort.** 14 h: 6 h policy module with an equality test against `p2eval.policy` on cached
  records, 4 h console states, 2 h config and docs, 2 h demo scenario (`calm` day before and after).
- **Dependencies.** None. Must not touch `shahid/detect.py`.
- **Risk.** Low. The equality test against the study code is the guard.
- **Demo.** The `calm` replay: the uncertain queue at the default cursor under version 1, then the
  same day under the gate; count the items. The `feeder_outage` 10:00 case: the wrong communication
  verdict stays provisional and is escalated when no stored readings arrive.

### F-10. Phase 2 deliverable set

- **What.** (a) A Phase 2 chapter in the full report: what changed, every new result with its ledger
  row, negative results included; (b) `docs/READ_ME_FIRST.md`, two pages, the only thing a judge with
  ten minutes needs: the question, the method in five lines, the headline range (CP12-T5), the three
  honest limits, where to click; (c) a 12-slide deck built from the storyboard; (d) the demo video
  rebuilt from source after the code freeze; (e) three timed rehearsals of the 5-minute pitch and the
  3-minute live demo, with a recorded fallback.
- **Criterion.** Deliverables 10, Presentation 5. These 15 points are the cheapest in the whole table.
- **Why it differentiates.** The Phase 1 record is unusually deep and unusually hard to enter. A
  two-page entry point turns depth from a liability into the strongest impression.
- **Effort.** 32 h: report 10, entry page 4, deck 8, video rebuild 4 (tooling exists), rehearsals 6.
- **Dependencies.** Code freeze (4 December). The organisers' report template, if any (Q-02).
- **Risk.** Low. The video build pipeline needs its own environment (`video/README.md`); test it in
  week 1, not week 4.
- **Demo.** The deliverables are the demo.

### F-03. Load-dependent gap baseline (version 1.2) for non-technical losses

- **What.** Replace the constant last-day gap baseline with a fit `gap = a + b × reporting load` on
  recent fault-free history, as sketched in Phase 2 candidate 3
  ([../process/phase2_candidates.md](../process/phase2_candidates.md)). Register a protocol first:
  develop on semiurb5 training and validation weeks with load-shaped unmetered energy at 2, 5 and 7%
  of mean transformer energy, freeze, then evaluate once on the two untouched grids. Report version 1
  alongside, as always.
- **Criterion.** Technical 20; it answers the most Tunisian objection in the room
  ([03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md), Section 2.4: about 7% non-technical losses
  nationally against a method that breaks between 5 and 7% of mean transformer energy).
- **Why it differentiates.** Competitors will not have measured their failure boundary; SHAHID has,
  and can show the boundary moving. The CP10 diagnostic already supports the mechanism: the gap
  residual correlates with load change at 0.56 under load-shaped unmetered energy and a
  load-dependent fit would cut its spread by 21% (CP10-T8).
- **Effort.** 26 h plus two overnight runs: protocol 4, implementation 8 (a `gap_model` option in a
  new `detect_v12.py` that reduces to version 1 when the slope is zero, with an equality test),
  development sweep 6, confirmatory run and ledger rows 4, finding note 4.
- **Dependencies.** Cached worlds for rural2 and semiurb4 (exist on the laptop that ran protocol 05;
  otherwise about 8 hours of power flow).
- **Risk.** Medium. The residual spread after the fit stays 6 to 16 times nominal (CP10-T8), so the
  limits may still break at 7%. A negative result is still reportable and still better than silence.
- **Demo.** One chart: missed-outage rate against unmetered share, version 1 and version 1.2, with
  the 5% limit line. If version 1.2 holds to 7%, say "applies at the national loss average"; if not,
  say where it stops.

### F-02. Live mode

- **What.** A `shahid/live.py` loop that reads a scenario's observed tables, releases each reading at
  its `arrival_ts`, keeps an incremental state (arrival matrix, history buffer) and calls the
  unchanged `detect.evidence` and `detect.score` at each decision time; a small event bus (a JSON
  lines file or a local socket) that the console tails instead of reading a stored replay. An
  equality test: live verdicts equal `detect.detect` on the same inputs. Optional: a second process
  that plays the role of the head-end and injects an event on a key press during the pitch.
- **Criterion.** Prototype 10. The console stops being "a replay of stored days" and becomes a
  trust layer that sits between arriving data and the queue, which is the brief's own sentence.
- **Why it differentiates.** "Press a key, cut the feeder, watch the verdict form over three
  intervals" is a live demo nobody can call a mock-up. It also prepares the hardware bench (F-12) and
  a shadow-mode pilot (04_PRODUCT_VISION).
- **Effort.** 26 h: incremental state 10, bus and console tail 8, equality test 4, injection control
  and demo script 4.
- **Dependencies.** F-01 for the WATCH states to appear live. Streamlit's `st.fragment(run_every)`
  already drives the replay ticker (`ui/app.py`), so the console side is small.
- **Risk.** Medium. The incremental evidence must reproduce the batch arrays exactly, including
  late arrivals that rewrite history. Keep the batch detector as the oracle in the test.
- **Demo.** Live, with a simulated clock at one second per interval; a feeder outage injected on
  stage; the outage verdict waits for approval; a communication failure injected next ends as a
  provisional ticket; a one-meter loss goes to WATCH and closes when its reading arrives.

### F-04. Drift and falsified readings, and a meter-health monitor

- **What.** (a) Two new observation classes in `shahid/observe.py`: slow gain drift (gain moving
  linearly over weeks) and falsification (a meter under-reporting by a fixed share, a meter replaying
  yesterday's readings, a meter frozen at a constant value), each documented in
  [../anomaly_generation.md](../anomaly_generation.md) style and labelled per cell. (b) A weekly
  `meter_health` job that runs the per-meter transformer-gap regression already written for
  protocol 06 (`shahid/p3_single_meter.py`, detector D2) plus a replay-and-freeze rule, names the
  meter, and reports its false-alarm rate per meter-week on fault-free data. (c) Its own escalation
  rule: never automatic; a weekly ticket with the named meter and the evidence.
- **Criterion.** G1.3 to G1.5 move from MISSING to PARTIAL with measured rates; brief instruction
  II.2 (all four named injection classes present).
- **Why it differentiates.** Honesty with numbers: D2 detects gain times 0.5 in 0.3467 of cases on
  rural2 and names the right meter in most detections on development (0.88, P2D-08), small errors stay
  hidden. Under-reporting by half is exactly what a tampered meter does; drift is what an ageing one
  does. Showing both, with the detection floor, is better G1 coverage than a vague "anomaly score".
- **Effort.** 20 h: injectors 6, monitor and rule 6, fault-free false-alarm run 4, docs and tests 4.
- **Dependencies.** None on the detector. Uses the same observed and context tables.
- **Risk.** Medium. The replay and frozen classes are easy to detect in simulation and would be
  "simulator artefacts" like the withdrawn stuck-meter result; report them as such, and let the gain
  classes carry the claim.
- **Demo.** A meter tampered to report half its energy from day 1; on day 7 the weekly monitor names
  it with its evidence; a second meter drifting 0.5% a week is not caught in week 1 and the report
  says at which week it would be.

### F-06. Run the people study

- **What.** Protocol 07b as registered: at least 8 people outside the team, two booklets already
  generated, answer sheets, `python -m shahid.p7_people analyse`, ledger row P7B-01, finding 17.
- **Criterion.** "Explanation quality" is a named evaluation item in the brief and is the only one
  SHAHID reports without a measurement.
- **Why it differentiates.** A registered study with a pre-stated success criterion, whatever the
  outcome. Also the only Phase 2 item that costs no compute.
- **Effort.** 10 h including recruitment.
- **Dependencies.** Participants who have never seen the project (student branch members from another
  field qualify).
- **Risk.** Low. If fewer than 8 people, the analysis reports "underpowered" by design.
- **Demo.** One slide: Form B agreement with the system's cause, Form A agreement with the intended
  action, the over-trust indicator on the confident-wrong item.

### F-05. Two-node demonstration and sharing protocol

- **What.** (a) `docs/SHARING_PROTOCOL.md`: message types (threshold bulletin, failure signature,
  outcome record), fields, what never leaves a node, signing, versioning, a privacy argument per
  field. (b) `shahid/bulletin.py`: node A publishes a signed JSON bulletin (frozen thresholds, its
  measured resolution limit, a "gap follows the load" signature from the CP10 diagnostic); node B
  loads it, preloads thresholds, and only tightens abstention. (c) A coordinator: three simulated
  transformers from the same world; a rotating cut silences all three and their transformer meters at
  once; the coordinator merges the three silences into one upstream event, each node answers
  UNSUPPORTED rather than guessing, and the operator sees one item, not three. Measured on the
  existing cached worlds; no new power flow is needed for the comms side.
- **Criterion.** G4 from PARTIAL to MET on three of four rows; brief hint III.d ("documented sharing
  protocol", "lightweight multi-agent").
- **Why it differentiates.** Most teams will hand-wave federated learning. SHAHID can say: we tested
  parameter sharing, it bought nothing (P2D-10), so we share what transferred (thresholds, P2C-01) and
  what is topical (rotating cuts, summer 2026), and here are two nodes doing it.
- **Effort.** 22 h: protocol document 6, bulletin 6, coordinator 8, demo 2.
- **Dependencies.** F-13 for mode C (UNSUPPORTED) on the main branch.
- **Risk.** Medium. The coordinator is the part to cut if late; the protocol document and the
  bulletin alone already satisfy the brief's "documented design".
- **Demo.** Node B starts cold, receives the bulletin, decides its first day with the frozen band;
  then the rotating cut: three dark transformers, one upstream item.

### F-13. Judge-proof reproducibility

- **What.** Port `shahid.tunisia` and `shahid.deploy` from branch `tunisia-study` and `shahid.cadence`
  from `cadence-study` to `main` (their result files are already there); make
  `shahid.check_numbers` report, not fail, when the checkout has no git history (LEVEL 4 becomes
  "skipped: not a git checkout" with a non-zero exit only inside git); add `pyproject.toml` with
  `requires-python = ">=3.11,<3.12"` and the package metadata; a `python -m shahid.judge` command that
  runs the tests, both checkers and the demo in one go and prints a pass or fail line; state in the
  README what a zip download can and cannot verify.
- **Criterion.** Deliverables 10. A judge who downloads the GitHub zip (no history) must not see the
  integrity checker fail on commit hashes (the first thing this audit hit: see
  [02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md), C-05).
- **Effort.** 10 h.
- **Dependencies.** Access to the two side branches.
- **Risk.** Low.
- **Demo.** One command in a fresh download.

### F-09. Business scope with sourced prices

- **What.** Fill the null unit costs in `configs/business.yaml` with one sourced value each (a public
  tender or catalogue price for an LV energy meter with current transformers; a Tunisian cloud or
  on-premise hosting price list; an engineering day rate from a public salary grid or tender; training
  cost from a published course), each tagged ESTIMATE with its source and date; add a crew-hour value
  model (avoided truck rolls per transformer-year from the communication recall, times a sourced
  crew-hour cost) so the case has a benefit column and not only a cost column.
- **Criterion.** Bonus point B2; the "Impact" third of the presentation.
- **Effort.** 8 h.
- **Risk.** Low. Keep the minimum-wage floor as a lower bound next to the sourced rate.
- **Demo.** One table: one-off and recurring cost for a 149-substation district under version 1 and
  under the gate, against avoided truck rolls.

### F-08. Signed and anchored audit log

- **What.** Each log entry carries an Ed25519 signature by the node key; the shift report and a
  daily "anchor" file record the head hash and are themselves signed; `python -m shahid.verify_log`
  checks chain, signatures and anchors. Keys are generated per node; the public key is part of the
  bulletin (F-05).
- **Criterion.** G2.3 ("auditable decision log"): closes the finding that a whole-file rewrite is
  undetectable today (M-01).
- **Effort.** 7 h (the `cryptography` package is permissively licensed; add it to `requirements.lock`
  and `docs/REUSE.md`).
- **Risk.** Low.
- **Demo.** The existing tamper test, plus a full-file rewrite that the old verifier accepts and the
  new one rejects.

### F-07. Contrastive explanation and display-only calibration

- **What.** (a) For each verdict, compute deterministically the visible energy the transformer would
  have had to show for the other verdict (the band edge under the Student-t ratio), and print it:
  "an outage verdict would have needed the transformer to show at most X kWh; it showed Y". Every
  number still comes from the record, so the faithfulness test holds. (b) A second, clearly labelled
  number on abstained items: the probability under an operator-set base rate of communication causes
  (default from the fault-free year's own ratio), shown as "if 95% of silences at this site are data
  loss, this case is p"; the decision still uses the 50/50 prior and the frozen band.
- **Criterion.** G2.1 (addresses the calibration finding P2D-09 without touching the decision rule,
  which finding 10 shows must not use a size prior), G2.2.
- **Effort.** 10 h.
- **Risk.** Low, provided the display number is never used for routing.
- **Demo.** The `feeder_outage` 10:00 wrong verdict: the contrastive sentence shows the reader why the
  outage hypothesis was rejected (a residual 20 spreads away, EXP-01), which is the explanation an
  engineer actually wants.

### F-11. Tunisia-oriented sensitivity cells

- **What.** Three labelled families, all ASSUMPTIONS: substations of 25 to 60 customers by feeder
  subsetting; a summer-afternoon scaling of the load profiles (hours 13 to 17 scaled by a factor);
  a rotating-cut family (whole transformer dark, mode C behaviour). Report coverage and the
  resolution limit per family.
- **Criterion.** Technical 20, Tunisia credibility.
- **Effort.** 14 h plus overnight power flow for the subsets.
- **Risk.** Medium (compute). Cut first if the laptop is busy with F-03.

### F-12. Hardware bench (conditional)

The Phase 1 design ([../PRELIMINARY_DESIGN.md](../PRELIMINARY_DESIGN.md) 5.5) is sound: low-voltage DC,
two feeders through relays, INA226 sensors, ESP32 nodes, the unchanged detector on a laptop with
10-second intervals standing in for 15 minutes (A-BENCH-INTERVAL). It is the one feature that turns
"all evidence is simulated" into "the balance closes on real sensors". Its risk is procurement lead
time and calibration surprises. Decision rule, unchanged from the proposal: build only if every part
is in hand by 21 November and F-01 and F-02 are on schedule; otherwise it is POST-COMPETITION and
the proposal's honest sentence stays.

## Proposals considered and rejected for Phase 2

- **A size-dependent prior in the decision rule.** Rejected by the team's own finding: it breaks the
  missed-outage limit (P2D-01 to P2D-03). Display-only calibration (F-07) is the safe substitute.
- **Replacing the method with a trained classifier or a neural network.** Rejected by CLF-02: under
  the same safety limits every classifier missed more outages. Keep the comparison as a slide.
- **A language-model explainer.** See F-15.
- **Voltage-based single-meter detection.** At most 0.0533 on rural2 (P2C-06) and the benchmark
  holds the upstream voltage fixed; nothing honest can be shown before the deadline.
- **Reshaping SimBench profiles to "look Tunisian".** Rejected by the project rule; only labelled
  sensitivity cells (F-11).
