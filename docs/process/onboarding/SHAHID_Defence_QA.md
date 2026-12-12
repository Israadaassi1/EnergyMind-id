# SHAHID defence drill: the questions that can hurt us, and how to answer them

Internal. For the pitchers only; not for judges. Everything SHAHID reports is **SIMULATED** on SimBench networks.

**Find out first which package the judges hold.** Two versions are called final, and they differ where it shows on
stage. The answers work for both; where they differ, the text says "package A" or "package B".

| | Package A: `final-submission` (11 Dec, 13:27) | Package B: the judge export built from `zeineb` (11 Dec, 20:06) |
|---|---|---|
| Report | Newer: has the robust balance, map errors and reading-interval figures | Older: has none of these |
| Demo script opens with | The correct outage, `feeder_outage_morning` at 06:45 | The wrong verdict the guard catches, `feeder_outage` at 10:45 |
| Offline web demo and file runner | No | Yes |
| Research paper with the robust balance | Yes | Yes |

Codes in brackets, such as [P14-15], are rows of the claims ledger. "RP" is the research paper, "FR" the project report.

| Part | What it is for | When to use it |
|---|---|---|
| 1. Core kit | The one idea, the numbers, the words to avoid | Learn by heart |
| 2. The 20 dangerous questions | Full coaching: why they ask, what to say, what comes next | Rehearse aloud, first |
| 3. Questions by topic | Shorter answers on everything else | Split between pitchers |
| 4. Rapid fire | One-breath answers | Warm-up, morning of the pitch |
| 5. Drill plan and score sheet | How to practise | Every session |
| 6. Settle before stage | Things only the team lead can decide | Today |

---

# Part 1. Core kit

## The one idea

When meters go silent, the meter at the transformer is still counting.

- **Only the data stopped:** the customers still use power, so the transformer shows energy nobody reported.
- **The power stopped:** they use nothing, so nothing is unexplained.
- **Not clear:** SHAHID does not guess. A person decides.

Two quantities carry the whole method. **R** is the unexplained energy at the transformer. **M** is what the silent
customers would normally use. R near zero means power lost. R near M means data lost.

## How to answer anything hostile: four beats, 30 seconds

1. **Concede** what is true. "Yes, that is a real limit."
2. **Fact.** One number, with its context.
3. **Safeguard.** What the system does about it.
4. **Stop.** Do not fill the silence. Let them ask the next one.

A judge who catches one overstatement doubts everything after it. A limit you name first costs almost nothing.

**When you do not know:** "We did not measure that, so I won't give you a number." Then stop.
**When a judge is right and we are wrong:** "You're right, that sentence is too strong. The accurate version is…"

## Numbers to know by heart (all SIMULATED)

| Say it like this | Exact value | Source |
|---|---|---|
| "On a held-out urban network it decided about 72 percent of events" | 0.723 | [CLF-03] |
| "When it decided, it was right 99.5 percent of the time" | 0.995 | [C7-01] |
| "Pooled over four networks, it missed 2 of 391 outages" | 2 of 391; 95% interval 0.0006 to 0.0184 | [P14-15] |
| "It called none of 577 communication failures an outage" | 0 of 577; 95% interval 0 to 0.0064 | [P14-16] |
| "It identifies 42 to 67 percent of outages on its own" | 0.424 to 0.670 on those four networks | [P14-02] |
| "On quiet data it still raises 9 to 33 false outage verdicts a year" | 9.3 to 33.3 per transformer-year | [P14-04] |
| "Typically 30 minutes, at most 90" | median 2 intervals on the urban network; p90 6 intervals | [P14-09] |
| "Our own old rule closed 0.9 to 1.8 percent of real outages" | 24.1% with 10 kW of load-shaped theft | [CP10-T0] |
| "We promised 1.93 items a day and got 4.55" | 4.5505, against 9.7992 before | [P11-09] |
| "The robust balance cuts missed outages under heavy theft from 25 percent to 1" | 0.248 to 0.011; coverage 0.50 to 0.26 | [PAPER-05] |

## Never say, say instead

| Never say | Why it is dangerous | Say instead |
|---|---|---|
| "No false outages" | The detector raises 9.3 to 33.3 a year on quiet data [P14-04] | "It called no labelled communication failure an outage" |
| "97 percent probability" | It is not a frequency; calibration error over all groups is 0.494 [P2D-09] | "Evidence strength 0.97, on a scale from zero to one" |
| "Validated", "deployed", "proven" | No field data, no operator, no utility | "Evaluated in simulation" |
| "Real time" | The console replays simulated days | "Replayed", "recomputed on a simulated day" |
| "STEG needs", "STEG has" | We have had no contact with STEG | "We would ask STEG whether…" |
| "It detects theft" | It does not; theft is something it must survive | "We measured what theft does to it" |
| "Secure sharing", "signed by each node" | The prototype uses shared demo keys | "A tamper check in the prototype; per-node keys are a design" |
| "The robust balance is in SHAHID" | It is a study in the paper, not in the console | "Our paper tests it; the product does not use it yet" |
| "It saves money" | We priced the costs, not the benefit | "We have not claimed a positive return" |
| "Everything is reproducible with one command" | One command covers only part of the results | "Every number has its own command in the ledger" |

---

# Part 2. The 20 dangerous questions

Each has the same shape. **Say** is the spoken answer, under 30 seconds. **If they push** is the next level
down. **Trap** is the mistake that loses the point.

### D1. "Per transformer, per year, how many outages will you report that never happened?"
**Why they ask:** real outages are rare, so a grid engineer looks at quiet days first. Our slides show 0.000.
**Say:** "On quiet data the frozen detector raises 9 to 33 false outage verdicts per transformer-year. Our zero counts labelled communication failures only. That is why no crew moves without a person, and why small silences are watched first." [P14-04, P14-16]
**If they push:** "With one real outage a year, about 2 percent of raw outage verdicts would be real. With ten a year, about 17 percent. [P14-05] The verdict is a reason to look, not a reason to drive."
**And under your new policy?** "We have no false-verdict rate for version 1.2. We measured its load. On quiet rural data it raises an immediate alarm about once every four days per transformer. That is more than version 1's immediate alarms, and we accept it because a person sees each one." (0.2432 per transformer-day [P11-10]; version 1 in `results/p11/policy_eval.json`, `conf_rural2_ff/table`, `immediate_alarms`)
**Trap:** repeating the video's phrase "no false outages". If quoted at you: "That line means labelled communication failures. On quiet days there are false verdicts."

### D2. "This results table is the one we scored in Phase 1. What is new?"
**Why they ask:** it is true. The detector table in the Phase 1 proposal has the same networks and values.
**Say:** "The detector is the same on purpose: we froze it so results stay comparable. New in Phase 2: a working escalation policy with a guard and a re-check, meter-health monitoring, poisoning tests, live fault injection, and the robust balance in our paper." [FR, changes since Phase 1]
**If they push:** "The biggest finding is about ourselves. We tested our Phase 1 escalation rule and found it closed real outages with nobody looking. We fixed that." [CP10-T0, P11-01]
**Trap 1:** calling these new: the classifier comparison, the failed version 2 and the shared-parameter test. All three are in our Phase 1 proposal. The console existed there as a preview; now it runs the new policy.
**Trap 2:** the report says "two grids that no earlier work had used". Those two were already reported in Phase 1. Say: "Never used before that one run, first reported in Phase 1."

### D3. "Your screen says 0.97. So you are 97 percent sure?"
**Why they ask:** confidence scores are a goal of the challenge, and most teams get this wrong.
**Say:** "No. It is evidence strength, under an assumption that both causes are equally likely. On labelled events the extreme scores match reality. Over all silent groups they do not, so we never call it a probability." [P14-06, P2D-09]
**If they push:** "The gap comes from base rates. Most small silences are just lost data, and the equal prior ignores that. The expected calibration error over all groups is 0.494." [P2D-09]
**If they quote the report** ("a calibrated value is shown to operators"): "That sentence is wrong. We fitted that map in a study. The console shows only the evidence strength." [P14-08]
**Trap:** defending the report's sentence. The judge can open the console and check.

### D4. "Zero real outages closed. Isn't that just how you built the simulator?"
**Say:** "Partly, yes, and our report says so. In our simulator a meter without power never delivers its reading, so the re-check always catches it. What we show is that the rule is right if meters behave that way. Real meters must confirm it." [P11-01]
**If they push:** "Version 1 ran on the same simulator and did close real outages, 2 to 75 per test family. So the result is not automatic. The rule matters." [P11-01]
**If they go deeper (mixed groups):** "A re-check closes when more than half the meters deliver. A small outage inside a large communication failure could hide there. We found none in our stored cases, but we do not split mixed groups. It is a listed limitation." [P11-12, limitation 38]
**Trap:** saying "zero, guaranteed".

### D5. "You wrote the simulator and the detector. Of course it works."
**Why they ask:** it is the strongest scientific objection to the whole project.
**Say:** "That is our biggest threat to validity, and the paper says so. Energy is conserved in our simulator, which favours an energy balance. Two things limit the risk: thresholds were frozen before the test networks, and the detector cannot read the labels." [RP, threats to validity; limitation 2]
**If they push:** "We also swapped the transformer signal for one shifted by a week. Outage recall collapsed to 0.103. So it uses the physics, not a side channel. [C7-06] That rules out a leak. It does not replace real data."
**Trap:** claiming that held-out networks prove it works in the field. They are the same simulator.

### D6. "So it cannot decide about half of the outages. What good is that?"
**Say:** "On its own it identifies 42 to 67 percent of outages. Almost all the others are not lost: it says 'not sure' and gives a person the evidence. Pooled, it missed 2 of 391. We traded automation for safety." [P14-02, P14-15]
**If they push:** "Size matters. On development data it decides 0.806 of whole-feeder events but only 0.224 of single-connection ones. One house uses too little energy to stand out at the transformer." [CP10-T4]
**Trap:** giving accuracy without coverage. Always say both in one breath.

### D7. "You promised 1.93 items a day. You deliver 4.55. You failed."
**Say:** "Yes, we missed that promise. We more than halved the load, from 9.8 to 4.55 items per transformer-day on the rural network. On that rural network, the only policy that met 1.93 closed real outages with nobody looking. We chose safety and reported the miss." [P11-09, P11-21]
**If they push (district scale):** "For 149 substations at five minutes an item, that is about 57 operator-hours a day. It is too much, and it is the main thing to fix before a pilot." [RP, policy section; BIZ-07]
**What drives it?** "One- and two-meter silences: 4.2978 of the 4.5505. We assume 1 percent of readings are lost at random. Waiting four hours instead of one brings it to 3.7131, and small outages wait longer." [P11-10, P11-17]
**Trap:** proposing a fix as if it were tested. "Grouping them into one review is an idea; we have not measured it."

### D8. "Where is the AI? This is a formula."
**Say:** "It is a statistical model fitted on each network's own fault-free history, with a learned rule for when not to decide. We trained neural networks and boosted trees too. Under the same safety limits they missed more outages, so we did not ship them." [CLF-02]
**If they push:** "On validation: 0.036 of outages missed for ours, 0.089 for logistic regression, up to 0.250 for the neural network. [CLF-02] The simpler model won, and an operator can check it against two meter readings."
**Trap:** getting defensive or inflating it. "It is simple on purpose" is a strong answer.

### D9. "Your own study shows the classifiers raised zero false alarms on quiet days. You hid that."
**Why they ask:** it is true, and it is in our ledger.
**Say:** "It is in our study, and it is a real advantage of theirs: zero, against about 40 a year for ours on the urban network. But the neural network missed 16 to 23 percent of outages there. We prefer false alarms a person can dismiss." [CLF-08, CLF-06]
**If they push:** "They had 202 outages to learn from, on one network. With real labelled data the answer could change, and we would run the comparison again." [CLF-01]
**Trap:** saying the classifiers were worse at everything.

### D10. "A simple z-test nearly matches you, with fewer false alarms. Why all this?"
**Why they ask:** the paper's main table shows it.
**Say:** "Fair. On the held-out network the z-test missed the same share and was quieter on days without events. Ours decided more events, 0.723 against 0.636, and one interval sooner. Both use the same balance. The energy balance is the contribution, not the exact test." [RP, held-out table]
**If they push:** "We selected our test on development data under fixed limits and kept it. Switching after seeing the held-out results would have been cherry-picking."
**Trap:** pretending the gap is large.

### D11. "Outages do not start on the quarter-hour. Yours do."
**Why they ask:** it is the sharpest technical hole in the headline numbers.
**Say:** "Correct, and it matters. When outages start inside an interval, missed outages rise from 0.016 to 0.048 on two networks. Our paper's robust balance ignores that first partial interval. On four networks it brings the miss rate down to 0.011." [PAPER-08, PAPER-05]
**If they push:** "On the development network it was 0.0875, above our own limit. [P2D-07] Our first fix, version 2, failed its test, so we rejected it and said so. [P2C-05] The robust balance came later and is not in the console."
**Under policy 1.2?** "Not measured with such starts."
**Trap:** quoting the headline miss rate as if it covered this.

### D12. "If the robust balance is so much better, why is it not in the product?"
**Say:** "Because we finished it on 10 December, after the freeze. We tested it once per network, on networks we had already used. Before it goes in the console we must re-measure the operators' workload, because it abstains more." [PAPER-05, protocol 17]
**If they push (the price):** "Under heavy theft it decides only 26 percent of events. It also gives up about half of version 1's correct verdicts there. [PAPER-05, PAPER-06] It does not make the evidence stronger. It stops the method from trusting a balance it cannot predict."
**If they push (was the rule really written first?):** "We wrote the rule before running the other networks, but protocol and results entered git in one commit. So git cannot prove the order, and I will not claim it does."
**Trap:** "every protocol was committed before its run". That holds for the earlier Phase 2 protocols, not for this one.

### D13. "Show me a biased meter being caught."
**Why they ask:** biased readings are named in the challenge.
**Say:** "Large errors, yes. A meter under-reporting by half was flagged in 89 percent of development cases. Small offsets, no: we detect them no better than chance. Slow drift of 2 percent a week also failed our test. We report both." [P12-02, P12-03; RP, meter table]
**If they push:** "One small meter barely moves the transformer total, so quarter-hour energy alone is too weak. The flag is also slow: within 14 days in 0.527 of development cases and 0.34 on the second network." [P12-03, P12-05]
**Trap:** saying "we detect bias". We detect gross under-reporting.

### D14. "In your collective defence, what does node B learn from node A? How does it know A sent it?"
**Why they ask:** shared learning is a full goal of the challenge, and ours is the thinnest.
**Say:** "Today, very little, and we measured that. Sharing noise settings gave 0.96 against 0.978 for learning locally. What transferred was the frozen thresholds. On identity: the prototype only detects tampering. Proving the sender needs one key per node, which is designed, not built." [P2D-10, sharing protocol]
**If they push:** "The nodes exchange files on one machine. Our real contribution is the attack study. With two bad sites of six the mean breaks and the median holds. With three, all of them break." [P13-02, P13-04]
**And your fix?** "Accept only shared values that make a node more cautious. That held at three of six, but we designed it after seeing the failure, and only on development data." [P13-06]
**Trap:** "federated learning", "secure exchange", "three substations". They are three simulated nodes on one network.

### D15. "Can I reproduce your results with one command?"
**Say:** "Not all of them. A quick check and the demo run in minutes. The full pipeline command rebuilds the Phase 1 results and takes far longer than the two hours our documents estimate. Phase 2 numbers each have their own command in the claims ledger." [claims ledger]
**If they push:** "A fresh clone reproduced 177 of 178 result files in October, and the one difference was added rows, not changed values." [CP11-REPRO2]
**Trap:** repeating the report's line that one command "regenerates everything" in "about two hours". It does not.

### D16. "Your Phase 1 repository history is gone. Why should we believe the tests came before the results?"
**Say:** "For Phase 1 you cannot verify it, and we say so in the report. The history was lost and rebuilt. What you can do is rerun the code. For Phase 2, protocols 11 to 15 were committed before their runs, and git shows it." [LOST_HISTORY, CP11-REPRO2]
**If they push:** "Unproven, not disproven. Please weigh the results you can rerun more than our word."
**Trap:** a long story about how it was lost. One sentence, then stop.

### D17. "Did an AI write this project?"
**Why they ask:** every jury asks now. Our paper discloses it, so hesitation looks like hiding.
**Say:** "We used an AI assistant, Claude, to write and run part of the code, including the robust-balance experiment, and to draft and edit text. Our paper says so in its acknowledgment. We are responsible for the content, and we can defend every choice." [RP, acknowledgment]
**If they push:** "Ask me how any part works." Then explain R and M on paper, in your own words.
**Keep separate:** the product contains no language model. Explanations are fixed templates filled from the record.
**Trap:** a denial, or "only for grammar". Both are contradicted by our own paper.

### D18. "What if your map of which customer is on which transformer is wrong?"
**Why they ask:** every utility has errors in these records.
**Say:** "It hurts. On our development network one wrong customer broke a safety limit in 2 of 10 random draws, and in the worst draw a quarter of outages were missed. So the map must be checked before any pilot." [PAPER-03, PAPER-04]
**If they push:** "The robust balance treats a missing customer as one more unknown load. With three missing, missed outages fall from 0.092 to 0.010 and coverage falls from 0.57 to 0.45. That is in the paper, not the console." [PAPER-05]
**Trap:** "utilities know their maps".

### D19. "Does Tunisia even have transformer meters?"
**Say:** "We don't know. It is the first question we would ask STEG. Without one, SHAHID has no witness: it gives no verdict, says why, and sends the case to a person. It will not pretend." [policy v1.2, limitation 6]
**If they push (cost):** "Our lower reference for the meter alone is 490.04 dinars per substation, converted from a retail price. We have no STEG price." [BIZ-06]
**If they push (value without it):** "A transformer meter also supports loss accounting, so a utility may want it for other reasons. That is our reasoning, not a finding."
**Trap:** implying that STEG has them, or has agreed to anything.

### D20. "Your live demo shows your AI being wrong with 0.999 confidence. Why would I trust it?"
**Say:** "Because we show it. One powered meter joined a 37-meter outage and fooled the detector. The detector's answer stayed wrong. The guard saw that the evidence fitted neither cause and sent it to a person. Trust comes from catching that, not from hiding it." [EXP-01, P11-03]
**If they push:** "One demo day is an illustration, not a rate. Across our stored records, no such case passed the guard unflagged. Its price is sending 2 to 11 genuine communication failures per family to a person." [P11-03, P11-06]
**Trap:** saying the system "corrected" itself. The verdict is never changed. Only who handles it changes.

---

# Part 3. Questions by topic

## 3A. The problem and why it matters

### A1. "Why not just phone the customers?"
**Say:** "You can, and an operator may. SHAHID tells them which silences deserve the call. Many are only lost data. Customers may also be asleep, away, or without a working phone." (reasoning, not measured)

### A2. "Meters send a last-gasp message when power fails. Problem solved?"
**Say:** "Where last gasps work, use them. Published utility experience says they arrive least reliably in large outages: 82 percent for one meter, under 20 percent in a widespread one. SHAHID is for when the message does not come." [RP, related work]
**If they push:** "We did not compare against last-gasp or pinging on the same data. It is on our next-steps list."

### A3. "Doesn't STEG already see outages in its control room?"
**Say:** "Control systems typically watch the high and medium voltage network. We target one section of low-voltage street failing while its transformer stays live. We have not spoken to STEG, so I cannot say what they see." (first sentence: general knowledge)

### A4. "Who is the user?"
**Say:** "A distribution operator who sees a group of meters go silent and must choose: send a crew, send a technician, or wait. We designed for that person. No operator has tested it yet." [C9-01]

### A5. "Which of the four challenge goals did you really meet?"
**Say:** "Strongest: telling a grid event from a data problem, and human escalation. Solid: explanations and a tamper-evident log, not tested with people. Thinnest: shared learning, which is a design, an attack study and a file demonstration." [brief coverage]
**Trap:** "all four, fully".

### A6. "What exactly is new compared with the literature?"
**Say:** "Not the parts. Energy balances, abstention and hash chains are known, and the paper says so. New is combining them for one question, lost power or lost data, and measuring where it breaks, including our own escalation rule." [RP, related work]

## 3B. The method

### B1. "Explain it to a non-engineer."
**Say:** "Ten houses stop answering the phone. Did they leave, or is the line cut? Look at the water main for the street. If water still flows to those houses, they are home. Our water main is the transformer meter."

### B2. "Where does M, the expected energy, come from?"
**Say:** "From each silent customer's own last 14 days: the average for the same quarter-hour, adjusted by how unusual they were just before the silence." [METHOD]
**If they push:** "Heatwaves, Ramadan and holidays would strain that forecast. The paper lists it as a threat." [RP, threats to validity]

### B3. "Why a Student-t with 4 degrees of freedom? Why a prior of one half?"
**Say:** "Both are hand-set, and we say so. Heavy tails stop one extreme reading from deciding the case. The equal prior means the score weighs the evidence only. It is not a claim about how often outages happen." [RP, method]

### B4. "Why 0.03 as the threshold?"
**Say:** "We fixed three limits first: missed outages, false outages, and quiet-day false verdicts. Then, on development data only, we took the band that decides the most while respecting all three. That was 0.03." [C5-05]
**If they push:** "Two earlier selection rules failed. One met the false-alarm budget but missed 0.366 of outages. We kept both failures in the record." [C5-04]

### B5. "How fast is it?"
**Say:** "Usually 30 minutes after the silence starts, at most 90. On two of the five networks the typical time was 75 to 90 minutes. That excludes the time a person needs to act." [P14-09]
**If they push:** "It has to wait for two missing quarter-hours. It is for telling causes apart, not for protection."

### B6. "What about solar panels?"
**Say:** "Rooftop solar shrinks the signal, because silent customers may be importing almost nothing. At midday with doubled solar it abstains on 0.472 of cases instead of guessing." [C6-06]

### B7. "Two failures at once, as in a storm?"
**Say:** "That is one of our worst cases. An outage and a communication failure at the same moment merge into one group, and 0.373 of those outages are missed by the detector. Storms do exactly this, so I would not deploy it for storms today." [C6-06]
**If they push:** "We have the case as a demo day. The outage is missed there, on purpose." [demo scenario both_at_once]

### B8. "What if 10 percent of readings are lost, not 1?"
**Say:** "It degrades past our limit: 0.135 of outages are missed, mostly because the silent group never forms cleanly. Communication quality is a requirement, not a detail." [C6-07]

### B9. "What if the transformer meter itself is wrong?"
**Say:** "A 2 percent gain error raises missed outages from 0.013 to 0.046. If the meter is missing, frozen or far too low, the witness check refuses a verdict. One that reads too high can slip through. That is a listed limit." [C6-04, limitation 6]

### B10. "The transformer meter may use the same concentrator as the customers."
**Say:** "Then the witness goes silent with them. The policy sends that to a person as one upstream item. We built that path but have no measured detection rate for it." [RP, open failure paths]

### B11. "Daily or hourly readings would be enough, surely?"
**Say:** "Hourly is unsafe. In simulation 0.264 of outages were missed, against 0.016 at quarter-hour readings. Half-hour readings stayed inside our limits but decide more slowly." [PAPER-08]
**Trap:** two other figures are in circulation. The prepared judges' Q&A says the study's code is lost, and the business case still quotes 0.245 from that old study. The research paper measured it again: use 0.264, in both packages.

### B12. "What happens in the first two weeks, or late in the evening?"
**Say:** "For the first 14 days there is no verdict: it needs history. In our day-by-day replay, silences after 22:30 also get none, because the day's data ends. A continuous deployment would not have that second gap, but we have not built one." [limitation 35]

### B13. "Can you tell a real demand surge from a bad reading?"
**Say:** "On one constructed day, yes. A real surge shows at the transformer too, so the balance holds. A reading ten times too high does not, and it is flagged. That bad reading also pushed one nearby verdict wrong, and a person still got it." [demo scenario surge_or_bad_reading]
**Trap:** this day exists only on the `phase2` branch, in neither package. Bring it up only if the stage console has it, and never as a detection rate.

## 3C. Data and simulation

### C1. "The grids are German. Why should Tunisia care?"
**Say:** "The physics is the same; the consumption is not. These are German benchmark networks with 2016 profiles. We claim nothing about Tunisian load. Step one of any pilot is replaying real Tunisian history." [limitations 1 and 4]

### C2. "Why not use real public data?"
**Say:** "We know of no public dataset with customer readings, a transformer meter, the communication layer and the true cause of each silence. Without the true cause we could not score ourselves. So we simulated, and we label everything." [RP, dataset]

### C3. "How did you simulate the anomalies? Is a pattern giving the answer away?"
**Say:** "We open a line and re-solve the power flow for an outage. For a data failure we stop the readings and deliver them late. Both hit the same sets of customers, so the pattern of silence carries no clue." [RP, dataset; anomaly_generation]

### C4. "Could the detector see the labels?"
**Say:** "No. Truth and labels are stored separately, and an automated test fails if the detector opens them." [test_no_leak]

### C5. "Was the test network used for tuning? Even a little?"
**Say:** "No. Thresholds came from one development network and were frozen. The urban network was evaluated once. For Phase 1, git can no longer prove that order. The profile version 1.2m was defined after seeing results, so we label it development-only." [LOST_HISTORY, P11-18]

### C6. "Is there any untouched data left?"
**Say:** "Not in our set. Every network has been used at least once. That is why we call the robust balance tested on other networks, not confirmed on untouched data." [RP, setup]

## 3D. Statistics

### S1. "Two misses out of 391. How sure is that?"
**Say:** "The 95 percent interval goes up to 1.8 percent. And it describes our simulated mix of events, not a field guarantee." [P14-15]
**If they push:** "We pooled after seeing the individual results, so it is descriptive." [P14-15]

### S2. "One hundred percent outage precision?"
**Say:** "On 73 outage verdicts on labelled events, on one network. With realistic event rates precision drops sharply, to about 2 percent at one real outage a year." [RP, threats to validity; P14-05]

### S3. "Why not report an F1 score?"
**Say:** "It hides what matters. The two errors cost very different things, and it ignores abstention. We report missed outages, false outages and the share decided, side by side." (reasoning)

### S4. "Your miss rate is tiny because 'uncertain' does not count as a miss."
**Say:** "Right, and that is why we always show the share decided beside it. An uncertain case goes to a person, but it costs time. Outage recall, which counts it against us, is 42 to 67 percent." [P14-02]

## 3E. Machine learning

### E1. "Your neural network was badly trained. Of course it lost."
**Say:** "It overfitted: training score near 0.999, validation 0.91 to 0.94. We had 202 outages to train on. We do not claim that classifiers cannot work, only that these, on this data, broke our missed-outage limit." [CLF-12, CLF-01]

### E2. "Why not an LLM?"
**Say:** "An operator needs the same answer twice, and every number must be traceable. A template guarantees that. A language model can invent a figure. We see no benefit worth that risk here." [limitation 21]

### E3. "Why not plain anomaly detection?"
**Say:** "We tried Isolation Forest. It sees that something happened, with an AUC of 0.95, but on the cause it scores 0.41, worse than a coin. It called 92 percent of data failures outages." [CP10-T6]

### E4. "Did you use SHAP or LIME?"
**Say:** "Not on the product, because nothing needs approximating: the score comes from two energies and their spreads, all shown. We used SHAP only to inspect the comparison classifiers." [FR, explanation section]

### E5. "Does it learn over time?"
**Say:** "Its noise settings are fitted on each network's own quiet history. Our plan is to refit them every 90 days. It does not retrain from operator decisions: those go to the log, never back into a verdict." [business case, section 4]

## 3F. Policy and the human

### F1. "Who is responsible when it is wrong?"
**Say:** "The operator decides on every crew, so responsibility for action stays with the utility. The system's job is to leave evidence: what it saw, what it said, and who approved. It cannot dispatch or disconnect anyone." [escalation table]

### F2. "What does it do without a person?"
**Say:** "One kind of thing: it holds a confident data-failure verdict as provisional and re-checks it. If the stored readings arrive, it closes. If not, a person gets it after eight hours." [policy v1.2]

### F3. "Eight hours in the dark before anyone looks?"
**Say:** "Yes, in the worst case: a real outage that the detector confidently calls a data failure waits about 8 hours. That is rare, 2 of 391 pooled, but long. Four hours is possible. A utility should set it from real repair times." [P11-04, P14-15]
**If they push:** "Eight hours is a design choice, not an optimum. Our simulated failures last 1 to 4 hours, so by 8 hours their stored readings have arrived. Only a utility knows the real durations." [CP12-T2b]

### F4. "Operators will just click approve."
**Say:** "That is the known risk of automation. The console flags approvals made in under five seconds, and it requires a reason to override, defer or escalate. We have not tested whether that works with real operators." [limitations]

### F5. "One house loses power. How long until someone knows?"
**Say:** "That is our blind spot. One or two meters carry too little energy. They are watched for an hour, then a person sees them. The median was 2.5 hours in our variant tests." [P11-23]

### F6. "Your first rule closed real outages. How did that ship?"
**Say:** "It was in our Phase 1 design and only ever ran in simulation. We tested it and found the fault ourselves: 0.9 to 1.8 percent of real outages. Finding that is the reason version 1.2 exists." [CP10-T0]

### F7. "You report no false outages, but the policy raises them?"
**Say:** "Yes, those are two levels. The detector called none of the labelled data failures an outage. The policy can still alarm on one. As first built it did so for 23 percent on one rural test. Our revised profile brings that to about 1 percent." [P11-14, P11-18]
**If they push:** "We defined the revision after seeing that failure, so it is not an independent confirmation." [P11-18]

## 3G. Explanations, trust and the log

### G1. "How do you know operators understand the explanations?"
**Say:** "We don't. We planned a study with people and could not recruit participants in time, so we cut it and said so. We did check that all 271 explanations contain only numbers from their own record." [P15-01, limitation 32]

### G2. "271 out of 271 sounds meaningless for a template."
**Say:** "It is a property of the code, not a measure of usefulness. It matters because an explanation that misquotes its evidence is worse than none." [P15-01]

### G3. "A hash chain on your own laptop? I can rewrite all of it."
**Say:** "Correct. It catches an edit, a deletion or a cut. Someone who controls the machine can rebuild the whole chain and its anchor. In production the anchor must be signed or kept elsewhere. That part is not built." [limitation 37]
**Trap:** "tamper-proof", "blockchain". Say "tamper-evident".

### G4. "French? Arabic?"
**Say:** "English only today. Because the explanations are templates, a translation would keep the same numbers and logic. It is not built."

## 3H. Sharing, security and privacy

### H1. "What leaves a substation?"
**Say:** "A few unit-free noise settings and, optionally, anonymous summaries of confirmed events. Never readings, customer or meter identities, or the network map. The format rejects any extra field, and a test checks that." [sharing protocol]

### H2. "Is that legal in Tunisia?"
**Say:** "We designed for data minimisation and read the 2004 data-protection law. We are not lawyers and claim no compliance. A pilot would need a legal review." [sharing protocol, section 5]

### H3. "What if someone falsifies a customer's meter and the transformer meter together?"
**Say:** "Then any balance fails, ours included. We did not test it. The physical security of the transformer meter is an assumption of ours." [limitation 30]

### H4. "Half your peers are malicious. Then what?"
**Say:** "We claim no robustness there. At three of six every standard rule broke. A site can always ignore the bulletins and use only its own data, at almost no cost." [P13-04, P2D-10]

### H5. "Can it catch electricity theft?"
**Say:** "That is not our product. A weekly monitor flags a meter that under-reports heavily, and the finding goes to a person. It never accuses or disconnects anyone." [P12-02]

## 3I. Tunisia and STEG

### T1. "Have you talked to STEG?"
**Say:** "No. No contact, no data, no validation. We used public press reports for context, and no result depends on them." [limitations]
**Trap:** any softer wording, such as "we are in discussion".

### T2. "Rolling power cuts are Tunisia's real problem. Does it help?"
**Say:** "Not directly. In a planned cut the transformer usually goes dark too, so our witness is gone. The policy sends one upstream item to a person, or only informs if the cut was announced. Built, but never measured." [action catalogue H2]
**Trap:** older notes say "nothing is built". That is out of date.

### T3. "Theft and losses are high here. Does it survive?"
**Say:** "Constant theft changes nothing. Theft that rises and falls with the load is the problem: at 10 kilowatts the detector missed 0.241 of outages. The robust balance in our paper fixes the misses by abstaining much more." [C6-05, PAPER-05]
**If they push:** "Our simulated theft follows the load perfectly, which is the easiest case for that fix. Real theft is messier." [RP, threats to validity]
**Careful:** two figures for the same 10 kW test are both right: 0.241 on the development network [C6-05] and 0.248 pooled over the other four [PAPER-05].

### T4. "What would a first pilot look like?"
**Say:** "One substation, no live decisions. Replay its past data, compare our verdicts with the real outage log, check the customer map, and stop if missed outages exceed the agreed limit. It needs a transformer meter and quarter-hour readings." [RP, next steps]

## 3J. Business

### J1. "What is the return on investment?"
**Say:** "We do not claim a positive one. We can price the costs, but not the benefit, because that depends on STEG's real failure rates and crew costs. A pilot would measure exactly that." [business case]

### J2. "What does it cost?"
**Say:** "Our first-year estimate for a district of 149 substations is about 113 to 354 thousand dinars. That is not an upper bound: we have no STEG prices, and the meter price is a reference, not a quote." [BIZ-12]

### J3. "The operator time costs more than the crews you save."
**Say:** "It might, today. Review alone is about 56 to 237 thousand dinars a year per district, depending on the wage, and a crew visit is 35 to 105. Cutting the small-silence load comes first. We would rather show you that than hide it." [BIZ-07, BIZ-03]

### J4. "Does it scale to the whole country?"
**Say:** "Computing does: about 13 seconds per transformer-year on one laptop. People do not, at today's review load. And that is a compute figure. We have never run a live system at scale." [BUS-04]

### J5. "Why would a utility buy this and not build it?"
**Say:** "They could: the code is open under an MIT licence. What we bring is the measured part: where the method fails, and what a safe escalation rule looks like." [LICENSE; RP]

## 3K. Engineering

### N1. "Can I plug it into our system tomorrow?"
**Say:** "Not as a live service. It reads files with customer readings, arrival times, transformer energy and the customer map, and writes structured records. The formats are documented. No real utility feed has been through it." [integration guide]

### N2. "What if your input has a meter it does not know?"
**Say:** "The core code would file that reading in the wrong place. It is a documented defect, and the integration guide requires a check before the detector." [limitation 36]
**Package B only:** "A runner does that check before the detector, and reports what it drops. It has only seen simulated data."

### N3. "How do you know your documents match your code?"
**Say:** "A checker compares the numbers in our documents with a ledger, and the ledger with the result files. It checks numbers, not wording. That is why a sentence can still be too strong, and we correct those when you find them." [claims ledger]

### N4. "Is it real time?"
**Say:** "No. The console replays stored simulated days. It can also inject a new fault into a simulated day and recompute it. Nothing is connected to a live grid."

## 3L. Demo questions

Rehearse the order of the package you will run, and only that one.

- **Package A:** `feeder_outage_morning` at 06:45, `concentrator_comms` at 15:00 then 23:45, `feeder_outage` at 10:45.
- **Package B:** `feeder_outage` at 10:45, `concentrator_comms` at 15:00 then 23:45, then back to the first. Its opening case
  is the wrong verdict, so D20 is the question to expect first.

### M1. "Is this scripted?"
**Say:** "The days are stored simulations, yes. The verdicts come from the real pipeline, not typed in. If time allows I can inject a fault now and it will be recomputed."
**Before you offer:** it refuses a start after 22:30 and events shorter than 30 minutes. Rehearse one that works.

### M2. "Why does the morning outage take 30 minutes to decide?" (package A order)
**Say:** "Thirty-six meters stopped at 06:00. The system needs two missing quarter-hours, so it decided at 06:30. They would normally use 4.65 kilowatt-hours, and the transformer saw none of it." [package A demo script]
**Careful:** other scenarios show 37 or 38 meters. Say the number on the screen.

### M3. "Why did the concentrator case not go to anyone?"
**Say:** "Those customers have power. It waits in its own lane, with a re-check due 8 hours after the silence began. The stored readings did arrive, so it closed. Had they not, a person would have it." [policy v1.2]

### M4. "The screen looks different from your video."
**Say:** "We restyled the console after recording. The verdicts and the logic are the same." (only if the newer version is on stage)

### M5. "Can I try it myself?" (package B only)
**Say:** "Yes. This page runs offline in any browser. Pick a power cut or a data failure and see what SHAHID answered, including where it was wrong. Every answer was computed in advance by the same pipeline." [web demo]
**Trap:** "live" or "it is computing now". The page replays stored results.

### M6. The demo crashes.
**Say:** "I'll continue on the recording. It is the same console." Play the fallback video. Never debug on stage.

## 3M. Team and process

### P1. "Who did what?"
**Say:** each person answers for their own part, in one sentence. Agree on the sentences before the day.

### P2. "What would you do differently?"
**Say:** "Back up the repository from day one. And test our own escalation rule before the detector, because that is where the dangerous mistake was." (agree on this as a team first)

### P3. "What is the weakest part?"
**Say:** "No real data. After that, the workload on operators. After that, shared learning. In that order." [limitations]
**Trap:** "we have no weak part", or a weakness that is really a boast.

### P4. "Give me one reason you should win."
**Say:** "We are the team that tested its own safety rule, found that it left real outages unattended, fixed it, and published the failure. In a critical system, that habit matters more than one more percent."
**Trap:** "the only team". You do not know what the others did.

---

# Part 4. Rapid fire

One breath each. One person reads, the other answers within five seconds.

| Question | Answer |
|---|---|
| Real data? | None. All simulated. |
| Any operator used it? | No. |
| Contact with STEG? | None. |
| Can it send a crew? | No. Only a person can. |
| What is R? | Energy at the transformer that nobody reported. |
| What is M? | What the silent customers would normally use. |
| Power lost, R is? | Near zero. |
| Data lost, R is? | Near M. |
| Below which score is it an outage? | 0.03 or less. |
| Above which is it a data failure? | 0.97 or more. |
| In between? | It abstains. A person decides. |
| How many networks? | Five: one for development, four others. |
| Missed, pooled? | 2 of 391 [P14-15]. |
| Reading interval it needs? | 15 minutes. |
| History it needs? | 14 days. |
| Biggest load driver? | One- and two-meter silences. |
| Robust balance in the product? | No. In the paper. |
| Language model in the product? | No. Templates. |
| AI used to build it? | Yes, disclosed in the paper. |
| Promise you missed? | 1.93 items a day; we got 4.55 [P11-09]. |
| Is the log tamper-proof? | Tamper-evident. The anchor is not signed. |
| One wrong customer in the map? | Can break a safety limit. |
| Poisoned sites the median survives? | Two of six [P13-02]. |

---

# Part 5. Drill plan and score sheet

**Roles.** One juror, one answering, one timing and checking this sheet. Rotate every five questions.

| Session | What | Length |
|---|---|---|
| 1 | Part 1 aloud, then D1 to D10, reading allowed | 45 min |
| 2 | D11 to D20, no reading | 45 min |
| 3 | Juror picks any ten and must ask one follow-up each time | 40 min |
| 4 | Full talk, demo, then ten hostile questions on a clock | 30 min |
| Morning of | Rapid fire, then D1, D3, D11, D12, D14, D17 | 15 min |

**Score each answer 0 to 2.**

| Score | Means |
|---|---|
| 2 | Under 30 seconds, one correct number or an honest "not measured", limit named, then stopped |
| 1 | Correct but long, or the limit only came out when pushed |
| 0 | Overclaimed, dodged, argued with the juror, or used a phrase from "Never say" |

Any 0 goes back on the list for the next session. Aim for no zeros and an average of at least 1.5.

**Juror lines to practise against.** These put pressure on tone, not knowledge.

- "That's not what your report says." Answer: "Can you show me the line? If it's too strong, I'll correct it."
- "So it doesn't work." Answer: "It works inside limits that we measured. Here is the one you're asking about."
- "Yes or no?" Answer yes or no first, then one sentence.
- Silence after your answer. Do nothing. Do not add a sentence.
- "Your colleague just said something different." Answer: "Let me correct that. The right figure is…"

**Who takes what.** Decide now, and hand over by name: "That one is for …"

| Area | First | Backup |
|---|---|---|
| Method, data, statistics, machine learning (3B to 3E) | | |
| Policy, human, explanations, demo (3F, 3G, 3L) | | |
| Sharing, security, Tunisia (3H, 3I) | | |
| Business, engineering, process (3J, 3K, 3M) | | |

---

# Part 6. Settle before stage

Only the team lead can close these. Until then, use the wording given above. Points 2 to 6 and 8 are in both packages.

| # | Open point | Why it matters | Questions |
|---|---|---|---|
| 1 | Do the judges hold package A or B, and which console runs on stage? | Report, demo order and web demo differ; the restyled console is on `phase2`, in neither package | 3L, B11, B13, N2, M4 |
| 2 | The report says a calibrated value is "shown to operators". The console does not show it | A judge can check it live | D3 |
| 3 | The report says one command "regenerates everything" in "about two hours" | It covers part of the results and takes much longer | D15 |
| 4 | The report says every Phase 2 protocol was committed before its run | Not shown for protocol 17, the robust balance | D12, D16 |
| 5 | The video says "no false outages" | True for labelled events only | D1 |
| 6 | The report says "two grids that no earlier work had used" | They are already in the Phase 1 proposal | D2 |
| 7 | The AI-use answer follows the paper's acknowledgment. Everyone must give the same one | The report itself does not mention it | D17 |
| 8 | The business case still quotes 0.245 for hourly readings, from a study whose code is lost; the research paper says 0.264 [PAPER-08] | Two numbers for one question | B11 |
| 9 | Who answers which area, and who says the AI-use sentence | Two people answering differently is the fastest way to lose trust | Part 5 |
