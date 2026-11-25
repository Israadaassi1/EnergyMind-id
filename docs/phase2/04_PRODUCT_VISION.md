# Product vision: from Phase 2 submission to a credible STEG pilot

**Status.** Planning document of the Phase 2 audit (15 November 2026). It proposes; it measures
nothing. Numbers from our results carry ledger identifiers ([../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md)).
Facts about Tunisia carry their source in [03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md). 
Everything the product does today runs on SIMULATED data, and this document keeps that sentence in every
stage of the story.

## 1. The one sentence

SHAHID is the witness layer between a utility's smart-meter stream and its dispatch decisions: when
meters go silent it asks the transformer whether the customers still draw power, decides only when
the evidence is decisive, hands the rest to a person with the evidence, and keeps a record nobody can
quietly edit.

## 2. Where the product stands

What exists is a research-grade single node with unusual evidential discipline: a frozen method
evaluated once on five networks (false-outage rate 0.0 on labelled communication failures
everywhere; coverage 0.49 to 0.72 on the first three, CP12-T5, and 0.6705 and 0.5265 on the two
never-used grids, RPT-01), a measured resolution limit (SNR about 6, CP10-T3), a measured
operating envelope (quarter-hour readings safe, hourly unsafe, CAD-4), an escalation table whose
automatic rule was measured and corrected (CP10-T0), a hash-chained log, and a console that replays
simulated days. What does not exist is a product: nothing runs on arriving data, the safe policy is
not wired, the explanations have never been read by an operator, the second node is a design, and
the Tunisian prerequisites (a transformer meter, a reporting interval, a loss level) are unknown.

The Phase 1 ranking (second) says the judges valued the discipline. 
First place requires the same discipline applied to a thing that visibly works and visibly fits Tunisia.

## 3. Three audiences, one story

| Audience                                   | What they need to believe in ten minutes                                                                     | What proves it                                                                                                                                          |
|--------------------------------------------|--------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------|
| Competition judge (power-systems engineer) | the physics is right, the failure modes are known, the team did not oversell                                 | the resolution limit (CP10-T3), the failure boundary under unmetered load (AUDIT Section 10), the merged-group mechanism and its fix (EXP-01, P2C-02)   |
| Competition judge (ML researcher)          | the method beats the obvious alternatives under the stated safety limits, and the evaluation cannot be gamed | classifier comparison (CLF-02), leak audit (C7-06), registered protocols, negative results                                                              |
| STEG engineer in the room                  | this could run on my network next year and would not flood my operators                                      | the gate wired in (F-01), the live mode (F-02), the loss-tolerant version (F-03), the business case with prices (F-09), the six questions already asked |

## 4. The product in three stages

### Stage A: Phase 2 submission (12 December 2026)

A single node that **works on arriving data** and **behaves safely on its own**:

1. Live mode: readings released by arrival time through an incremental detector into the console;
   an event can be injected on stage (F-02).
2. The escalating gate and the provisional communication ticket executed by the runtime, with the
   confirmatory numbers next to them (F-01: 9.7992 to 4.1516 human items per transformer-day on
   rural2, P2C-04).
3. A version 1.2 that tolerates load-shaped unmetered energy, or a measured statement of where it
   stops (F-03).
4. Goal 1 breadth: drift and falsified readings injected, a weekly meter-health monitor with its
   measured floor (F-04).
5. Two nodes: a signed bulletin, a written sharing protocol, a coordinator for rotating cuts (F-05).
6. The people study run and reported, whatever it says (F-06).
7. A signed, anchored log (F-08).
8. Deliverables that let a judge enter in two pages (F-10).

Every result stays simulated and says so; the gains are that the prototype now does what the
documents describe, and the documents now answer the Tunisian objections.

### Stage B: the pitch (TSYP14, 21 to 23 December 2026)

Five minutes, three minutes of live demo. The arc that fits the brief's scoring:

1. **Hook (30 s).** 18:00, 34 meters go silent. Crew or data technician? Wrong either way costs.
2. **The witness (60 s).** The transformer meter still counts the energy of customers whose data
   stopped and not of customers who lost power. Two numbers, M and R; a Student-t ratio; a band in
   which a person decides. This is the whole method; no black box.
3. **Live demo (3 min).** Inject a feeder outage: the verdict forms over three intervals, waits in
   its queue; approve it, watch the chain grow. Inject a concentrator failure: provisional ticket,
   stored readings arrive, confirmed without a person. Cut one meter: WATCH, closes when the reading
   arrives. Cut the transformer feed itself: UNSUPPORTED, upstream event, one item.
4. **Results (60 s).** Five networks, the headline range with coverage, the resolution limit, the
   honest limits (hourly readings, unmetered load, the transformer meter). Trained classifiers
   missed more outages under the same limits.
5. **Tunisia and impact (60 s).** What STEG would need, what it would cost in operator hours under
   the gate, the six questions already sent, the pilot shape below.
6. **Close (30 s).** Every number traces to a ledger row. SHAHID: the witness layer.

### Stage C: a credible pilot story (2027)

Not a promise; a shape the team can defend when asked "what next":

- **Phase A, retrospective replay (no operator, three months of history).** One agency-sized
  district (the Douz example in [../BUSINESS_CASE.md](../BUSINESS_CASE.md): 149 substations), only the
  substations that already have an LV-side meter. Fit per transformer on fault-free periods, replay
  the detector, compare its verdicts with the district's outage and ticket records. Go/no-go on the
  frozen safety limits (missed and false outages at most 0.05, fault-free false outages at most 0.001
  per meter-day).
- **Phase B, shadow mode (one quarter).** Verdicts go to a review queue in the console; nothing
  depends on them; operator load, override rate and approval time are measured, which answers the
  brief's over-trust and under-trust item with real people.
- **Phase C, assisted mode.** The gate and the provisional ticket act; crew dispatch stays human.
- **Prerequisites that only STEG can supply**, in the order that decides applicability: LV-side
  substation metering and its latency; reading interval and cadence; store-and-forward after link
  failure; the pilot zone's loss share; single-phase customer share
  ([03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md), Section 5).

## 5. What differentiates SHAHID (and must be said out loud)

1. **A measured operating envelope instead of an accuracy number.** The resolution limit, the
   reporting-interval limit and the unmetered-load limit are results, not caveats.
2. **Safety as the objective.** Thresholds were chosen to bound missed and false outages first and
   maximise coverage second; the naive baseline decides more and is wrong more (AUDIT Section 2).
3. **Governance that was tested against itself.** The automatic rule was measured, found to close
   real outages, and corrected; the gate's silent-closure flaw was found and fixed by escalating.
4. **Negative results reported.** Parameter sharing buys nothing (P2D-10); a size prior breaks the
   safety limit (P2D-01 to P2D-03); evidence version 2 failed its confirmatory test (P2C-05);
   classifiers missed more outages (CLF-02). Each one is a slide, not a secret.
5. **Evidence you can audit.** Protocols committed before runs, a claims ledger checked by code, a
   fresh-clone reproduction of 177 of 178 result files (CP11-REPRO2).

## 6. What the product must not become

- A dashboard with more panels. The console has enough views; it needs a live input and a working
  policy.
- A "Tunisian" simulator. Profiles stay German and labelled; Tunisian conditions enter as sensitivity
  cells with sources.
- A language model in the loop. The faithfulness test ("every number comes from the record") is the
  product's strongest explainability claim; nothing that can invent a number goes near the operator.
- A claim of real-time or deployed operation. Live mode on simulated arrivals is a prototype; the
  banner stays.

## 7. Names and framing

- Keep "SHAHID" (witness) and "the witness layer". Drop "noosphere" from our own text except where
  the brief's goal is quoted.
- Call version 1 "the registered method" and anything new "version 1.2" or "policy layer", never
  "improved SHAHID", until it has been evaluated once on data it has not seen.
- The model is the fitted parameter file. Say it in the first minute, because the deliverable list
  says "trained models".
