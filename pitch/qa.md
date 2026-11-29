# Judges' Q&A: the 20 hardest questions (SIMULATED)

Every answer is at most 65 words and cites a claims-ledger row (`docs/CLAIMS_LEDGER.md`) or a file. Everything
is SIMULATED on SimBench networks. We have no utility or STEG data, and nothing here has been validated with
operators or STEG. Policy names: v1 is the frozen Phase 1 method and table; CP11 v1.1 is a study-code gate;
v1.2 and v1_2m are the Phase 2 routing policy.

**Q1. Where is the Tunisian data?**
**A:** There is none for this problem, and we say so. Every result is simulated on public SimBench networks with a power flow. We sent STEG our questions and have no answers yet. Nothing is claimed about Tunisian loads. The first thing a pilot would do is replay real history through the frozen method. See docs/LIMITATIONS.md items 1 and 4.

**Q2. Why not deep learning?**
**A:** We tried it, after freezing the method. Under the same limits, trained classifiers missed 0.089 to 0.250 of validation outages; the frozen test missed 0.036 (CLF-02). On held-out urban weeks, boosted trees missed 0.064 to 0.073 and neural nets 0.165 to 0.229, against 0.009 for the frozen test (CLF-03, CLF-05, CLF-06). Simpler was safer here.

**Q3. Do STEG substations even have a transformer meter?**
**A:** Unknown. No public source says so (docs/phase2/03_TUNISIA_CONTEXT.md). Without that meter, every energy-balance method answers UNSUPPORTED for 0.997 of episodes (TN-H2), so SHAHID says "unsupported" instead of guessing. A delayed transformer series gives the same verdicts, only slower (TN-H1). This is our first question to STEG.

**Q4. What is the harm of a false outage verdict?**
**A:** A crew drives out for nothing: 34.96 to 105.1 TND per visit, an estimate (BIZ-03). Pooled over four networks, v1 made 0 false outages in 577 events, exact 95% interval 0 to 0.0064 (P14-16). On fault-free years rural2 still saw 14.959 per transformer-year; a gate cut it to 0.4986 (P2C-04).

**Q5. What is the harm of a missed outage?**
**A:** Customers wait in the dark. We count missed outages separately as the dangerous error. v1's automatic rule closed real outages in 0.9% to 1.8% of cases, and 24.1% with heavy unmetered load (CP10-T0). Pooled over four networks, v1 missed 2 of 391 outages, exact 95% interval 0.0006 to 0.0184 (P14-15). Under v1.2 real outages closed automatically: 0 on every family tested (P11-01).

**Q6. Why an 8-hour re-check, and what is its cost?**
**A:** It is a design choice, not an optimum. The share of genuine communication failures sent to a person at 1, 2, 4 and 8 hours is 0.729, 0.523, 0.074 and 0.000 (CP12-T2b). A misrouted outage waits a median 8.0 hours (P11-04). Our simulated failures last 1 to 4 hours; real durations only a utility can supply.

**Q7. What is the small-group blind spot?**
**A:** Groups of one or two meters carry too little energy to decide. v1_2m watches them for an hour, then a person sees them. Small outages reach a person after a median 2.5 hours on the scenario-1 variants, and within 2 hours in only 0.14, 0.2667 and 0.1087 of cases (P11-23). Single-meter coverage was 0.224 (CP10-T4).

**Q8. Promise 1 said 1.93 items per transformer-day. Why not met?**
**A:** Because meeting it means letting real outages close with no person. v1.2 gives 4.3033 on rural2 and 1.7951 on semiurb4; v1 gave 9.7992 and 4.0273 (P11-09). On variants only CP11 v1.1 is below 1.93, and it closes real outages (P11-21). We chose the safe side. Longer watches never reached 1.93 (P11-17).

**Q9. Why does this matter for Tunisia?**
**A:** STEG is rolling out smart meters, and press describes remote fault detection as a purpose (docs/phase2/03_TUNISIA_CONTEXT.md; secondary sources). Silent meters will be common, and crews are costly. But the method needs a transformer meter and quarter-hour readings: with daily batches, coverage falls to 0.332 (TN-H3). We do not claim fit until STEG answers.

**Q10. Does it scale?**
**A:** Compute is not the limit. The frozen detector scored one simulated transformer-year in 13.32 seconds on one laptop (BUS-04), and a log entry is 1875 bytes (BUS-05). Human review is the limit: 121.7 hours per day for 149 substations under the Phase 1 table (BUS-02). Other network sizes are untested (docs/LIMITATIONS.md item 18).

**Q11. What would it cost?**
**A:** Estimates only, none is a STEG price. Hosting is 155.04 to 966.0 TND a year (BIZ-04). Integration is 1596.0 to 8145.0 TND (BIZ-05). Operator review at the legal minimum wage is 120486.23 TND per district-year under v1 and 52911.14 under v1.2, rural2 rates, 5 minutes per item (BIZ-01, BIZ-07). The transformer meter price is unknown.

**Q12. Your repository history was lost. Why trust the numbers?**
**A:** We say it openly: the original Phase 1 history is lost and rebuilt (docs/process/LOST_HISTORY.md), so Phase 1 protocol order cannot be proven from git. What we can show: a fresh clone reproduced 177 of 178 result files (CP11-REPRO2), and Phase 2 protocols are checked against git order. The check of commits is limited to a frozen baseline.

**Q13. Where is the AI?**
**A:** In the decision to decide or abstain. It is a fitted likelihood-ratio test on the energy balance, with a Student-t spread fitted on fault-free days and a band of 0.03 at each end (C5-05). There is no trained classifier and no language model in the product. Explanations are templates filled from the verdict record (docs/LIMITATIONS.md item 21).

**Q14. Why is abstention a feature?**
**A:** Because a wrong confident answer costs more than a person's glance. On held-out urban weeks the test decided 0.723 of events with 0.995 accuracy and 0.000 false outages (CLF-03). A naive rule decided more but had a false outage rate of 0.065 (C7-04). The undecided cases go to a person with the evidence attached.

**Q15. What if a shared parameter is poisoned?**
**A:** We tested six simulated peers. Under the narrowing attack, the mean and trimmed mean break at 2 bad sites and the median at 3; other attacks never broke any rule up to 3 (P13-02). Our hypothesis that trimming survives two attackers was not supported (P13-01). At half the peers, every rule breaks, and we claim nothing there (P13-04).

**Q16. Who is accountable when it is wrong?**
**A:** A person. The system never dispatches a crew and never disconnects a customer; integrity cases go to a human only (docs/ACTION_CATALOGUE.md, configs/escalation.yaml). Each decision and each operator action enters a hash-chained log, so the record shows what it saw and why. The chain verifies in the demo (C9-01). No operator has used the console.

**Q17. Is the probability calibrated?**
**A:** Only at the extremes. Over all silent groups the expected calibration error is 0.494, and the hypothesis that it is calibrated was not supported (P2D-09). On labelled episodes it is 0.043 (P2D-09). Per grid it is 0.030 to 0.065 (P14-06). So we show the probability as evidence strength, not as a validated accuracy.

**Q18. Tunisia has high losses and theft. Does it survive?**
**A:** Partly. Constant unmetered energy of 2 to 10 kW changes nothing. Unmetered energy that follows the load shape does: missed outages 0.122 at 5 kW and 0.241 at 10 kW (C6-05). The frozen method fails to transfer in every such family (TN-H4). Whether real losses look like this is unknown.

**Q19. You wrote the simulator and the detector. Is it overfitted?**
**A:** It may be; we flag it as limitation 2 (docs/LIMITATIONS.md). Held-out and never-used networks reduce the risk. Frozen v1 run once on two never-used grids gave false outage 0.0 and missed 0.0093 and 0.0 (P2C-01). Real data could still break it. We make no claim beyond simulation.

**Q20. Your own demo shows a confident wrong verdict. Why show it?**
**A:** Because hiding it would be worse. In the feeder_outage replay a 38-meter outage was called a communication failure at 0.9992 (EXP-01). We built the guard for that case: it sends such evidence to a person. On the variants, v1_2m cut the feeder-event false outage rate to 0.0057 and 0.0086 (P11-03, P11-20).

## Reserve answers

Five extra answers for questions the main twenty do not cover. Same rules: at most 65 words, a ledger row or a file cited, SIMULATED, no utility data.

**R1. Could a last-gasp message from the meter help?**
**A:** The simulator can emit a power-fail message at outage onset, but it is off by default and no reported result uses it (shahid/observe.py:106-114, configs/defaults.yaml:28). It might help most with one- or two-meter silences, where energy is too small to decide. We measured nothing, so we claim nothing. Whether STEG meters send such a message is unknown.

**R2. What about planned load shedding?**
**A:** It is class H2 in our design: the system only informs and never acts, and nothing is built (report/sections/08_governance.tex). A rotating cut most likely de-energises the transformer and its meter, so the balance cannot run (A-ROTCUT in docs/ASSUMPTIONS.md, untested). Such cases would belong to an upstream coordinator we propose and have not built.

**R3. Would daily delivery do instead of quarter-hour readings?**
**A:** Not in simulation. Post hoc, coverage was 0.629 at 15 minutes and 0.421 at 60 (CAD-1). Missed outages rose from 0.006 to 0.245, which the study calls unsafe (CAD-4). With daily batches, coverage was 0.332 (TN-H3). We ask for quarter-hour readings and claim nothing for daily ones.

**R4. What if someone falsifies a customer meter and the transformer meter together?**
**A:** Then any balance check fails, ours included. We did not test it. The transformer meter's physical security is an assumption (docs/LIMITATIONS.md item 30). We tested one meter under-reporting by half: version 1 gave 29 to 47 false outage verdicts in the year against 32 untampered (P12-06). Integrity cases go to a human only.

**R5. How long must a pilot run to trust it?**
**A:** Rule of three: with no misses in n decided outages, the 95% upper bound on the miss rate is about 3/n. For a 5% bound, 3/0.05 = 60 decided outages. This is arithmetic, not a result, and says nothing about calendar time. Our simulated pooled figure is 2 missed of 391 outages (P14-15).

Left out on purpose: alarms per operator-hour. It needs an assumed span of control that we have no source for.
