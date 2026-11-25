# Protocol 12 — Meter health: drift, biased and falsified readings, and a weekly per-meter monitor

Registered 2026-11-25 (task T06, feature F-04), before any code it governs (`shahid/inject.py`,
`shahid/p12_meter_health.py`, any hook in `shahid/observe.py` or `shahid/scenario.py`,
`configs/p12_*.yaml`, `tests/test_inject.py`, `tests/test_p12.py`) and before any file in
`results/p12/`. Frame: protocol 00 (with its 25 Nov addendum). Adapted from "Draft protocol 12" of
`docs/phase2/10_PROTOCOL_DRAFTS.md` (written 17 Nov 2026 during the Phase 2 audit); the changes are listed in section 12. Everything here is
SIMULATED on SimBench grids; nothing is utility data, STEG practice or field validation.

**Seen before registration (disclosure).** Ledger rows C8-01, P2D-08 (protocol 06, development) and
P2C-06 (protocol 06, confirmatory on rural2), and the per-setting development table of
`results/p3/p3_dev.json` (semiurb5, seed 951). They show that the 7-day D2 statistic is near chance for
gain errors of 0.9 and 1.1. That is why a cumulative rule (M2, section 3) is added for drift. The
compute slices of section 10 printed timings only: no statistic value and no outcome was seen. No
detector, monitor or injector has run on `1-LV-urban6--1-sw`.

## 1. Question
With the four classes the brief names present in the simulator (synthetic faults, sensor drift,
biased readings, falsified readings), what does a weekly per-meter monitor detect, how soon, and at
what false-alarm rate, on the development grid and on one "partly new" scenario-1 variant?

## 2. Injection classes (observation layer only)
The truth (power flow, true meter energy, true transformer energy), the transformer reading, the
voltage channel and delivery (loss, delay, comms failures) are unchanged. Only the energy value a
meter reports changes. ASSUMPTION (as protocol 06): a fault or a tamper hits the energy register,
not the voltage channel.

- **Where.** x(t) is the meter's reported reading after its own gain, noise and 0.001 kWh
  quantisation (`observe.meter_readings`). The injector replaces x by y(t) for t ≥ t0 and re-quantises
  y to 0.001 kWh. Delivery then acts on y. A reading that is never delivered stays missing.
- **One meter per episode.** Onset t0 is 00:00 of day d0. The readings are net energy (PV behind the
  meter, A-PV), so a gain also scales export.
- **Labels** go to a separate table, `labels/meter_faults.parquet`, with columns meter, class,
  setting, onset and end. The existing `labels/episodes` and `labels/cells` are unchanged. The
  injector writes the labels. Only the evaluation side reads them.

| Class (brief term) | Rule for t ≥ t0 | Settings (DESIGN CHOICE, fixed here) | Horizon | Label |
|---|---|---|---|---|
| Drift (sensor drift) | y = (1 + r·(t − t0)/672)·x, linear per interval | r ∈ {−2, −1, −0.5, +0.5, +1, +2}% per week | 8 weeks | METER_DRIFT |
| Offset bias (biased readings) | y = x + b, persistent | b ∈ {−0.05, −0.02, +0.02, +0.05} kWh per interval | 8 weeks | METER_BIAS |
| Gain bias (biased readings) | y = g·x, persistent | g ∈ {0.8, 0.9, 1.1, 1.2} | 8 weeks | METER_BIAS |
| Under-reporting (falsified) | y = (1 − f)·x, persistent | f ∈ {0.3, 0.5} | 8 weeks | FALSIFIED_SCALE |
| Replay (falsified) | y(t) = x(t0 − 96 + ((t − t0) mod 96)): one recorded day is played in a loop | the day before onset, looped | 7 days | FALSIFIED_REPLAY |
| Frozen (falsified) | y(t) = x(t0 − 1): the last reading before onset, constant | last reading before onset | 7 days | FALSIFIED_FROZEN |

That is 18 settings and 150 episodes per setting per grid. Protocol 06's gain and bias set is kept as
the biased-readings class, now persistent instead of 7 days long. Gains 0.5 and 0.7 appear only as
under-reporting (f = 0.5 and 0.3). In the data, a gain below 1 and an under-reporting tamper look the
same. The label records what was injected, not what the monitor can tell apart (section 7).

## 3. Monitor under test (weekly, offline, never touches `shahid/detect.py`)
Week w covers days 7w to 7w + 6 (week 0 starts 2016-01-01). Monitoring starts at week 2, so that 14
days of history exist. The job runs after each week ends. It reads delivered readings, delayed ones
included, and the transformer readings. For D2, missing readings are imputed with the same-slot median
of the previous 14 days (`cp8_single_meter.impute`), applied after injection. R1 and R2 use raw
readings, and a missing reading breaks a run.

- **M1, weekly D2.** This is protocol 06's D2, unchanged. For each 7-day window, ridge regression
  (penalty 1.0, standardised regressors) of the gap T − ΣX on every meter's reported energy; the
  statistic β_i,w is the coefficient on the raw scale (`p3_single_meter.d2_stat`). Per meter,
  z_i,w = (β_i,w − c_i)/s_i, where c_i is the median and s_i is 1.4826 × the MAD of β_i over that grid's
  fault-free **training weeks**. Alarm when |z_i,w| > θ1. The sign of z gives the direction: z > 0
  means the meter reports less than the gap attributes to it (LOW), z < 0 means more (HIGH).
- **M2, CUSUM of D2.** Two one-sided CUSUMs on the same z: S⁺_w = max(0, S⁺_{w−1} + z_w − k) and
  S⁻_w = max(0, S⁻_{w−1} − z_w − k), with k = 0.5 (DESIGN CHOICE, fixed) and S = 0 at week 2. Alarm
  when max(S⁺, S⁻) > θ2. Both sums return to 0 after an alarm, because the meter is then inspected.
  The direction is that of the sum that crossed.
- **R1, replay rule** (from the draft, fixed). A meter alarms on day d if at least 24 consecutive
  intervals qualify. An interval qualifies when its reading equals the same interval of day d − 1
  exactly at 0.001 kWh, and the same-slot expectation is at least 0.05 kWh. The same-slot expectation
  is the median of that meter's delivered readings at that slot over the previous 14 days. The weekly
  job reports R1 if any day of the week alarms.
- **R2, frozen rule** (from the draft, fixed). At least 8 consecutive delivered readings exactly
  equal, each with a same-slot expectation of at least 0.05 kWh.
- **Monitor (union).** A meter-week is in alarm if M1, M2, R1 or R2 alarms.

R1 and R2 look for exact repetition. The simulator never produces that by itself, which is why CP8's
stuck-meter score was withdrawn. Their detection and false-alarm rates are therefore reported as
**properties of the simulator, not results**. Only rates that rest on D2 (M1, M2) are claims. In
the field, R1 and R2 would have to run on raw readings, before any head-end estimation, because
estimated fill-ins repeat values.

The study module may compute D2 for an episode by updating one column of the window's normal
equations. If it does, a test proves equality with `p3_single_meter.d2_stat` to 1e-9 relative.

## 4. Thresholds and the selection rule (fault-free development data only)
- **Only fault-free development data chooses anything.** Grid semiurb5, observation seed 921. No
  injected episode, no label and no variant data is used to choose a threshold, a rule or a setting.
- **Week roles** (protocol 00 split, from week 2 on): training w mod 4 ∈ {0, 1} (24 weeks), validation
  w mod 4 = 2 (13 weeks), test w mod 4 = 3 (13 weeks).
- **c_i, s_i**: fitted on each grid's own fault-free training weeks. This is label-free calibration on
  the meter's own history. The variant gets the same rule; it is not a selection.
- **θ1** is the 0.99 quantile (numpy default, linear) of |z_i,w| over all meters and the semiurb5
  validation weeks, about 1 352 meter-weeks: 1% false alarms per meter-week on validation weeks, by
  construction.
- **θ2** is the smallest h on the grid 0.5, 0.6, …, 30.0 for which M2's new-alarm rate on the
  semiurb5 validation meter-weeks is at most 0.01. The CUSUM runs over all weeks from week 2, and
  alarms are counted at validation weeks.
- **R1 and R2** have no threshold chosen from data (24 and 8 intervals, 0.05 kWh, 14 days are fixed
  above). k = 0.5 is fixed.
- **Freezing.** θ1 and θ2 are written to `results/p12/dev.json`. The variant subcommand reads them
  from that committed file and changes nothing. If a measured false-alarm rate turns out high, it is
  reported, and nothing is selected again.

## 5. Data roles
| Role | Data | Seeds | Weeks | Used for | Label in every report |
|---|---|---|---|---|---|
| Calibration | semiurb5, world seed 0, d = 0.5, 366 days (the development world, cache `truth_0281acb86e51.npz`) | observation 921 | training | c_i, s_i | development |
| Selection | same | 921 | validation | θ1, θ2 | development, selection data |
| Development false alarms | same | 921 | test | E1 | development (held out in time) |
| Development episodes | same | 921; episodes 922 | onset days 28 to 308 (8-week classes) or 28 to 357 (7-day classes) | E2 to E5 | development |
| Partly new evaluation | `1-LV-urban6--1-sw` (112 loads, 7 PV, no storage; `results/cp1_simbench_facts.json`), world seed 0, d = 0.5, 366 days (cache `truth_63d84f75aec5.npz`) | observation 923; episodes 924 | c_i, s_i on its training weeks; false alarms on w mod 4 ∈ {2, 3}; episodes as on development | E1 to E5, H12a to H12c | **partly new: scenario-1 variant of an examined grid (urban6), run once; not confirmatory, not an untouched grid** |
| Interaction (secondary) | semiurb5 development world | observation 921; placement 925 | whole year | E6 | development |

- **Why urban6--1-sw and not rural2--1-sw.** D2's confirmatory outcome on rural2's topology is already
  known (P2C-06). D2 has never run on urban6's topology. The urban6 variant also has more meters. T01
  uses the same world config, so a hash-identical cache file can be shared.
- **Episodes** on development overlap the calibration weeks. The paired null in section 6 controls for
  that. In each episode the meter is drawn uniformly among all meters, as in protocol 06.
- **Seeds.** 921 to 929 are reserved for T06; none is used elsewhere. 921: development observation.
  922: development episodes. 923: variant observation. 924: variant episodes. 925: interaction
  placements. 926: bootstrap. 927 to 929: spare, used only under a dated addendum. Per-episode streams
  are derived as `default_rng([seed, setting, episode])`. The injector never draws from the scenario's
  observation stream, so a run with no injection uses exactly the draws it used before.
- **Order.** Development runs first. Its result is committed, and then the orchestrator reviews it.
  Only then is the variant run, once. A rerun after a bug fix is reported with its reason and both
  outputs (protocol 00, section 3).

## 6. Endpoints (per grid; per rule M1, M2, R1, R2 and the union; SIMULATED)
Rates get Wilson 95% intervals. Medians get a bootstrap 95% interval (1 000 resamples, seed 926).

- **E1, false alarms.** On fault-free data, alarms per meter-week and per meter-day (meter-week / 7),
  on development test weeks and on variant weeks w mod 4 ∈ {2, 3}. Also the share of meters with at
  least one false alarm over those weeks.
- **E2, detection rate against magnitude.** For each class and setting, the share of episodes in which
  the corrupted meter alarms at a check whose window overlaps [d0, d0 + horizon). Next to it, the
  **paired null**: the same meter and the same checks with no injection (the chance rate).
- **E3, time to detect.** Days from onset to the end of the first alarming window,
  7(w + 1) − d0, reported in weeks. Median and quartiles per setting. An episode not detected within
  its horizon is censored at the horizon and counted. The median is reported as "more than 8 weeks"
  when fewer than half are detected.
- **E4, localisation.** For each detection, whether the corrupted meter has the largest |z| (M1) or the
  largest CUSUM (M2) of all meters at the first alarming check.
- **E5, spill-over.** Alarm rate per meter-week on the other meters during episode checks, against
  their fault-free rate at the same checks. One wrong meter must not send a person to a neighbour.
- **Strata.** E2 for under-reporting and for drift at ±2%, by tercile of the corrupted meter's mean
  fault-free energy.
- **E6, interaction (secondary, development only).** Frozen version 1 (`shahid/detect.py`,
  `results/detector_params.json`, unchanged) on the semiurb5 fault-free year. Run once with no tamper,
  and once for each of 8 placements: one meter, drawn without replacement by seed 925, under-reports
  with f = 0.5 from day 14 to the year's end. Reported: false OUTAGE verdicts per transformer-year and
  per meter-day, next to protocol 00's limit of 0.001 per meter-day. An under-reporting meter is
  load-shaped unmetered energy in miniature.

**Pre-declared hypotheses** (judged separately on development and on the variant):
- **FA condition** for a rule on a grid: the lower Wilson bound of its measured E1 rate per meter-week
  is at most 0.01.
- **H12a (primary).** Under-reporting with f = 0.5 is detected by M1 at a check that ends at most 14
  days after onset in at least 0.5 of episodes, and M1 meets the FA condition. This is the brief's
  "feeding the system false information".
- **H12b (drift).** For r = +2% and r = −2% per week, judged separately: the median time to detect
  by M2 is at most 4 weeks, and M2 meets the FA condition. M1's value is reported next to it, as the
  draft's D2.
- **H12c (transfer).** θ1 and θ2, chosen on semiurb5 only, meet the FA condition on the variant.

Each hypothesis is **supported** if its criterion holds and **not supported** otherwise. If the FA
condition fails, the hypothesis is not supported, whatever the detection rate. R1 and R2 carry no
hypothesis. Negative results are reported in full.

## 7. Authority (I5) and explanations (I6)
Findings are routed by what the monitor can see, never by the injected label. The table lives in
`configs/p12_monitor.yaml`, and tests cover it.

| Finding | Class | SHAHID may do alone | Human |
|---|---|---|---|
| M1/M2 HIGH (meter reports too much) | H4 meter fault | annotate the meter as low-trust and open a maintenance ticket | decides any visit or replacement |
| R2 frozen register | H4 meter fault | annotate the meter as low-trust and open a maintenance ticket | decides any visit or replacement |
| M1/M2 LOW (meter reports too little) | H4 or H5, undecided: a fault and tampering look the same in energy data | nothing; the case goes to the human queue only | decides whether it is a fault or an integrity case |
| R1 replay | H5 integrity | nothing; the case goes to the human investigator queue only | the whole investigation |

- **Nothing acts on a customer**: no disconnection, no billing change, no dispatch. The low-trust
  annotation is a label on the data. Version 1 does not read it.
- **Weekly review.** Every finding also appears in the weekly list for a person.
- **Shared configuration.** Any rule for `configs/escalation.yaml` (orchestrator-only) is proposed
  as exact text in `docs/process/ledger_pending/T06.md`.
- **Explanations** are templates filled from the finding record: meter, rule, statistic, threshold,
  direction, weeks. A LOW explanation says that the data cannot tell a fault from tampering.

## 8. Implementation constraints for step 2 (fixed now)
- **`shahid/inject.py`** holds pure functions. They take the reported matrix, a list of specs and a
  seed, and return the corrupted copy and the label rows.
- **The hook** is a `scenario.simulate` config key `inject:`. It is optional and off by default. It
  acts after `observe.meter_readings` and before `observe.delivery`, and it takes no draw from the
  observation stream.
- **Equality tests (`tests/test_inject.py`):**
  - with no `inject` key, and with an empty one, `simulate` output is byte-identical to the base
    commit 4107d68 code on a small slice (golden hash recorded from that code), so Phase 1 results
    cannot move;
  - truth is unchanged under every class;
  - post-hoc injection on the observed matrix (used by the study, for speed) equals the hook's
    output on every delivered cell.
- **`tests/test_p12.py`:**
  - the monitor reads `observed/` and `context/` only, never `labels/` or `truth/`. This is the T06
    counterpart of `tests/test_no_leak.py`, which is outside this task's paths;
  - the routing table contains no customer action, and an H5 or undecided finding produces no
    automatic action;
  - any fast D2 path equals `d2_stat`.
- **Frozen files**: `shahid/detect.py` and `results/detector_params.json` are unchanged (DoD check).

## 9. Outputs and commands
`python -m shahid.p12_meter_health <sub>`, stamped, deterministic, SIMULATED:

| Subcommand | What it does | Writes |
|---|---|---|
| `worlds` | builds the two fault-free worlds, or loads them from the hash-named cache | — |
| `dev` | development calibration, selection, E1 to E5 | `results/p12/dev.json` |
| `variant` | refuses to run without a committed `dev.json` | `results/p12/variant.json` |
| `e6` | E6 | `results/p12/e6.json` |
| (none) | fast: aggregates whatever exists, marks what was not run, and adds the injection table | `results/p12/meter_health.json` |

## 10. Compute budget
Measured 25 Nov 2026 with SHAHID_WORKERS = 2, **while another heavy job (T05 R2) ran on the same
machine**, so these are upper-side figures. The slices used existing functions only, and their cache
files were deleted.
- **Power flow.** semiurb5, 14 days (1 344 steps): 45.9 s, 34.1 ms per step. `1-LV-urban6--1-sw`, 5
  days (480 steps): 27.0 s, 56.2 ms per step, pool start-up included. A full year is 35 136 steps:
  about 20 min for semiurb5 and 25 to 33 min for the variant. **Each world build exceeds 15 min** and
  needs an orchestrator slot. Alternatively, the hash-identical cache file can be copied (semiurb5:
  `truth_0281acb86e51.npz` exists in T01's worktree; the variant file `truth_63d84f75aec5.npz` comes
  from T01's planned night run).
- **Observation layer.** On a cached world, 14 days took 3.98 s, grid loading included, so about
  1 to 2 min per year. Imputation took 0.05 s per 14 days.
- **D2.** 28.9 ms per 7-day window with 104 meters. A plain run (2 700 episodes, at most 9 checks
  each, about 24 300 windows) is about 12 min on development and 14 min on the variant. The
  one-column update of section 3 should cut this to a few minutes. R1 and R2 scans cost under 1 ms
  per slice.
- **Subcommand estimates.** `dev` about 15 min at most, `variant` about 15 min at most,
  `e6` about 10 min (9 years of observation, about 1 min each, plus version 1 at about 13 s
  per transformer-year, BUS-04). The default aggregation takes seconds.
- **Total.** About 40 min without world builds, about 1.5 h with them, under the 10 h threshold of
  protocol 00.
- **If a subcommand exceeds 15 min**, the worker stops and asks for a slot. The episode count is not
  reduced without an addendum. The interaction (E6) is cut first if compute is short.

## 11. Limitations stated with every result
- One meter is corrupted at a time. Tampering that also touches the transformer meter or several
  meters together is out of scope.
- A meter corrupted before its calibration weeks is invisible to the standardised D2, because its
  error is part of c_i.
- Simulated meter noise is independent between intervals. Field meters, head-end estimation and real
  consumption have structure the simulator lacks, so R1 and R2 look perfect here and may not in the
  field.
- **Out of scope.** D1 (neighbour voltage) is not used: it measured at most 0.0533 on rural2
  (P2C-06). The added-noise class of protocol 06 is not repeated.
- The monitor names a meter whose data disagrees with the transformer. It cannot say why.

## 12. Changes from the draft
- The draft's confirmatory grid becomes a "partly new" scenario-1 variant, because no untouched grid
  is left (protocol 00, P2C-01).
- Seeds are 921 to 929 instead of 1131 and 1141.
- The 1% false-alarm rate is set on validation weeks only and reported on held-out weeks. The draft
  calibrated in-sample.
- Additions:
  - M2 (CUSUM), for drift;
  - the paired null, and E5 spill-over;
  - the FA condition and H12c;
  - the routing table (section 7);
  - the separate label table;
  - the draft's frozen and replay rules defined exactly (replay as a one-day loop);
  - persistent biased readings.
- Deviations follow protocol 00, section 5.

## Addendum A, 2026-11-25: names, draft date, cached worlds (before any code or run)
Recorded under protocol 00, section 5, after the orchestrator's review and before any code for this
protocol or any run. No development or variant outcome had been seen.
- The hypotheses are renamed H12a, H12b and H12c, because protocol 13 (T07) uses H13. The criteria
  are unchanged.
- The draft this protocol adapts was written on 17 Nov 2026.
- The E6 subcommand is named `e6` and writes `results/p12/e6.json`.
- A world may be loaded from a hash-named cache file copied from another worktree. The files are
  content-addressed by world config, derived and gitignored. Each result file records which world
  files were copied, with their names.

## Addendum B, 2026-11-25: one alarm per meter-week when rules co-fire (before any dev, variant or e6 run)
Recorded under protocol 00, section 5, after the orchestrator's review of step 2 (80928d8) and before
any `dev`, `variant` or `e6` run. No development or variant outcome had been seen. The only
observation behind it comes from synthetic test data: a frozen register also repeats the previous
day, so R1 fires together with R2.
- **Findings.** Both are kept: the automatic H4 low-trust annotation and maintenance ticket (R2), and
  the human-only H5 case (R1). The human side is the safe one, and nothing acts on a customer.
- **Counting.** Every endpoint counts at most one alarm per meter-week. When several findings fall
  on the same meter-week, that alarm is attributed to the class with the most human authority, in
  the order H5, then H4 or H5 undecided, then H4. This applies to E1's count of findings by route
  class. Per-rule rates (M1, M2, R1, R2) and the union were already counted per meter-week and do
  not change.
- **Reported.** The number of meter-weeks on which R1 and R2 both alarm: on fault-free evaluation
  weeks (E1), and in the replay and frozen episodes (E2).
- The counting code is changed accordingly, with a test, before the first `dev` run.
