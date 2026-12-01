# Protocol 11 — Escalation policy v1.2: "evidence fits neither cause" guard, escalating gate, executable re-check

Revised 2026-11-25 after the orchestrator's review, before any code or run: the primary profile `v1_2`
gates small OUTAGE verdicts with an evidence-based close (section 2); the first version's behaviour is
kept as profile `v1_2_strict`, the price comparison, declared a priori; M1 and E2 labels; M6 extended.

Registered 2026-11-25 (task T01), before any code it governs (`shahid/policy.py`, `shahid/p11_policy.py`,
`configs/policy_v1_2.yaml`, `tests/test_policy.py`) and before any file in `results/p11/`. Frame:
protocol 00. Everything here is SIMULATED on SimBench grids; nothing is utility data or field validation.

**Name.** "v1.1" in the ledger is CP11's post-hoc study-code policy (rows CP11-T2b to CP11-T2f). The
policy registered here is **v1.2**: frozen detector v1, unchanged, plus a routing layer at the escalation
step (decision D4). No detector input, parameter or verdict changes; `shahid/detect.py` and
`results/detector_params.json` stay byte-identical.

**Disclosure.** Motivated by held-out urban6 episode 175 and by the shipped demo `feeder_outage` group 7;
thresholds selected on development data only; any held-out result for v1.2 is post hoc.
Seen before registration: the F30 probe (M = 4.65, sd_O = 0.131, sd_C = 1.219; `docs/process/phase0/probes/f30.py.txt`),
the evidence of episode 175 as quoted in the T01 brief, the evidence of demo group 7
(`results/demo/feeder_outage.json`), the published ledger rows (CP10 to CP12, P2D, P2C) and the
aggregate count of finding 1a (40 labelled outages called COMMS with R beyond 0). The author computed the
analytic bound of section 3.1 (no data) and the guard coordinate u/sd_O of the three motivating cases
(F30 probe −38.2, episode 175 −11.8, group 7 −20.6). No v1.2 outcome on any family has been computed.

## 1. Question
Does a routing layer on top of the frozen v1 verdicts (a) send every F30-type case (R on the far side of
the outage mean from M) to a person, (b) never close a real outage automatically, (c) execute the R3
re-check that the escalation table promises, and (d) what operator load does it cost, against the
Phase 1 promise of at most 1.93 human items per transformer-day? Negative results are reported as measured.

## 2. Policy v1.2 (applied in this order to each v1 verdict record; first match wins)
Notation: t0 = onset interval, tau = decision interval (t0 + K + L), n = meters in the silent group;
R, M, sd_O, sd_C = v1 evidence at the decided lead, **unrounded**. s = +1 if M ≥ 0 else −1; u = s·R
(the residual on the axis that runs from the outage mean 0 towards the comms mean |M|).

| Step | Condition | Route | Urgency |
|---|---|---|---|
| A1 integrity | record flagged H5 (integrity violation) | HUMAN, investigation only | immediate |
| A2 unknown | cause not in {OUTAGE, COMMS_FAILURE, UNCERTAIN}, or a required field missing | HUMAN (table default) | immediate |
| W-outage gate | n < 3 and cause OUTAGE (profile `v1_2`; not in `v1_2_strict`) | WATCH 4 intervals (1 h) from tau, evidence-based close | - |
| A3 outage | cause OUTAGE, not gated | v1 table unchanged (R1 or R2), HUMAN | immediate |
| W gate | n < 3 and cause in {COMMS_FAILURE, UNCERTAIN} | WATCH 4 intervals (1 h) from tau | - |
| G1 guard | u < −k·sd_O or u > \|M\| + k·sd_C, and the v1 route would be AUTOMATED | HUMAN, reason "evidence fits neither cause" | immediate |
| V1 | otherwise | v1 table (`shahid.explain.escalate`), unchanged | as v1 rule |

- If G1's condition holds but the v1 route is already HUMAN (R1, R2, R4, R5), the route stays the v1 rule
  and the record carries `fits_neither: true` (the explanation adds one template sentence). The guard only
  ever moves an item towards a person; it never moves an item between human queues.
- **WATCH outcome** (study gate of protocol 01, escalating variant): at tau + 4 the case closes
  automatically only if more than half of its meters have delivered their onset-interval reading and the
  content rule E2 has not fired; otherwise it goes to a person (`W-escalated`, deferred review).
- **W-outage outcome** (primary profile `v1_2`): at tau + 4 the OUTAGE case closes automatically only if
  **every** silent meter has delivered its onset-interval reading with |energy| > 0.005 kWh (positive
  evidence of power; a reading at or near zero never counts) and E2 has not fired for any of them;
  otherwise it goes to a person at once as a possible outage (`W-outage-escalated`, immediate). E2 firing
  during the watch escalates at once. Rationale, fixed a priori and not chosen from results: the gate's
  alarm-precision benefit (false outage verdicts 14.959 to 0.4986 per transformer-year on rural2, P2C-04)
  needs small OUTAGE verdicts gated, and closing on positive evidence of power is not an automated outage
  action. Price: a real small outage reaches a person up to 1 h later than under `v1_2_strict` (OUTAGE
  never gated, the first registered version); both are reported side by side (M6).
- **R3 re-check** (executable form of `configs/escalation.yaml` R3): an R3 case is AUTOMATED and
  provisional. E1: at t0 + 32 intervals (counted from the onset), if half or fewer of the silent meters
  have delivered their onset-interval reading, the case goes to a person as a possible outage; it closes as
  soon as more than half have delivered. E2: as soon as one silent meter's delivered backlog shows no
  power, the case goes to a person at once.
- **Per-meter definitions.** A meter has delivered its backlog by time t when its reading for the onset
  interval t0 has arrived by t (the CP11 `t_fill` reading, per meter; only data that arrived by t are
  used). E2 "shows no power": a power-fail status, if the data carry one (the simulator emits none), or at
  least 2 delivered readings for intervals in [t0, t) of which at least 80% have |energy| ≤ 0.005 kWh.
- **Authority (I5).** No route ever dispatches a crew or contacts a customer. No OUTAGE verdict is ever
  closed without a person unless every silent meter delivered positive evidence of power (W-outage);
  otherwise it goes to a person (at once if not gated; at the end of the watch, or earlier on E2, if
  gated). H5, an unknown cause or a malformed record always goes to a person. AUTOMATED is allowed only
  for R3 (provisional), a WATCH close and an R3 close after the re-check.
- **Equality.** On a well-formed record where none of A1, W and G1 fires, the initial route (rule,
  action, handled_by) equals v1's `escalate(rec, table)`. The re-check is the executed form of R3's own text, not a new rule.

**Differences from CP11 v1.1 (`shahid/cp11.py policy(g, "n", 3, 1)`, `shahid/cp12.py policy(g, True, 1)`),
each a named switch in `configs/policy_v1_2.yaml`:** (1) the gate escalates instead of closing groups that
resume without the onset reading (protocol 01; gate-close lost 16 of 350 development outages, P2D-02);
(2) a gated OUTAGE verdict closes only on positive evidence of power from every meter (CP11 closes it
like any gated group; `v1_2_strict` does not gate it); (3) the comms re-check is R3's 32 intervals from the onset, not
4 intervals after the decision, and applies to R3 cases only (R4 stays HUMAN as in v1); (4) the guard.
The profile `cp11_v1_1` (all four switched to CP11's values) must reproduce CP11's decisions; the
profile `v1` (gate and guard off, no re-check) must reproduce `escalate`. With the study's median `t_fill`
the profile `cp11_v1_1` is the study rule; v1.2 uses per-meter counts (strict majority), which is causal
(the study median of an even-sized group can depend on readings that arrive after the watch ends).

**Differences from the T01 brief, registered here:** the guard is written in the u coordinate, so for
M < 0 the outage-side tail uses sd_O beyond 0 and the comms-side tail uses sd_C beyond M (the brief's
min/max form puts sd_O on the low side and sd_C on the high side whatever the sign of M, which misses
group 7, a net-export case); E2 uses |energy| so that net export is not read as "no power"; a tie
(exactly half delivered) goes to a person (the yaml text closes it), so that a labelled outage matched
under addendum D can never be closed by E1 or W (an outage meter cannot deliver its onset reading in this
simulator, so a group with a delivering majority has Jaccard below 0.5 with any outage it overlaps).
Because of that last point (and because W-outage needs every meter to deliver), "real outages closed
automatically = 0" holds by construction for matched episodes in the default simulator; outputs label it
"holds by construction in this simulator". It tests the implementation, not field safety. The
informative safety numbers are the outage meters inside automatically closed groups and the
never-detected outages, reported next to it (M1).
**E2 is not exercised by the evaluation data:** the simulator emits no power-fail status and
`outage_backfill` is off in every stored and planned family, so outage meters deliver nothing. E2 is
covered by unit tests and by a backfill-on slice only; docs and results say so.

## 3. Thresholds (fixed here; none is chosen on rural2, semiurb4, urban6, rural3 or any variant)
| Parameter | Value | Source |
|---|---|---|
| gate size, watch | n < 3, 4 intervals from tau | protocol 01 / CP12 addendum C, not re-chosen |
| re-check | 32 intervals from onset, strict majority | `configs/escalation.yaml` R3 text (tie to a person) |
| E2 | at least 2 readings, share 0.8, \|e\| ≤ 0.005 kWh | brief design constant (CP12 addendum D near-zero level), not tuned |
| guard k | rule S1 below, grid {3, 4, 5, 6} | fault-free development data |

### 3.1 Safety bound (analytic, no data)
With nu = 4, prior 0.5 and band 0.03, the largest v1 posterior P(comms) at the guard boundary u = −k·sd_O,
over every M ≥ 0 and every sd_C ≥ sd_O, is 0.784, 0.889, 0.942 and 0.968 for k = 3, 4, 5, 6; it reaches
0.97 at k = 6.12. Between the boundary and u = 0 the log-LR has a single interior minimum, so its maximum
is at an end point. Hence for every k in the grid no confident COMMS verdict (P ≥ 0.97) can remain
unguarded with u < 0, whatever the row. `tests/test_policy.py` re-derives the bound numerically and checks
it on every stored evidence row (M10).

### 3.2 Rule S1 for k
Data: `ff_semiurb5` (seed 1), validation week (week mod 4 = 2), every detected silent group with its v1
evidence at the decided lead (regenerated, stage B; no labels are read: all groups of a fault-free run are
communication-side silences). Firing rate f(k) = share of those groups meeting the G1 condition (both
tails, before the AUTOMATED restriction). k = the smallest grid value with f(k) ≤ 0.01; if none,
k = 6. Output `results/p11/guard_select.json`; the value is written into `configs/policy_v1_2.yaml` and
committed before any evaluation output. DESIGN CHOICE: the guard is a goodness-of-fit check whose size
on genuine fault-free silences is at most 1 in 100. If stage B is not run, k = 4 is used and labelled
"default, not selected".

## 4. Data roles
| Role | Families | Label in outputs |
|---|---|---|
| selection | `ff_semiurb5` validation week | development, selection data |
| development, stored records | `cp5`, `cp7_dev_semiurb5`, `feeder_semiurb5`, `loss10_semiurb5`, `cp6_nominal`, `cp6_tmeter_gain_0.02`, `cp6_unmetered_profile_10.0kw`, `cp6_hn_simultaneous_outage_comms` | development-only |
| held-out urban6, stored | `cp7_heldout_urban6`, `feeder_urban6`, `loss10_urban6` | held-out, post hoc |
| rural3 (examined in CP11), stored | `rural3_eps` | post hoc |
| regenerated tables (stage B) | dev: `ff_semiurb5`, `feeder_semiurb5`, `cp5`; spent: `conf_rural2_ff` (seeds 821, 822), `conf_rural2_feeder` (811, 812), same for semiurb4; extended: `ff_urban6`, `feeder_urban6`, `cp6_unmetered_profile_10.0kw` | development-only (spent grids: rural2, semiurb4 since P2C-01) |
| partly new | `1-LV-urban6--1-sw`, `1-LV-rural2--1-sw`: events seeds 911-913, fault-free 914-915, feeder events 916-917; nuisance fit on each grid's own fault-free seed 1, training weeks | partly new: scenario-1 variant of an examined grid, not an untouched grid |

Labels (truth, matched episode, cause cells) are read only on the evaluation side, after routing, in
`shahid/p11_policy.py`; `shahid/policy.py` never reads labels or results (`tests/test_no_leak.py`).
Seeds 911-917 are new (protocol 00 list; 901-902 and 951 are taken).

## 5. Stages
- **A, stored records (no simulation).** Labelled episodes (`results/records/<f>__episodes.parquet`,
  method bayes) joined on (seed, onset) with group timing (`<f>__cp11.parquet`: group size, median
  `t_fill`, `t_resume`). Exact for odd n; for even n the median closes at least as often as the strict
  majority, so stage A closure counts are upper bounds and human counts lower bounds (reported as such).
  Load metrics need unlabelled groups, which are not stored (`*__groups.parquet` and `results/p2/cache/`
  are untracked and absent): stage A reports them as null.
- **B, regenerated per-group tables.** `python -m shahid.p11_policy build <family>` re-simulates with the
  original seeds and configs, runs frozen v1 unchanged, and stores per group the v1 decision, per-meter
  onset arrival times and E2 fire time (`results/p11/groups__<family>.parquet`, stamped in
  `results/p11/groups_manifest.json`). Cross-check, required before use: on matched episodes the stored v1
  verdicts are reproduced exactly; on rural2 FFX the study rows reproduce P2C-04 (v1 9.7992,
  gate-escalate 4.1516). A mismatch stops stage B and is reported.
- **C, variants.** `python -m shahid.p11_policy variants` builds the partly new families, then evaluates.
- `python -m shahid.p11_policy` (light, deterministic) reads stored records and whatever stage B/C tables
  exist and writes `results/p11/policy_eval.json`.

## 6. Metrics (per family; profiles v1, CP11 v1.1, v1.2 and v1.2-strict side by side; SIMULATED)
- **M1** `real_outages_closed_automatically` (label: holds by construction in this simulator): labelled
  OUTAGE episodes whose matched group (addendum D) gets no human item; next to it `outage_meters_in_auto_closed_groups` (onset outage cells inside closed
  groups, any truth) and `never_detected_outages`.
- **M2** `human_items_per_transformer_day`: groups that reach a person at any time / transformer-days,
  all weeks; the promise metric exactly as P2C-04 and P2D-02 count it (fault-free year, 1% loss; rural2
  and semiurb4 on seeds 821 and 822). Split: `immediate_alarms_per_day` (R1, R2, G1, E1, E2, W-outage-escalated, A1, A2) and
  `deferred_reviews_per_day` (R4, R5, W-escalated). Exact Poisson 95% intervals.
- **M3** `false_outage_rate` (policy): labelled COMMS episodes raised as an immediate alarm / labelled
  COMMS episodes. **M4** `missed_outage_rate` (policy): labelled OUTAGE episodes that never reach a person
  (closed or never detected) / labelled OUTAGE episodes. Wilson 95% intervals. The detector-level v1 rates
  (`docs/eval_protocol.md`) are reported beside them and are unchanged by construction.
- **M5** misrouted outages (v1 verdict COMMS): count; time from onset to the first human item under v1.2
  (median, max, hours); share reached within 1 h.
- **M6** 1-2-meter labelled outages: share that reach a person within 1 h of onset, and time from onset
  to the first human item (median, max, hours), under `v1_2` and `v1_2_strict` side by side (the watch
  delays them by up to 1 h: that is the price of the primary profile).
- **M7** price of the guard: labelled COMMS episodes that v1 closed automatically and v1.2 sends to a
  person through G1; same for E1/E2; G1 firings per transformer-day on fault-free tables.
- **M8** share of labelled COMMS episodes routed to a person (the stress-cell price, unmetered 10 kW).
- **M9** decisions where neither W nor G1 fires and the v1.2 route differs from v1: must be 0.
- **M10** stored evidence rows (all families, bayes) with a confident COMMS posterior and u < 0 that G1
  does not flag: must be 0.

## 7. Pre-declared readings
- **H11a (safety):** M1 = 0 on every family under `v1_2` and `v1_2_strict`. Broken = harmful, reported.
- **H11b (F30):** M10 = 0, and the F30 probe, episode 175 and group 7 go to a person.
- **H11c (promise, development-only):** M2 under v1.2 on rural2 seeds 821-822 against 1.93: "met" or
  "not met", as measured. Never re-tuned on any evaluation family to reach it.
- **H11d (equivalence):** profile `v1` equals `escalate` on every stored record; profile `cp11_v1_1`
  equals `cp12.policy(g, True, 1)` outcome and human time on every matched stored episode; M9 = 0.
- The price (M7, M8, the loss of v1's automatic closures) is reported whatever it is.

## 8. Compute ESTIMATE (datum protocol 00: `cp5_compare` 945 s fresh, `cp7_heldout` 1 121 s)
- Stage A: under 5 min, no simulation; run by the worker.
- Stages B and C are scheduled by the orchestrator, alone on the machine, with SHAHID_WORKERS = 4.
- Stage B core (worlds semiurb5, rural2, semiurb4; seven families): about 1.5 h. Extended (urban6 world,
  unmetered 10 kW world; three families): about 1 h, cut first.
- Stage C (two new worlds, two refits, three families each): about 1.5 h.
- `--plan` lists the jobs without simulating; the builder's core is unit-tested on synthetic arrays. A
  21-day slice is run only inside a scheduled slot. Total about 4 h, under the 10 h threshold of
  protocol 00. The world cache is this worktree's own `cache/`; nothing is copied from another checkout.

## 9. Out of scope
The clamp R' = clip(R, min(0, M), max(0, M)) is a detector-input change (v1.2 of the detector, not of the
policy) and stays future work under D4. A last-gasp route is not part of this protocol; measuring one
needs an addendum before its run. Deviations follow protocol 00 section 5.

## Addendum A, 2026-11-25: E2 counts backlog readings only (before any run)
Found while writing the backfill-on slice test, before any stage A, B or C run and before any v1.2
outcome was computed (no development or evaluation outcome seen). As written in section 2, E2 counted
every delivered reading for intervals in [t0, t). After a restoration the meter's on-time readings
(consumption again) dilute the share of zero readings below 80%, so E2 would never fire on a backfilled
outage. Clarified definition: E2 uses the meter's **backlog**, the readings for intervals in [t0, t) that
arrived after the end of their own interval; at least 2 of them, at least 80% with |energy| ≤ 0.005 kWh.
Thresholds unchanged. E2 is still not exercised by the evaluation data (section 2).

## Addendum B, 2026-11-25: re-check horizon curve and small-outage timing (before stage B or C)
Registered after stage A (results/p11/policy_eval.json at b9df909) and before any stage B or C run;
the orchestrator asked for both items on reading stage A. No threshold is chosen from them.
1. **Re-check horizon, reported as a curve, not selected.** Sensitivity profiles `v1_2_recheck_1h`,
   `v1_2_recheck_2h` and `v1_2_recheck_4h` equal `v1_2` except that the R3 re-check is due 4, 8 or 16
   intervals after the onset instead of 32. The hour values reuse CP12's `TIMEOUTS` grid (1, 2, 4, 8 h);
   CP12 counted from the decision, these count from the onset as R3 does, and a re-check is never due
   before the decision (due = max(horizon, decision time)). For each horizon the outputs report the
   time from onset to a person for misrouted outages (M5) and, on stage B tables, human items per
   transformer-day (M2). None of them is selected: `v1_2` keeps the registered 8 h of
   `configs/escalation.yaml` R3 (Phase 1). The horizon is a utility policy choice; the report shows it as
   a curve.
2. **Small outages (M6).** "Reached within 1 h" is degenerate when the watch itself lasts 1 h; it is kept,
   and the outputs add the time from onset to a person (p50 and p90, hours, over the outages that reach a
   person, with the count that never does) and the share reached within 2 h, for 1-2-meter outages under
   `v1_2` and `v1_2_strict`.

## Addendum C, 2026-11-25: correction on E2, reported the same day (after stage B, no rule change)
Section 2 and addendum A said "E2 is not exercised by the evaluation data". That holds for outages only:
no labelled outage triggers E2 except one in the unmetered 10 kW cell (outage meters deliver nothing).
The stage B tables (18190e7) show that E2 does fire on **genuine communication failures**. Its
any-meter rule escalates a whole silent feeder when one low-consumption customer's backlog is near zero,
mostly at night: 80 of 350 labelled comms failures on rural2 feeder events, 36 of 350 on semiurb5 feeder
events, 30 of 613 in cp5, 11 of 365 in the unmetered 10 kW cell, 4 on each urban6 family, 0 on semiurb4.
These items go to a person (safe direction) and count in the operator load. The rule is not changed or
tuned after seeing this: any change (for example a majority of meters) would be a new, development-only
variant under its own addendum, registered before its run. Outputs carry the corrected note and a
per-outcome breakdown of human items.

## Addendum D, 2026-11-25: profile v1_2m (majority E2) and the small-group watch curve (before any further run)
Registered after stage B (tables 18190e7, results c1d5f2e) and before stage C or any other run.
**Disclosure:** v1_2m was defined after stage B showed E2 escalating genuine comms failures on feeder
events; it is development-only on the stage B tables; the stage C scenario-1 variants are its first
check (partly new).
1. `v1_2` stays exactly as registered and is reported as measured, E2's feeder escalations included; it
   remains the primary profile of the DoD keys. **`v1_2m`** equals `v1_2` except E2: the case escalates only
   when at least half of the silent meters whose backlog can be tested (at least 2 backlog readings
   delivered) show no power by the same per-meter test (at least 80% of those readings with |e| ≤
   0.005 kWh, or a power-fail status), evaluated at every arrival time; a tie goes to a person. For groups
   of 1 or 2 meters this is the any-meter rule. `v1_2m` is the profile the console runs, labelled as
   defined after stage B.
2. **Watch curve, reported, not selected:** `v1_2m_watch_2h` and `v1_2m_watch_4h` equal `v1_2m` with the
   1-2-meter watch at 8 and 16 intervals after the decision (`v1_2m` itself is 1 h). Outputs report human
   items per transformer-day and the time from onset to a person for 1-2-meter outages along the curve.
   The watch length, like the re-check horizon, is a utility choice shown as a trade-off. The report says
   whether any point reaches 1.93 on rural2 and at what delay; the text states that no safe configuration
   measured before this addendum reaches 1.93 on rural2.
3. **Measurement on the stage B tables.** The tables hold the any-meter E2 time only. The majority time
   equals it for groups of 1-2 meters and for groups where no meter fires; for groups of 3 or more meters
   with an any-meter firing (386 groups over the 11 tables) it needs the per-meter backlog. Until
   `python -m shahid.p11_policy refill` (re-simulation with the same seeds and configs on the cached
   worlds, frozen v1 unchanged; it first checks that the recomputed any-meter time equals the stored one)
   adds it, `v1_2m` is reported with exact bounds: E2 as in `v1_2` for those groups (upper bound on human
   items and false outage alarms) and no E2 for them (lower bound). Stage A holds no energies, so there
   `v1_2m` equals `v1_2`.
4. **Stage C** evaluates v1, cp11_v1_1, v1_2, v1_2_strict and v1_2m with both curves (re-check horizon on
   `v1_2`, watch length on `v1_2m`); its builder stores the majority time directly.
Erratum to addendum D item 3 (same day, before any run): the groups of 3 or more meters with an
any-meter E2 time number 306, not 386 (2-meter groups had been counted); the fault-free tables have none,
so v1_2m's operator load there is exact.

## Addendum E, 2026-11-29: a zero or trickled backlog never confirms a communication failure (before any code or result change)
Registered before any change to `shahid/policy.py` and before any rerun. Detector v1 (`shahid/detect.py`,
`results/detector_params.json`) does not change. Everything is SIMULATED.
1. **Motivation.** The property tests of T16 (`tests/test_policy_props.py`, synthetic records, two strict
   xfails) found two ways a case closes as `E-closed` (a communication failure confirmed) when the only
   evidence is "no power". (a) One late zero reading per meter: a meter with fewer than `content.min_readings`
   (2) late readings is skipped, so E2 cannot fire and the case closes at `t_major`. (b) A backlog delivered
   one reading at a time: `t_major` comes from the onset reading alone and the case closes before the second
   late reading, which would let E2 fire, has arrived. Both were found on synthetic records, not on a table.
2. **Rule.** A COMMS case (R3 re-check, or a watched 1-2-meter silence under a profile with the content rule)
   may not close while any meter whose delivered late readings so far are all near zero (|energy| <=
   `content.max_abs_kwh`) has at least one but fewer than `content.min_readings` of them. Such a meter is
   "pending" from the arrival of its first late reading until its `min_readings`-th late reading arrives (E2
   can then judge it) or a late reading with power arrives. The case closes at `max(t_major, t_clear)`, where
   `t_clear` is the first time at or after `t_major` at which no meter is pending (infinite if never); E2 and
   the tie rule are unchanged, and the same close time serves the majority rule of v1_2m. If `t_clear` is after
   the re-check horizon the case escalates to a person. A reading with unknown energy (NaN, the console's
   arrival-only replay) is not near zero, so the console behaves as before. Profiles without the content rule
   (cp11_v1_1) and the outage watch are unchanged.
   *Dated note, 2026-12-01 (orchestrator; the text above stays as registered):* since task T26 (merged
   `54698d4`) the console's replays store the energy of every delivered reading, so the NaN case named above
   no longer arises in the console; the rule itself is unchanged.
3. **Data roles.** Every stored table was already used: development tables, the spent rural2 and semiurb4
   grids, held-out urban6, and the stage C scenario-1 variants. Every rerun number is therefore
   **development-only**; nothing is confirmatory and no threshold is selected from it.
4. **Reported.** Per family and profile, the value before and after of every P11 ledger quantity the change
   moves, unchanged ones included. The stored tables lack the new per-group time `t_clear`; it is added from the
   same seeds and configs (as `refill` did for `t_e2m`), checking that the stored times are reproduced.
5. **Decision rule.** The fix is adopted whatever the numbers, because it only sends more cases to a person
   (I5, safe direction). The price is reported as the change in human items per transformer-day.

## Addendum E results, 2026-11-29 (development-only; results, not method)
Run after the commit of addendum E and of the code (`python -m shahid.p11_policy refill`, then `python -m
shahid.p11_policy`; tables regenerated from the same seeds with the new per-group time `t_clear`; the stored v1
verdicts and any-meter E2 times were reproduced, the refill stops otherwise). Every number is development-only
(all tables were already used). SIMULATED. Items per transformer-day, before then after; "-" means the family has
no labels. No real outage is closed automatically under any v1_2 profile, before or after. Version 1, CP11 v1.1,
the cross-check, the F30 rows, the 1-2-meter outage timing and the misrouted-outage timing are unchanged.
Reading: the fix sends more cases to a person (more E2 escalations and more watch escalations, a few more
immediate alarms); the price is the increase in the load columns, largest on the rural2 families
(conf_rural2_ff 4.3033 to 4.5505; the variant rural2 fault-free year 4.6831 to 5.0806). The promise of 1.93 is
still not met on rural2 and still is not reached by any curve point; semiurb4 stays below it (1.8005, upper
95% bound 1.9004).

| family | v1_2 items/day before | after | v1_2m before | after | v1_2 false outage rate before | after | real outages closed (all v1_2 profiles) |
|---|---|---|---|---|---|---|---|
| ff_semiurb5 | 4.5574 | 4.6093 | 4.5574 | 4.6093 | - | - | 0 |
| ff_urban6 | 4.9454 | 4.9617 | 4.9454 | 4.9617 | - | - | 0 |
| conf_rural2_ff | 4.3033 | 4.5505 | 4.3033 | 4.5505 | - | - | 0 |
| conf_semiurb4_ff | 1.7951 | 1.8005 | 1.7951 | 1.8005 | - | - | 0 |
| feeder_semiurb5 | 5.2937 | 5.3320 | 5.2445 | 5.2828 | 0.1143 | 0.1143 | 0 |
| cp5 | 5.3042 | 5.3525 | 5.2778 | 5.3251 | 0.0571 | 0.0587 | 0 |
| feeder_urban6 | 5.6066 | 5.6216 | 5.6011 | 5.6161 | 0.0286 | 0.0286 | 0 |
| cp7_heldout_urban6 | 5.3934 | 5.4162 | 5.3898 | 5.4117 | 0.0152 | 0.0169 | 0 |
| cp6_unmetered_profile_10.0kw | 5.2582 | 5.3019 | 5.2432 | 5.2869 | 0.2000 | 0.2000 | 0 |
| conf_rural2_feeder | 5.2022 | 5.4385 | 5.0956 | 5.3320 | 0.2343 | 0.2343 | 0 |
| conf_semiurb4_feeder | 2.4290 | 2.4331 | 2.4290 | 2.4331 | 0.0057 | 0.0057 | 0 |
| var_urban6s1_events | 5.4973 | 5.5583 | 5.4672 | 5.5273 | 0.0721 | 0.0738 | 0 |
| var_urban6s1_ff | 4.8893 | 4.9413 | 4.8893 | 4.9413 | - | - | 0 |
| var_urban6s1_feeder | 5.5997 | 5.6503 | 5.5615 | 5.6107 | 0.0857 | 0.0886 | 0 |
| var_rural2s1_events | 5.5200 | 5.8980 | 5.3115 | 5.6867 | 0.3900 | 0.3964 | 0 |
| var_rural2s1_ff | 4.6831 | 5.0806 | 4.6831 | 5.0806 | - | - | 0 |
| var_rural2s1_feeder | 5.6749 | 6.0724 | 5.4699 | 5.8689 | 0.4371 | 0.4400 | 0 |

## Addendum F, 2026-11-30: witness check (design addendum, no run)
Registered (task T27) before any code it governs (`shahid/witness.py`, the two routes in `shahid/policy.py` and
`shahid/explain.py`, the `witness:` block of `configs/policy_v1_2.yaml`, `tests/test_witness.py`). Detector v1
(`shahid/detect.py`, `results/detector_params.json`) does not change; no simulation is run and no `results/`
file changes. Everything is SIMULATED.
1. **Motivation.** Nothing checks the transformer series before the detector uses it as the witness:
   `detect.score` tests only the expected energy, and a NaN transformer reading gives a NaN residual that the
   posterior turns into UNCERTAIN "inside abstention band" (read from the code, untested): a silent failure
   presented as an abstention. A gain error is studied only in stress cells (C6-04, CP10-T0/T8), and G1 catches
   some of those after scoring, on automated routes only. Goal items A1.5 (a faulty or missing witness gives
   "unsupported", never a verdict) and A1.7, merge part (a witness silent together with its meters is one
   upstream item). Under D4 the check sits in the policy layer, like G1.
2. **Disclosure (seen before registration).** To design the check the author read, on the committed replays
   `results/demo/*.json` (semiurb5 development data; not spent, not held-out; no label was read), the
   per-interval gap `transformer_kwh - reporting_meters_kwh`, its median over the pre-onset hour of each group in
   `gap_sd` units, and the longest run of equal transformer values. Finding: **the brief's test "in the pre-onset
   intervals the transformer sees less than its reporting meters, beyond the baseline gap by k gap_sd" fires on
   healthy witnesses.** Silent or late meters that are net exporters (solar) drop out of the on-time sum, so a
   healthy transformer reads below its reporting meters: the lowest per-interval gap is -4.43 kWh or less on every
   replay (-9.74 on midday_pv), and the pre-onset-hour median reaches -120 `gap_sd` (showcase, onset row 1394;
   a 20-meter group had gone silent 11 intervals earlier, around midday: read as exporters, not checked further). That
   statistic is therefore not used. Because the replays shaped the rule, `test_witness_check_never_fires_on_
   committed_replays` is a regression test of the implementation, not independent evidence of a low false rate.
3. **The check** (`shahid/witness.py`, pure, numpy only). Inputs, all from the series a replay already holds:
   transformer energy per interval T, on-time energy of the reporting meters S, the gap baseline gap0 (the
   detector's median of T minus all meters over the previous day's fully reported intervals), the frozen
   `gap_sd`, the onset row t0 and the decision latency (K + L intervals, the record's `latency_intervals`).
   Window: rows [t0 - `pre_intervals`, t0 + latency), clipped at the first row the series holds. First match:
   - `silent_with_meters`: T finite at t0 - 1 and missing (NaN or beyond the series) on every row of
     [t0, t0 + latency): the witness stopped at the group's own onset. Checked before `missing`, or it could
     never fire; a partial stop is `missing`.
   - `missing`: any T row of the window is NaN or absent, or gap0 is not finite (the detector's residual would
     be NaN).
   - `frozen`: N = `frozen_intervals` consecutive equal T values inside the window while the reporting meters
     move: max(S) - min(S) over the same rows exceeds k `gap_sd` (a change a healthy witness must show).
   - `implausible`: gap0 < -k `gap_sd`. In a fully reported interval every customer, importing or exporting,
     is inside the sum, and line losses are never negative, so a healthy witness has gap0 >= 0 up to noise;
     below -k `gap_sd` it reads less than all of its customers together, which is physically impossible.
   - `ok` otherwise. A NaN in S is ignored (S is a sum of what arrived).
   Output `{"status", "reason"}`, with the numbers the reason quotes stored next to it (I6).
4. **Thresholds** (fixed here, none chosen on labels or on any grid's outcomes; `configs/policy_v1_2.yaml`):
   | key | value | source |
   |---|---|---|
   | `frozen_intervals` N | 8 | protocol 12's registered R2 frozen-register rule (`configs/p12_monitor.yaml` r2 `min_run`), not re-chosen; the transformer register (0.01 kWh) is coarser than a customer's, so a run shorter than R2's is not used |
   | `k` | 3 | the multiplier of G1 (`guard.k`), not re-chosen; applied to the frozen `gap_sd` of `results/detector_params.json` |
   | `pre_intervals` | 8 | = N, so a frozen run that started before the onset fits in the window |
5. **New routes** (applied right after A1 integrity, before every other step; first match wins):
   | rule | condition | handled_by | urgency | queue |
   |---|---|---|---|---|
   | `U-witness-unsupported` | `rec["witness"]["status"]` is any value other than `ok` and `silent_with_meters` | HUMAN | immediate | uncertain |
   | `U-upstream` | `rec["witness"]["status"] == "silent_with_meters"` | HUMAN | immediate | outage |
   Both carry the reason and `verdict_withheld: true`: the frozen verdict stays in the record (audit) and the
   operator's text gives no cause, no confidence and no balance figures. An unknown status counts as not `ok`
   (safe direction). A record **without** a `witness` key routes exactly as before; `verdict_withheld` is added
   to U routes only, so every other route dict is unchanged.
6. **Limits** (also as `shortcut:` comments in the code). A gain error above 1 cannot be seen from the
   transformer side: it looks like losses or unmetered load, and passes. A gain error below 1 passes when net
   export dominates the baseline intervals. The baseline test has no recency: gap0 is a median over the previous
   day, so a witness that fails a few hours before the onset is caught only once it dominates that median. When
   no interval of the day is fully reported the detector falls back to `gap_const` and the test cannot fire. A
   freeze that starts later than N intervals before the decision is not caught. The check is not wired into the
   console replay (`shahid/demo_day.py`) here; T29 wires it.
7. **Data roles and numbers.** No stored evaluation record carries a witness status, so every P11 number and
   ledger row stands unchanged. The check is **development-only, with no measured detection rate**: no fault
   is injected into a witness and nothing is run. Tests (`tests/test_witness.py`) use synthetic series and the
   committed replays only.
