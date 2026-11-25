# Pitch deck outline: 12 slides, 5 minutes, plus the 3-minute demo

**Status.** DRAFT outline for the finals (21 to 23 December 2026, to be confirmed by the organisers).
Audience: the jury (power-systems engineers, ML researchers, possibly someone from STEG). Every number
carries its ledger row ([../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md)); every slide carries the
SIMULATED tag. Slides marked [PHASE 2] depend on features not yet built and have a fallback for the
case they are cut. Timings add up to 5:00; the demo is a separate 3:00 block between slides 6 and 7.

## Rules for the whole deck

- One message per slide, written as its title. At most one chart or one table.
- No accuracy figure without the share decided next to it.
- The word "AI" appears once, on slide 4, with what it means here: a fitted statistical test.
- Every slide shows "SIMULATED — SimBench networks" in the footer.

## Slides

| # | Title (the message) | Visual | Numbers on the slide | Time |
|---|---|---|---|---|
| 1 | 34 meters go silent at 18:00. Crew or technician? | the silent group on the network map, from the console | 15-minute readings | 0:20 |
| 2 | A wrong call costs a truck roll or customers left in the dark | two outcomes side by side; STEG rollout context: about 80,000 LV smart meters by end of March 2026 (secondary sources, [03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md)) | none of ours | 0:20 |
| 3 | The transformer is the witness | the explainer chart: R against M, the two curves, the band | M 4.32 and R 3.93 kWh, p above 0.999 (C9-01, as in the video; second entry of `results/decision_log_demo.jsonl`, which the checker does not read) | 0:40 |
| 4 | It decides only when the evidence is decisive; otherwise a person does | probability scale with the band 0.03 to 0.97 | band from `results/detector_params.json`; "AI here = a fitted likelihood-ratio test, no black box" | 0:25 |
| 5 | Every decision leaves a record nobody can quietly edit | evidence card plus the hash-chain tamper test | — | 0:15 |
| 6 | Now watch it work | transition slide: what the demo will show, in four lines | — | 0:05 |
| — | **Live demo (3:00)** | see the demo script below | — | 3:00 |
| 7 | Five networks, no false outages, the rest goes to a person | table: three evaluations and two never-used networks | 0.49–0.72 decided, false 0.00, missed 0.00–0.01 (CP12-T5); 0.6705 / 0.5265 decided, missed 0.0093 / 0.0 (P2C-01, RPT-01) | 0:35 |
| 8 | Trained models missed more outages under the same limits | coverage against error chart from the classifier study | classifiers missed 0.089 to 0.250 of validation outages, SHAHID 0.036 (CLF-02); shifted transformer series drops outage recall 0.641 to 0.103 (C7-06, results/leak_audit.json) | 0:25 |
| 9 | We measured where it fails, and say so first | three-row table of limits | needs a transformer meter (TN-H2); quarter-hour readings, missed 0.006 / 0.036 / 0.245 at 15 / 30 / 60 min (CAD-4); load-shaped unmetered energy, missed 0.122 at 5 kW (AUDIT Section 10). [PHASE 2: add the version 1.2 result, F-03] | 0:35 |
| 10 | The automatic rule was tested against itself, and fixed | before and after bars: human items and false outage verdicts | R3 closed real outages in 0.9–1.8% of cases, 24.1% under heavy unmetered load (CP10-T0); gate: 9.7992 to 4.1516 items per transformer-day, 14.959 to 0.4986 false outage verdicts per transformer-year (P2C-04). [PHASE 2: "and it now runs", F-01] | 0:30 |
| 11 | Shared learning: share what transfers, not what is personal | node diagram: readings stay local; thresholds and failure signatures travel | sharing noise parameters bought nothing, 0.978 local against 0.96 shared (P2D-10); frozen thresholds kept false outages at 0.0 on new networks (P2C-01). [PHASE 2: two-node demo and rotating-cut coordinator, F-05; fallback: the design diagram alone] | 0:30 |
| 12 | What STEG would need, and what it would cost | three prerequisites and one cost line | operator review for a 149-substation district at 5 min per item: 121.7 h per day under the registered table, 51.5 h with the gate (BUS-02); [PHASE 2: sourced prices, F-09]; "every number here traces to our claims ledger" | 0:35 |

Total: 5:00 (slides 1 to 6: 2:05; slides 7 to 12: 2:55).

## Demo script (3:00, live, with a recorded fallback)

[PHASE 2: written for live mode (F-02). Fallback without F-02: the same beats on the replay console,
scenario `feeder_outage_morning`, then `concentrator_comms`, then `calm`.]

| Time | Beat | What the jury sees |
|---|---|---|
| 0:00 | Inject a feeder outage | 37 meters go dark; the verdict forms over three intervals; the evidence card shows R near zero against M |
| 0:45 | Approve it | the outage waits in its own queue until a person approves; the operator chain grows by one |
| 1:15 | Inject a concentrator failure | communication verdict, provisional ticket; the stored readings arrive and it closes without a person [needs F-01] |
| 1:55 | Cut one meter | the group enters WATCH; its reading arrives; closed as data loss, no human item [needs F-01] |
| 2:25 | Edit one character in a copy of the log | verification fails at that entry |
| 2:50 | Close | "Every verdict here came from the frozen method; the data is simulated." |

Avoid the `showcase` day for the live demo: its abstention tile reads 75% and the resolution-limit
warning appears under its correct 37-meter outage ([02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md),
M-08 and m-07).

## Questions to rehearse

1. "Where is the Tunisian data?" Answer: none exists for this problem; here are the eight questions
   we sent STEG and the date ([09_STEG_LETTER.md](09_STEG_LETTER.md)).
2. "Do STEG substations even have that meter?" Answer: not public; without it SHAHID says
   "unsupported" instead of guessing (TN-H2).
3. "Losses in Tunisia are high; does it survive theft?" Answer: the measured boundary, and the
   version 1.2 result [PHASE 2].
4. "Why not deep learning?" Answer: slide 8.
5. "Your probability of 0.24 on an abstained case: is that calibrated?" Answer: no, and we measured it
   (expected calibration error 0.494 over all silent groups, P2D-09); the extremes are calibrated
   (C7-05).
6. "Who is accountable when it is wrong?" Answer: a person approves every dispatch; the record shows
   what the system saw, concluded and why.

## Production notes

- Build the slides from the storyboard's style sheet (`video/STORYBOARD.md`, "Style sheet") so deck and
  video match.
- Run `python -m shahid.check_numbers --doc` on the exported deck text before the finals.
- Print a one-page handout with slide 7's table and slide 9's limits.
