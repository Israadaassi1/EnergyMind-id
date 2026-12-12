# Judges' Q&A: 34 hard questions (SIMULATED)

Every answer is at most 40 words and cites a claims-ledger row (`docs/CLAIMS_LEDGER.md`) or a file in brackets.
Everything is SIMULATED on SimBench networks. We have no utility or STEG data, and nothing here has been validated
with operators or STEG. Policy names: v1 is the frozen Phase 1 method and table; CP11 v1.1 is a study-code gate;
v1.2 and v1_2m are the Phase 2 routing policy.

**Q1. Did you tune on the test set?**
**A:** The frozen detector was fixed before its test weeks by its protocol; the lost Phase 1 history means git cannot prove that order. The v1_2m profile came after stage B, so it is development-only. [P2C-01, P11-18, docs/process/LOST_HISTORY.md]

**Q2. Your demo shows a confident wrong verdict. Why?**
**A:** Hiding it would be worse. A powered meter joined a 38-meter outage and v1 said communication failure at 0.9992. The guard now sends such evidence to a person. [EXP-01, P11-03]

**Q3. Promise 1 was not met. Why?**
**A:** Meeting it means letting real outages close with no person. v1.2 gives 4.5505 items per transformer-day on rural2, not 1.93. We chose the safe side and report it. [P11-09, P11-21]

**Q4. Where is the people study?**
**A:** Cut on 29 Nov: no outside participants could be recruited before the numbers freeze, so promise 2 is not delivered. We tested only that explanations match the verdict record. [docs/LIMITATIONS.md item 32]

**Q5. The grids are German, not Tunisian.**
**A:** Correct. SimBench profiles are German, 2016, and do not represent Tunisian load or PV. We claim nothing about Tunisian consumption. A pilot would start by replaying real STEG history. [docs/LIMITATIONS.md items 1 and 4]

**Q6. What if STEG has no transformer meter?**
**A:** Then SHAHID has no witness and says so: policy v1.2 sends the silence to a person with that reason instead of guessing. Whether STEG substations have one is unknown. It is our question to STEG. [docs/policy_v1_2.md, route U-witness-unsupported]

**Q7. Would daily delivery do?**
**A:** No. With daily delivery, a communication failure shorter than the batch never forms a silent group, and a simulated Tunisia study found coverage fell sharply; that study's code is lost, so we quote no number. We ask for quarter-hour readings and claim nothing for daily ones. [docs/process/LOST_HISTORY.md]

**Q8. Could a last-gasp message from the meter help?**
**A:** It might, for one or two silent meters. The simulator can emit one, but it is off by default and no reported result uses it. We measured nothing, so we claim nothing. [configs/defaults.yaml]

**Q9. What about planned load shedding?**
**A:** It is class H2 in our design: the system only informs, and nothing is built. A rotating cut likely de-energises the transformer meter too, so the balance cannot run. Untested. [docs/ASSUMPTIONS.md A-ROTCUT]

**Q10. Tunisia has theft and high losses. Does it survive?**
**A:** Partly. Constant unmetered energy of 2 to 10 kW changes nothing. Load-shaped unmetered energy does: missed outages 0.122 at 5 kW and 0.241 at 10 kW. Whether real losses look like that is unknown. [C6-05]

**Q11. What if someone falsifies a customer meter and the transformer meter together?**
**A:** Then any balance check fails, ours included. We did not test it. Integrity cases go to a human only. One meter under-reporting by half is tested. [docs/LIMITATIONS.md item 30, P12-06]

**Q12. Where is the AI?**
**A:** In the decision to decide or abstain: a fitted likelihood-ratio test with a band of 0.03 at each end. No trained classifier and no language model in the product. Explanations are templates. [C5-05, docs/LIMITATIONS.md item 21]

**Q13. Why not deep learning?**
**A:** We tried it, after freezing. Under the same limits trained classifiers missed 0.089 to 0.250 of validation outages; the frozen test missed 0.036. Neural nets missed 0.165 to 0.229 on held-out weeks. [CLF-02, CLF-06]

**Q14. Is the score calibrated?**
**A:** Only at the extremes: over all silent groups the expected calibration error is 0.494; on labelled episodes 0.043. So we call it evidence strength, a score from zero to one, not a frequency. [P2D-09]

**Q15. What if a shared parameter is poisoned?**
**A:** Six simulated peers: mean and trimmed mean break at 2 bad sites, median at 3. A post-hoc guard refusing values that narrow our intervals held up to 3 on development data, with more abstentions. [P13-02, P13-06, P13-09]

**Q16. Who is accountable when it is wrong?**
**A:** A person. The system never dispatches a crew or disconnects a customer, and every action enters a hash-chained log. No operator has used the console. [configs/escalation.yaml, C9-01]

**Q17. What would it cost?**
**A:** Estimates, none a STEG price. Hosting 155.04 to 966.0 TND a year, integration 1596.0 to 8145.0 TND, review at minimum wage 55951.44 TND per district-year under v1.2. [BIZ-04, BIZ-05, BIZ-07]

**Q18. Does it scale?**
**A:** Compute is not the limit: 13.32 seconds per simulated transformer-year on one laptop. Human review is: 121.7 hours a day for 149 substations under the Phase 1 table. Other sizes are untested. [BUS-04, BUS-02]

**Q19. Your Phase 1 repository history was lost. Why trust the numbers?**
**A:** The history is lost and rebuilt, so Phase 1 protocol order cannot be proven from git. A fresh clone reproduced 177 of 178 result files on 10 October (a dated record), and the quickstart check passed in a fresh clone of the current code on 8 December. Phase 2 protocols are checked against git order. [docs/process/LOST_HISTORY.md, CP11-REPRO2]

**Q20. You changed the policy after your property tests. Is that selection?**
**A:** No threshold was selected. Tests on synthetic records showed weak evidence could confirm a communication failure; addendum E sends those cases to a person. Development-only, safe direction. [protocol 11 addendum E, P11-21]

**Q21. What does a pilot need?**
**A:** A transformer meter, quarter-hour readings, a human on every dispatch, and a replay of real history through the frozen method. Our pooled simulated figure is 2 missed of 391 outages. [docs/LIMITATIONS.md item 6, P14-15]

**Q22. What is the harm of a false outage verdict?**
**A:** A crew drives out for nothing: 34.96 to 105.1 TND a visit, an estimate. In weeks with no fault at all, v1 still made 9.3 to 33.3 false outage verdicts per transformer-year, one reason no crew moves without a person's decision. Pooled over four networks, it called none of 577 communication failures an outage (exact 95% interval 0 to 0.0064). [BIZ-03, P14-04, P14-16]

**Q23. What is the harm of a missed outage?**
**A:** Customers wait in the dark. v1's automatic rule closed real outages in 0.9% to 1.8% of cases, 24.1% with heavy unmetered load; v1.2 closed none. Pooled v1 missed 2 of 391. [CP10-T0, P11-01, P14-15]

**Q24. Why an 8-hour re-check?**
**A:** A design choice, not an optimum. A misrouted outage waits a median 8.0 hours. Our simulated failures last 1 to 4 hours; only a utility can supply real durations. [P11-04, CP12-T2b]

**Q25. What is the small-group blind spot?**
**A:** One or two meters carry too little energy to decide. They are watched, then a person sees them: within 2 hours in only 0.14, 0.2667 and 0.1087 of cases on the variants. [P11-23]

**Q26. Why is abstention a feature?**
**A:** A wrong confident answer costs more than a person's glance. On held-out urban weeks the test decided 0.723 with 0.995 accuracy and called no communication failure an outage. A naive rule had 0.065 false outages. [CLF-03, C7-04]

**Q27. You wrote the simulator and the detector. Is it overfitted?**
**A:** It may be: limitation 2. Frozen v1, run once on two never-used grids, called no communication failure an outage and missed 0.0093 and 0.0. Real data could still break it. [docs/LIMITATIONS.md item 2, P2C-01]

**Q28. Why does this matter for Tunisia?**
**A:** STEG's smart-meter rollout (secondary press) will make silent meters common. But the method needs a transformer meter and quarter-hour readings. We claim no fit until STEG answers. [report/references.bib, docs/policy_v1_2.md]

**Q29. What if readings come hourly, not every 15 minutes?**
**A:** Unsafe in simulation: a post-hoc study found hourly readings missed far more outages than quarter-hour ones, and half-hour readings were inconclusive. Its code is lost, so we no longer quote its numbers. We ask for quarter-hour readings. [docs/process/LOST_HISTORY.md]

**Q30. Does your meter-drift monitor work?**
**A:** Partly. Half under-reporting was caught within 14 days in 0.527 of episodes. Drift of 2% per week was never detected in 8 weeks: that hypothesis was not supported. [P12-03]

**Q31. Did you use SHAP or LIME?**
**A:** Not on the product: they estimate how inputs move a black-box score. Ours needs no estimate: the score's log-odds is exactly the prior's log-odds plus the log-likelihood ratio, both shown on the evidence card. SHAP inspected only the comparison classifiers. [ui/panels/detail.py, report/sections/07_explanation.tex]

**Q32. Can you tell a real surge from a bad reading?**
**A:** Only on a constructed day: the transformer sees a demand surge, so the balance holds; a reading ten times too high breaks it and rule V2 flags it. That reading also misled one concurrent verdict; a person still got it. [docs/LIMITATIONS.md, configs/demo_scenarios.yaml]

**Q33. Some approaches check readings against second-by-second grid-frequency signatures. Why not you?**
**A:** A signature check needs one-second data from every meter. SHAHID needs only quarter-hour energy readings and one transformer meter. Where one-second data exists, the two are complementary: a signature authenticates a reading; SHAHID tells lost power from lost data. [README.md, docs/METHOD.md]

**Q34. Can we try it ourselves, without installing anything?**
**A:** Yes: web/shahid_demo.html runs offline in any browser. Replay the stored days, pick a power cut or a data failure from its precomputed library, and try to tamper with the log. Every verdict is a stored pipeline output. [tests/test_web_demo.py]
