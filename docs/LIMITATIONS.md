# Limitations

Read these before any number in this repository.

1. **All data is simulated.** Every reading, outage and communication failure comes from our
   simulator. Nothing comes from a real utility, and there is no STEG or other Tunisian data.
2. **The simulator and the detector were written by the same team.** The detector may exploit
   regularities of our own simulator that real networks do not have. Held-out evaluation on a
   second grid reduces but does not remove this risk.
3. **Energy conservation holds in the simulator by construction.** The power flow conserves
   energy exactly (verified to about 1e-8 MW). Real networks add effects we do not model: phase
   imbalance, meter clock drift, tariff-register semantics, non-technical losses that change over
   time, and transformer-meter outages.
4. **The load and PV profiles are German benchmark data** (SimBench, 2016, 15-minute). They do
   not represent Tunisian consumption, climate or PV uptake, and we have not reshaped them.
5. **Customer diversity is our own uncalibrated model.** SimBench customers are exact scaled
   copies of a few shapes (`docs/process/findings/01_simbench_reality.md`). We add variation with a knob d whose realistic value is unknown.
   All expected-load errors, and therefore detection rates, depend on it (`docs/RESULTS.md` §0 and §7).
6. **Transformer-level metering in Tunisia is unverified.** The whole method depends on a meter
   on the LV side of the MV/LV transformer. We do not know whether Tunisian substations have one.
   The sensitivity runs (`docs/RESULTS.md` §1, `docs/process/findings/06_detectability.md`) report how results degrade with transformer-meter error.
   A witness check (protocol 11 addendum F, development-only, wired into the replay and the console as Unsupported or Upstream item, with no cause or figure shown) sends a group to a person with no verdict when the transformer reading is missing, frozen, or below all of its customers together; a transformer meter that reads high (gain error above 1) passes it unseen. No detection rate is measured: the only transformer faults ever injected are those of the constructed all-paths day, whose events were placed so that each route fires; it demonstrates paths and measures nothing. The check also reacts to meter faults: on that day a large falsified meter shifted the gap baseline enough that later groups read the transformer as implausible (the safe direction: a person decides, but the cause is the meter, not the witness).
7. **No hardware, no real-time or deployed operation.** The detector runs offline over simulated
   files, with decision-time semantics emulated from arrival timestamps.
8. **Meter, communication and unmetered-energy parameters are assumptions**, not taken from any
   standard or utility. See `docs/ASSUMPTIONS.md`.
9. **The escalation table (G3) has not been validated with operators.** The knowledge-sharing
   design (G4) is a proposal with a measured proof of concept (P2D-10, P13-01 to P13-05; P13-06 to P13-09 development-only, post-hoc); the bulletin is a signed schema (T32); three simulated nodes exchange it through a shared folder with a coordinator (T41), a demonstration on files, not a network. Its anonymous failure signatures (EVENTS) come from the console operator's decisions while the two other nodes send placeholders; no study measured whether they help a person, and a member with a valid key can send false events, which reach a caption, never a decision.
10. **Silent groups are formed by common onset.** Two simultaneous events in different zones are
    judged as one merged group (measured in the sensitivity runs).
11. **Small silent groups are often undecidable.** When the expected energy of the silent
    customers is small compared with the uncertainty, the balance cannot separate the causes and
    the detector abstains (`docs/RESULTS.md` §1).
12. **Confidently wrong comms verdicts can happen.** In the smoke demo
    (`results/decision_log_demo.jsonl`) a silent group of 8 meters (7 of them lost power) is called a comms failure with
    probability 0.996. A delayed reading from another meter with unusually high consumption
    inflated the residual; that meter fell silent at the same moment, so the log scores it with the
    outage as one silent group. The outage hypothesis's spread (0.13 kWh) is too narrow for such
    heavy-tailed surprises. Under the current escalation table (rule R3) this call is provisional: the
    system opens a communications ticket and re-checks the stored readings within 8 hours of the
    silence onset, and a person gets the case if too few arrive; it is not handled alone for good. On the held-out grid, missed outages were 0.9% (CI 0–2.8%). They are rare, but
    the confidence attached to them is not trustworthy. Upgrade paths, not done: wait for delayed
    readings before deciding, or widen the single-meter uncertainty. Recommended policy change
    (DESIGN CHOICE, not applied to any reported result): require human confirmation for comms
    verdicts on groups of more than a few meters.
13. **Unmetered energy that follows the load shape** (for example non-technical losses) makes
    outages look like comms failures: 12% missed at 5 kW, 24% at 10 kW (sensitivity runs). The robust balance of
    protocol 17 (a study, not in the console) keeps the missed-outage rate at 0.011 or less on four grids, but at
    10 kW it decides only 0.26 of the events (P17-01).
14. **Single-meter faults** (gain, bias, noise) are not detectable with the Phase 1 method. The
    stuck-meter rule's perfect score is a simulator artefact and is not reported.
15. **Only one grid is truly held out.** The development grid's test-week result reuses the same
    simulated customers as all development. It is a held-out period and seed result, not held-out
    data (AUDIT.md §4).
16. **Escalation rule R3 (automated handling of confident comms verdicts) is unsafe as written.**
    The demo shows a confident wrong comms verdict, and load-shaped unmetered energy produces
    missed outages without raising abstention (AUDIT.md §10). Since policy v1.2 the rule is provisional:
    the console holds the item for a re-check and escalation after 8 h, and opens no ticket on its own: its item card
    names the ticket kind the rule permits (`concentrator_ticket`), which no committed replay writes.
17. **Goal 1 is only partly covered.** Biased, drifting or noisy single meters are not detected
    (`docs/process/findings/08_single_meter.md`). The method diagnoses silent groups, not faulty meters.
    Protocol 12's M1/M2 can run at replay time as a flag only (T44, `shahid/hooks/t44_drift.py`),
    with the thresholds frozen in `results/p12/dev.json` and a calibration on as few as two training
    weeks of the replayed history (only readings that had arrived by 00:00 of the replayed day; a later
    delivery counts as missing), so its false-flag rate there is unmeasured; every flag says drift was measured
    not detectable (P12-03, P12-05). On the test world of `tests/test_t44_drift.py` it flags many meters
    that carry no fault, a drifting meter is not among the meters it names, and only a large meter that halves its
    readings is named: a flag is a prompt to look, not a finding. The weekly R1/R2 review of the replay
    (`demo_day.meter_health`, A-MH-REVIEW) reads every reading of the week before the replayed day, including
    readings delivered after 00:00, and its findings are shown from 00:00: a look-ahead the stored days keep
    until a restamp (I7). `tests/test_meter_health_lookahead.py` reruns every committed scenario: every
    reviewed week holds readings delivered after 00:00, and the findings without them equal the stored ones. That
    holds for these days only; on another world it could differ.
18. **Both grids are the same size class**: about 100 customers on a 0.63 MVA transformer. Transfer
    to much larger or smaller LV networks is untested.
19. **One simulated world per grid.** All episodes on a grid share one customer-diversity draw. We
    re-ran the nominal cell on three more world seeds to show the spread (`docs/RESULTS.md` §7).
20. **Operator load from ordinary data loss** (`docs/RESULTS.md` §5): most silent groups are small random-loss
    groups that end as "uncertain" and, under the escalation table, reach a human. `docs/RESULTS.md` §5 gives the
    rate per transformer-day.
21. **The method is statistical inference with parameters fitted from fault-free data** (anchored
    expected load, gap noise, Student-t likelihood ratio with an abstention band). There is no trained
    classifier and no neural network; a gradient-boosting forecaster was tested and brought no benefit
    at nominal diversity (ledger C4-06). "AI" in the competition's wording refers to this automated
    statistical decision only. A supervised comparison run after the method was frozen is in
    `docs/studies/classifier_comparison/README.md`; it does not change the method.
**Implementation status of the gate and the re-check.** Policy v1.2 (`shahid/policy.py`, protocol 11, `docs/policy_v1_2.md`) executes the meter-count gate and the R3 re-check, counted from the silence onset, and the replay console calls it (profile v1_2m, development-only; `ui/state.py`, `POLICY_PROFILE`). `configs/escalation.yaml` keeps the version 1 rules unchanged; the v1.2 rules live in `configs/policy_v1_2.yaml`. The older study-code versions (`shahid/cp12.py`, `shahid/p2eval.py`) remain the source of the P2C-04 rows. No operator has used the console, and the re-check is only ever shown on replayed scenarios (SIMULATED). Since protocol 11 addendum E (29 Nov, development-only), a communication case does not close while a meter whose late readings are all near zero has fewer than two of them: one late zero reading per meter, or a backlog trickling in one reading at a time, can no longer confirm a communication failure; the case goes to a person at the horizon instead (property tests, `tests/test_policy_props.py`).

**Stage C first attempt.** The first attempt at the policy v1.2 stage C run failed with a corrupt-cache error (BadZipFile): two families wrote and read the same new simulated world at once. Nothing was committed from it; the retry read the completed cache and the code carries a `shortcut:` comment on the race (session log, 25 Nov; `shahid/p11_policy.py:475`). Disclosed here and in the report; not in the registered protocol file.

22. **The meter-count gate closes some real outages with no verdict and no human**: on
    whole-feeder events, outages of feeders with only 1–3 meters whose power returns within the
    1 h WATCH timeout. Simulated feeders can be that small; whether real ones are is unknown.
23. **The communication re-check is evaluated against simulated failure durations only.** Every
    simulated communication failure lasts 1–4 h, so the re-check's cost and benefit at any timeout
    are properties of that choice and of A-COMMS (meters resend stored readings), not of field data.
24. **False outage verdicts on tiny silent groups are a base-rate effect** (`docs/RESULTS.md` §9): rare
    deep-tail residuals at roughly the rate the model allows, multiplied by thousands of random-loss
    groups a year, decided under a 50/50 prior. The resolution limit (`docs/RESULTS.md` §1) does not cover them.
25. **The number checker is a weak guard for two-decimal rates** (ledger CHK-01). Under its rounding
    tolerance every random two-decimal number between 0 and 1 matches some ledger value, and about a
    third of random three-decimal numbers do. The real protection is that the result documents are
    generated from result files; the checker catches most errors of three or more digits and cannot
    catch a wrong two-decimal rate in a hand-written document.
26. **The operator console is a preview on replayed simulation output** (decisions 0006 and 0007).
    It replays stored simulated days, not live data. Its track record and its evaluation view derive
    from simulated labels standing in for field confirmations. No operator has used it.
27. **A powered meter merged into an outage group can make a confident wrong verdict; net export at
    midday makes this easier** (`docs/process/findings/09_net_export.md`, ledger EXP-01 to EXP-03).
    In the `feeder_outage` replay at 10:00, a meter on an energised feeder went silent at the same
    onset and was merged into the outage group. Its consumption formed the whole residual, and the
    outage was called a comms failure with posterior 0.9992. The group was a net exporter, so the
    comms hypothesis was wide and on the other side of zero. A negative gap at midday on its own is
    expected physics, not an error (showcase day). Candidate remedies are untested.
28. **Known issue: a pandas FutureWarning in `shahid/demo_day.py`.** The voltage pivot
    (`pivot_table` on a categorical meter id) warns that the default of `observed` will change. The
    committed replays are not affected (the table is reindexed to every meter); a future pandas may
    change the behaviour. It was left alone so that the committed results keep their code.
29. **Detector version 1 has three frozen quirks** (detector v1 is frozen, I1, decision D4; policy v1.2 does
    not repair them but watches 1-2-meter silences, `docs/policy_v1_2.md`). (a) The minimum-energy gate is
    inactive for the shipped method: `min_expected_kwh` is 0.0 for the bayes method in
    `results/detector_params.json`, so `shahid/detect.py:126` never abstains on small expected energy. (b) A
    silent meter's own late readings that arrive before the decision are counted in the known energy
    (`shahid/detect.py:79,112`) while the expected energy still counts the whole group, so the residual moves
    towards the outage side. (c) A meter with no same-slot history adds zero to the expected energy M
    (`shahid/detect.py:85,99`). We have not measured how often (b) and (c) change a verdict. All numbers in
    this repository come from the frozen code, quirks included.
30. **The two-meter attack defeats any balance check.** Someone who falsifies a customer meter and the
    transformer meter consistently leaves the balance intact, so no energy-balance method, ours included, can
    see it. The physical security of the transformer meter is an assumption, not something we tested. Only
    one-meter under-reporting (ledger P12-06) and the sharing attack (ledger P13-04) are tested; the
    two-meter attack is not. Integrity cases go to a human only (I5).
31. **Stage A of protocol 11 does not use delivered energy.** Stage A routes stored records, and it closed the
    small-group watch when the backlog arrived (`shahid/p11_policy.py:103`). The shipped code
    (`shahid/policy.py:242-243`) also needs the delivered energy to be non-zero, so the code sends at least as
    many cases to a person as stage A did. The zero real outages closed automatically (P11-01) carries over.
    The stage A load figures (P11-05, P11-06) may understate the code's human load. P11-09 is stage B, which
    uses energy.
32. **Explanation usefulness was not measured with people.** The registered people study (protocol 07b,
    `docs/process/people_study/`) was cut on 29 Nov 2026: no outside participants could be recruited before the
    numbers freeze, so Phase 1 promise 2 is not delivered. Only properties of the texts are measured: faithfulness to the verdict record (`tests/test_explain.py`) and,
    under protocol 15, the faithfulness share, the share of decided verdicts that state what would change the call
    and a readability proxy (Flesch reading ease) over the replayed demo logs (P15-01 to P15-03, SIMULATED, development-only). None
    of these measures usefulness or trust, and the reading-ease score was built for English prose, not for texts
    dense with numbers and units.
33. **Not every detector parameter is fitted, and one is fitted on more than the training weeks** (detector v1
    is frozen, I1; disclosed 2 Dec 2026 after a gap audit). (a) `t_df` and `prior_comms` in
    `results/detector_params.json` are set by hand in `shahid/detect.py` (`DEFAULTS`), not fitted or selected.
    (b) The spread multipliers are the one-sigma quantile of a normal distribution (`shahid/detect.py:246`) used
    under a Student-t likelihood. (c) `gap_acf1`, the lag-1 autocorrelation of the gap, is computed from the
    first training row onwards (`shahid/detect.py:212-220`), so it also uses the validation and test weeks of the
    fault-free data, whereas `gap_sd` uses training rows only; the protocol text "training weeks only"
    (`docs/eval_protocol.md`) therefore does not hold for this one parameter. A read-only re-fit on training rows
    only gives a slightly different value; no ledger row records it, so no number is quoted, and every number in
    this repository comes from the frozen value. None of the three is repaired: a change would be a new artefact
    with its own protocol (`models/cards/detector_v1.md`).
34. **The value-consistency rules (T43) are built and tested, but no detection or false-flag rate is
    measured.** Since SURGEDAY, V2 also checks an interval whose missing meters have no PV (they cannot export); one
    constructed day (`surge_or_bad_reading`) shows it flag a reading ten times too high, a path and not a rate. On that day the same reading also tips a one-meter communication failure under the same transformer, in the same hour, to a confident wrong outage verdict: the detector does not read the V2 flag, so a wrong value on one meter can mislead the verdict on another (the watch route still hands it to a person, and nothing is dispatched). Rule V2 assumes no unmetered generation and no storage discharging behind the transformer: the
    data-contract balance has a storage term, the context files carry no storage information, and the demo grid
    has none, so on a grid with storage V2 could flag a correct day. A rule on energy above a connection rating is
    not checkable (the context files hold no rating) and a register-going-backwards rule is not checkable (the
    readings carry interval energy only, no cumulative register); both always abstain. The V1 and V2 bounds add the
    declared one-sigma errors, not worst cases, so a correct reading (a low-load meter without PV, or a transformer
    gain error beyond one sigma) can be flagged
    (`shahid/hooks/t43_consistency.py`).
35. **No silent group is decided in the first 14 days of a feeder's history, or after the last onset of a day
    (CR-04).** The detector skips a silent group whose onset lies in the first 14 days of the supplied series
    (the history it needs for the expected energy) or too close to the end of the series to collect its evidence
    (`shahid/detect.py:164`; `history_days`, `K` and `L_max` in `results/detector_params.json`). With `K = 2` and
    `L_max = 4`, a day-long window decides no onset after 22:30 (interval index above 96 - K - L_max). The group is
    not scored, not abstained on and not routed, so SHAHID tells nobody about a silence in those windows; a person
    must cover them by other means. This holds in every replay and in the console, whose live injection refuses
    such events. See [METHOD.md](METHOD.md), section "Where the method does not decide".
36. **`detect.arrays` can silently mis-file a reading whose interval or meter id is unknown (CR-01).** It looks
    both up with `get_indexer`, which returns -1 for an unknown value, so the reading is written into the last
    row or column (`shahid/detect.py:46-51`). Simulated input always matches, so no result here is affected; a
    real head-end feed may not. Detector v1 is frozen (I1), so the guard belongs at the integration boundary:
    [INTEGRATION.md](INTEGRATION.md), section "Guard before `detect.arrays`". `python -m shahid.run` applies that
    guard before every call (`tests/test_run.py`); code that calls `detect.arrays` directly still gets no guard.
37. **The decision log's head anchor is not signed and sits next to the log (CR-05).** The log is hash-chained and
    its anchor (entry count and head hash) is a file beside it (`shahid/explain.py:451-470`). Anyone who can
    write both files can truncate the tail of the log undetected. This is enough for a replay; a deployment
    needs the anchor in a separate, access-controlled store, or signed.
38. **A mixed silence is not split between its blocks.** When a silent group spans several feeders or
    concentrators, SHAHID does not say which part lost power. A note that scored every split of the blocks with
    the frozen detector's own terms was built and tested once on the replay days (development-only, protocol
    `16_split_note.md`). It never reached a confident split, not even where its best guess was the true one, so
    by its registered rule it was dropped (finding `17_split_note.md`). The operator sees the frozen verdict,
    its route and the evidence, and decides.
39. **Wrong customer-to-transformer maps break version 1 (P17-05, P17-06; post-hoc, SIMULATED).** On development data, one
    customer missing from the map broke a safety limit in 2 of 10 random draws and missed 0.256 of the outages in the
    worst draw; with ten wrong customers every draw broke a limit. The map has to be checked before deployment. The
    robust balance (protocol 17) lowers pooled missed outages with three wrong customers from about 0.09 to 0.010 and still breaks
    a limit in 3 (missing) and 5 (foreign) of 40 draws (P17-01, P17-02).
40. **The robust balance is a study, not the product.** It changes the evidence only and passed its own rule on four grids,
    but version 1 had been run on those grids before, its protocol entered git together with its first results, and on
    semiurb4 alone its fault-free false outages are 0.0012 per meter-day, above the 0.001 limit that the pooled value
    meets (P17-01). The console and policy v1.2 run frozen version 1. It needs a confirmation on unused data.
