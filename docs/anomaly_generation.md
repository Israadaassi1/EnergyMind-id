# Anomaly and data-quality generation

Status: IMPLEMENTED and SIMULATED. Code: `shahid/world.py` (truth), `shahid/observe.py`
(observation), `shahid/scenario.py` (events, labels). Defaults: `configs/defaults.yaml`. Every
parameter value is an ASSUMPTION or DESIGN CHOICE (register: `docs/ASSUMPTIONS.md`). No value is
taken from a metering or communication standard, and none represents Tunisian (STEG) practice.

## Pipeline

1. **Profiles** (REUSED): SimBench absolute load and PV profiles, 2016, 15-min.
2. **Customer diversity** (ORIGINAL, `diversify`, knob d): per customer and day, a time shift of
   round(N(0, 4d)) intervals and a scale LogNormal(−s²/2, s) with s = 0.3d. Per interval, an AR(1)
   log-noise with φ = 0.7 and marginal sd 0.5d, corrected to mean one. d = 0 is SimBench unchanged.
3. **Baseline truth** (REUSED solver): one pandapower AC power flow per interval for the full year.
   Cached in `cache/` by world-config hash.
4. **Physical events** re-solve the power flow only for the rows they affect (`apply_physical`).
5. **Unmetered energy** is added to the true transformer energy.
6. **Observation**: meter error, transformer-meter error, delivery (loss, delay, failures).
7. **Labels** are written by the same code that injects the events.

## Classes

| Class | Layer | Generation rule | Parameters (default) | Label |
|-------|-------|-----------------|----------------------|-------|
| Physical outage | truth | Open one LV line (`line` index or `feeder` k). Customers downstream are isolated. The power flow is re-solved for rows [a, b). Isolated loads and their PV go to 0 and their voltage is undefined. Unpowered meters send nothing | `start_step`, `duration_steps`, line | episode `OUTAGE`; cells `OUTAGE` |
| Communication failure | observation | Readings of a meter set are not delivered during [a, b). The set is a concentrator group, an electrical zone (`zone`, for the hard negative where comms and zone coincide) or an explicit list. With `backlog: true` the readings arrive after b plus U{0..`backlog_spread`} intervals | `backlog` (true), `backlog_spread` (4) | episode `COMMS_FAILURE`; cells `COMMS_FAILURE` |
| Concentrator mapping | context | `aligned`: one concentrator per feeder. `random`: same group sizes, meters shuffled | `comms.concentrators` (aligned) | — |
| Random missing reading | observation | Each reading independently never arrives with probability p | `p_missing` (0.01) | cells `RANDOM_LOSS` |
| Delayed reading | observation | Each reading independently arrives late with probability p, by Geometric(1/mean) extra intervals | `p_delay` (0.03), `delay_mean_intervals` (4) | cells `DELAYED` |
| Real load change | truth | Multiply the load of a meter set by a factor over [a, b), then re-solve. Used to build "comms failure during a real load change" | `factor`, `zone` or `meters` | episode `LOAD_CHANGE` |
| Unmetered energy | truth | Energy the transformer sees but no meter reports. `constant`: kw × 0.25 kWh per interval. `profile`: kw × aggregate-load shape normalised to mean 1. Added after the power flow | `world.unmetered` (none) | in `truth/powerflow.npz` |
| Meter error | observation | Fixed gain 1 + N(0, `gain_sd`) per meter. Noise N(0, sqrt((`noise_rel_sd`·E)² + `noise_abs_kwh`²)). Quantised to `quant_kwh` | 0.005, 0.002, 0.0005 kWh, 0.001 kWh | — |
| Transformer-meter error | observation | Same model, one meter | `gain_sd` 0.002, `noise_rel_sd` 0.001, `quant_kwh` 0.01 | — |
| Outage backfill | observation | Optional, default off. After restoration, meters upload the outage intervals with 0 kWh | `outage_backfill` (false) | — |
| Last-gasp message | observation | Optional, default off. A power-fail message at outage onset in `observed/events.parquet`. No headline result uses it | `last_gasp` (false), `p_last_gasp` | — |

The transformer meter is assumed always to deliver on time (ASSUMPTION A-TCOMMS).

## Meter-side faults: drift, biased and falsified readings (protocol 12)

Status: IMPLEMENTED and SIMULATED; results are in the ledger (P12-01 to P12-06). Protocol:
`docs/process/protocols/12_meter_health.md`. Code: `shahid/inject.py` (class rules), the optional
`inject:` key of `scenario.simulate` (off by default), and `shahid/p12_meter_health.py` (study and
weekly monitor). Settings: `configs/p12_study.yaml`. Every value is a DESIGN CHOICE of the protocol.

- **Where.** Observation layer only. The injector replaces one meter's reported energy (after its own
  gain, noise and register quantisation) from the onset on and re-quantises it to the register
  resolution. The truth (power flow, true meter and transformer energy), the transformer reading,
  the voltage channel and delivery are unchanged. A reading that is not delivered stays missing.
- **Randomness.** The class rules draw no random numbers, so a scenario with injection uses exactly
  the observation draws of the same scenario without it. The study draws the corrupted meter and the
  onset day per episode from its own stream, `default_rng([seed, setting, episode])`, with seeds 921–926
  (development observation and episodes, variant observation and episodes, E6 placement,
  bootstrap).
- **Labels.** The injector writes `labels/meter_faults.parquet` (meter, class, label, setting, start,
  end). `labels/episodes` and `labels/cells` are unchanged. Only the evaluation side reads it.
- **Default off.** With no `inject` key, `simulate` output equals digests recorded from the simulator
  before the hook existed, on three slices covering every simulate path (`tests/test_inject.py`).

| Class (brief term) | Rule from onset t0 (x = the reported reading) | Settings (`configs/p12_study.yaml`) | Label |
|---|---|---|---|
| Sensor drift | gain rises or falls linearly, `y = (1 + r (t - t0) / 672) x` | `r` in `{-0.02, -0.01, -0.005, 0.005, 0.01, 0.02}` per week, horizon `56` days | `METER_DRIFT` |
| Biased reading, offset | `y = x + b`, persistent | `b` in `{-0.05, -0.02, 0.02, 0.05}` kWh per interval | `METER_BIAS` |
| Biased reading, gain | `y = g x`, persistent | `g` in `{0.8, 0.9, 1.1, 1.2}` | `METER_BIAS` |
| Falsified, under-reporting | `y = (1 - f) x`, persistent | `f` in `{0.3, 0.5}` | `FALSIFIED_SCALE` |
| Falsified, replay | the day before onset is played in a loop | `7` days | `FALSIFIED_REPLAY` |
| Falsified, frozen | the last reading before onset, held constant | `7` days | `FALSIFIED_FROZEN` |

The monitor that looks for these classes, its thresholds (chosen on fault-free development data only)
and its routing (I5: nothing acts on a customer) are defined in protocol 12 and
`configs/p12_monitor.yaml`. In this simulator, its replay and frozen rules look for exact repetition,
which the simulator never produces by itself. Their rates are therefore properties of the simulator,
not results.

## Measured properties of the generator (`results/cp3_checks.json`, ledger C3-xx)

- **Re-solve vs naive subtraction** (600 cases: 30 zones of 1–37 meters × 20 random intervals).
  The re-solved transformer energy differs from "baseline minus the lost customers' energy" by a
  median of 0.0015 kWh per interval and at most 0.047 kWh. Where more than 0.1 kWh was lost, the
  difference is 0.18% of the lost energy at the median and 0.76% at the 95th percentile. The mean
  difference is negative: an outage also removes the line losses of the isolated part.
- **Unmetered energy added after the power flow** vs a real 2 kW load at the far end of the
  largest feeder (200 intervals). The error is at most 0.0089 kWh per interval, 1.8% of the
  injected 0.5 kWh. Mean error is +0.0028 kWh, the extra line loss the post-hoc addition ignores.
- **Fault-free baseline** (semiurb5, d = 0.5, full year): 1.006% of readings never arrive and
  108 897 readings are delayed. True line losses are 769 kWh, 0.2% of transformer energy. The
  transformer-meter gain draw in this seed is 0.9974, so its calibration error (−0.26%) is larger
  than all line losses.

## Not modelled
Phase imbalance (the power flow is balanced three-phase), fuse operation dynamics, partial
outages of one phase, meter clock drift and tariff-register semantics. Voltage surges, sags, swells and other
transients shorter than a reading are not modelled either: the meters report quarter-hour energy, which averages
them away, and the data hold no power-quality channel (power quality is OUT OF SCOPE in `docs/BRIEF_COVERAGE.md`).
A surge that damages a meter or its modem shows here only as that meter going silent. A demand surge (customers using much more energy for a while) is a load change in the simulated world, so the transformer meter sees it too; the constructed day `surge_or_bad_reading` (SURGEDAY) sets one beside a meter whose readings are ten times too high, which the transformer meter does not see, so consistency rule V2 flags only the bad reading. The same reading misleads the detector on a one-meter silence in that hour (`docs/LIMITATIONS.md` item 34). Single-meter faults of CP8 and protocol 06
(seven-day gain, bias, noise) are injected in their study code; protocol 12 adds the classes above.
