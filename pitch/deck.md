# SHAHID pitch deck: 5 minutes, 10 slides (SIMULATED)

Status: content for the finals. Everything shown is SIMULATED on SimBench networks. There is no utility
data, no Tunisian data, and no operator or STEG has validated any part of it. Every number below traces to a
row of `docs/CLAIMS_LEDGER.md` (ids in brackets). Policy versions are named on every results slide:
**v1** is the frozen Phase 1 method and table, **CP11 v1.1** is a study-code gate, **v1.2** and **v1_2m**
are the Phase 2 routing policy (the console runs v1_2m).

**The one sentence.** "When the meters go quiet, the transformer still talks."

Footer on every slide: `SIMULATED, SimBench networks. No utility data.`

Hygiene: slides 1 and 2 open on the problem, not on caveats or ablations; all limits live on slide 9, and each results slide keeps only its SIMULATED label and version tag. In the Q&A, the rural2 false outage figure 14.6355 per transformer-year [P2C-01] and the classifier comparison caveat (run after freezing) are answered on request.

Rules: one idea per slide, at most one figure or table, no accuracy figure without the share decided beside
it. The word "AI" appears once, on slide 4. The 3-minute live demo runs between slides 6 and 7
([demo_script.md](demo_script.md)). The speaker script has one paragraph per slide, in order
([speaker_script.md](speaker_script.md)).

| # | Time | Slide |
|---|---|---|
| 1 | 0:22 | Hook |
| 2 | 0:26 | Why a wrong call hurts |
| 3 | 0:26 | The transformer is the witness |
| 4 | 0:22 | Where the AI is |
| 5 | 0:33 | Results of frozen v1 on four networks |
| 6 | 0:34 | We tested our own rule and fixed it |
| demo | 3:00 | Live console demo |
| 7 | 0:24 | Promise 1 not met |
| 8 | 0:42 | Collective defense and poisoning |
| 9 | 0:24 | Limits and Tunisia |
| 10 | 0:36 | Cost and what we ask |

Total spoken time 4:49 (slides only, 624 words from the speaker script at 130 words a minute, estimate), leaving 11 seconds of
buffer inside the 5 minutes; plus the demo.

Structure of the talk: Project (the hook, the cost of a wrong call, the transformer as witness, where the AI is), Results
(the tests, the demo, the missed promise, collective defense, the limits), Impact (what STEG would need, the cost and
the ask). The PowerPoint (`pitch/slides/build_pptx.py`) tags each slide with its part and puts the ledger ids of each
slide in its speaker notes.

---

## Slide 1. When the meters go quiet, the transformer still talks.

- **On screen:** the title and the question "Crew or data fix?" over the console Situation view (the
  grey silent group of meters is a stage direction, not slide text). Footer tag SIMULATED.
- **Figure:** `docs/figures/console_situation.png` (console Situation view of the `showcase` replay, a constructed day, SIMULATED).
- **Numbers:** none.

## Slide 2. A wrong call costs a truck roll or leaves customers in the dark

- **On screen:** two columns. "Called an outage, only data was lost: a crew drives out for nothing."
  "Called a data fault, power was really lost: customers wait." One line: "One crew visit costs 34.96 to
  105.1 TND in labour and diesel (ESTIMATE, design-choice crew)."
- **Figure:** two outcome boxes, no chart.
- **Numbers:** 34.96 to 105.1 TND per visit [BIZ-03] (ESTIMATE on sourced prices, not a STEG figure).
- **Why it matters:** the second error is the dangerous one. We count it separately as the missed-outage rate.

## Slide 3. The transformer is the witness

- **On screen:** the explainer chart. R is the energy the transformer meter sees that no reporting meter
  explains. M is what the silent customers would normally use. "Power lost: R near zero. Only data lost: R
  near M." Caption: "Each hypothesis has a spread fitted on fault-free days."
- **Figure:** the explainer chart of R against M with the two curves and the band
  (`docs/media/shahid_explainer.mp4`; use the still, not the video).
- **Numbers:** none shown. The method is described in `docs/METHOD.md`; detector v1 is frozen.
- **Note:** the data behind the chart is a SIMULATED replay.

## Slide 4. It decides only when the evidence is decisive. Otherwise a person does.

- **On screen:** an evidence-strength scale (a score from zero to one, not a frequency) labelled "decides only within 0.03 of either end; a person decides in between" [C5-05]. Text: "The AI here is a
  fitted likelihood-ratio test with a rule to abstain. No black box." Comparison line: "Trained classifiers
  missed 0.089 to 0.250 of validation outages under the same limits; the frozen test missed 0.036 [CLF-02]."
- **Figure:** the evidence-strength scale with the band (one figure).
- **Numbers:** band 0.03 [C5-05]; classifiers 0.089 to 0.250 missed, frozen 0.036 [CLF-02]. Policy: v1
  detector, validation weeks (SIMULATED).

## Slide 5. Frozen v1 on four networks: no communication failure called an outage, the rest goes to a person

- **On screen:** one table, title "SIMULATED. Policy v1 (frozen Phase 1 method), test weeks, each run once."

| Network (SIMULATED) | Decided | Accuracy when deciding | False outage | Missed outage | Ledger |
|---|---|---|---|---|---|
| held-out urban (111 meters) | 0.723 | 0.995 | 0.000 | 0.009 | CLF-03 |
| untouched rural (118 meters) | 0.494 | 1.000 | 0.000 | 0.000 | CP11-T2f |
| never used, rural (99 meters) | 0.6705 | 1.0 | 0.0 | 0.0093 | P2C-01, RPT-01 |
| never used, semi-urban (41 meters) | 0.5265 | 1.0 | 0.0 | 0.0 | P2C-01, RPT-01 |

- **Safety line (SIMULATED, post hoc, descriptive):** pooled over the four networks not used for design, frozen
  v1 missed 2 of 391 outages (exact 95% interval 0.0006 to 0.0184) and called 0 of 577 communication failures an outage (0 to
  0.0064) [P14-15, P14-16]. This describes the simulated event mix, not a field guarantee.
- **Figure:** this table only. The first row is the Phase 1 held-out grid; the last two had never been used.
- **Say on slide:** "Decided is the share of events the test settles. The rest, a person reviews."

## Slide 6. We tested our own rule against itself, and fixed it

- **On screen:** before and after bars (SIMULATED). Left, policy v1: the automatic rule R3 closed real
  outages in 0.9% to 1.8% of cases and in 24.1% under load-shaped unmetered energy of 10 kW [CP10-T0]. Right,
  policy v1.2 (console profile v1_2m): real outages closed automatically 0 on all stored families and on six
  scenario-1 variant families [P11-01, P11-12, P11-19].
- **Second line, the price, stated first:** "The guard sends 2 to 11 genuine communication failures per
  family to a person that v1 closed [P11-06]. A misrouted outage still waits for the 8-hour re-check, median
  8.0 h [P11-04]."
- **Figure:** one before-and-after bar chart of real outages closed with no person.
- **Policy label:** "v1 vs v1.2 (v1_2m is defined after stage B, development-only, first checked on variants
  [P11-18, P11-20])."
- **Transition:** "Now watch it work." Start the demo.

## Demo (3:00)

See [demo_script.md](demo_script.md). Switch to the recorded fallback video at the marked point if the console
fails.

## Slide 7. Promise 1 was not met, and that is the safe choice

- **On screen:** one table, title "SIMULATED. Human items per transformer-day, fault-free year, 1% data loss."

| Policy (SIMULATED) | rural2 | semiurb4 | Real outages closed with no person |
|---|---|---|---|
| v1 (Phase 1 table) | 9.7992 | 4.0273 | yes, see slide 6 |
| CP11 v1.1 (study code) | 0.015 | 0.0 | yes, 10 to 43 per family [P11-01] |
| v1.2 | 4.5505 | 1.8005 | 0 |
| v1_2m (the console profile, proposed) | 4.5505 | 1.8005 | 0 [P11-16] |
| Phase 1 promise | at most 1.93 | at most 1.93 | |

- **Ledger:** P11-09 (all four cells), P11-01. v1_2m carries the same load as v1.2 on the fault-free years
  [P11-16]. On the rural2 feeder events its false outage rate is 0.0114, against 0.2343 for v1.2 [P11-18]
  (development-only; v1_2m was defined after stage B). On the variant networks v1_2m gives 4.9413 and 5.0806
  [P11-21]; a longer small-group watch of 1, 2, 4 h reaches 3.7131 on rural2, never 1.93 [P11-17].
- **Say on slide:** "Only the policy that lets real outages close with no person gets below 1.93. We did not
  ship it."

## Slide 8. Collective defense: share what transfers, not what is personal

- **On screen:** one line, then the table. Readings, meter ids and topology stay local. Shape parameters and
  anonymous failure signatures travel (signatures built from operator decisions on files, no measured benefit). The bulletin exists as a signed
  schema with a privacy test (T32), and three simulated nodes exchange it through a coordinator on a shared folder
  (T41); there is no network transport. What was measured:

| Test (SIMULATED) | Result | Ledger |
|---|---|---|
| Share noise parameters to a new site, one day of data | coverage 0.96 shared, 0.978 local: a negligible gain | P2D-10 |
| Frozen thresholds on never-used grids | communication failures called an outage 0.0 | P2C-01 |
| Poisoned peers, 6 sites, NARROW attack | mean and trim break at 2 bad sites, median at 3 | P13-02 |
| H13 (trim survives two attackers) | not supported | P13-01 |
| Tighten-only guard, designed after the result above (development-only) | no rule breaks at 1, 2 or 3 bad sites of 6; it widens intervals and adds abstentions, it does not guarantee fewer outage verdicts | P13-06, P13-09 |

- **Say on slide:** "Without the guard we claim no robustness at half the peers [P13-04]; the guard is development-only and post hoc."
- **Figure:** this table; the sharing table in `docs/SHARING_PROTOCOL.md` is the backup.

## Slide 9. We measured where it fails, and say so first

- **On screen:** one table of limits (SIMULATED, policy v1 unless stated):

| Limit | Measure | Ledger |
|---|---|---|
| No transformer meter | the method has no witness: policy v1.2 sends the silence to a person (route `U-witness-unsupported`) | `docs/policy_v1_2.md` |
| Slower readings | hourly readings unsafe, half-hour inconclusive (post-hoc study; its code is lost, so no number is quoted) | `docs/process/LOST_HISTORY.md` |
| Unmetered load that follows the load shape | missed outage 0.122 at 5 kW | C6-05 |
| Meter-drift monitor | H12b not supported (2% per week drift never detected in 8 weeks) | P12-03 |

- **Footer line:** "No STEG data. No operator has used the console. The Tunisia facts are sourced secondary press
  reports (report/references.bib)."
- **Figure:** this table only.

## Slide 10. What STEG would need, what it would cost, and our ask

- **On screen:** three prerequisites: a transformer meter, quarter-hour readings, a human on every dispatch.
  One cost line: "Operator review for a 149-substation district at 5 min per item: 121.7 h per day under the
  Phase 1 table [BUS-02]. At the legal minimum wage that is 120486.23 TND per district-year under v1 and
  55951.44 TND under policy v1.2, rural2 rates [BIZ-01, BIZ-07] (ESTIMATE, simulated rates)." Closing line: the one
  sentence, repeated.
- **Figure:** none; the three prerequisites as three short lines.
- **Ask:** "Tell us whether LV-side transformer meters exist in your substations. That one answer decides if
  this works." Nothing here has been validated by STEG.
- **Honesty line:** semiurb4 rates give 22138.69 TND for v1.2 [BIZ-07]. Rates are estimates on simulated load,
  not STEG prices.

## Number trace (for the checker and the jury)

Used in this file: BIZ-03, C5-05, CLF-02, CLF-03, CP11-T2f, P2C-01, RPT-01, CP10-T0, P11-01, P11-04, P11-06,
P11-09, P11-12, P11-17, P11-18, P11-19, P11-20, P11-21, P2D-10, P13-01, P13-02, P13-04,
C6-05, P12-03, BUS-02, BIZ-01, BIZ-07, P14-15, P14-16.
