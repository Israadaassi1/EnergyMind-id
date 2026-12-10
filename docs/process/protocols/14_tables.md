# Protocol 14 — Consolidated results table, seed spread, ablations, calibration, latency (post-hoc, descriptive)

Registered 2026-11-25, before any code for it exists (task T05). Frame: protocol 00 (including its
25 Nov addendum on rural1-type networks). Everything is SIMULATED on SimBench grids.

## 1. Status and no-selection rule
- **Post-hoc and descriptive.** Nothing here chooses a method, threshold, parameter or rule. Version 1
  (`shahid/detect.py`, `results/detector_params.json`) is frozen; every number is a measurement of a
  frozen method or of a named variant.
- Ablation and variant rows are never used to select anything. Held-out (urban6), "untouched, run once"
  (rural3) and spent confirmatory grids (rural2, semiurb4) are only reported. Labels are read only on the
  evaluation side (`tests/test_no_leak.py` still covers version 1; new code lives in `shahid/p14_tables.py`).
- No outcome of this protocol may be quoted as a result of a new confirmatory run. Rerunning seeds
  801–803 on rural2 and semiurb4 only regenerates the per-episode records of protocol 05 (section 3).
- Policy lines: **v1** = frozen version 1 with the version 1 escalation table; **v1.1** = CP11 post-hoc
  gate policy (study code; meter-count gate n < 3, 1 h window, comms re-check as in
  `results/cp11_eval.json`, key `v1.1`; ledger CP11-T2b to T2f). The wired policy that task T01 builds
  is called v1.2 and is not in this protocol; a v1.2 line may be added later by a dated addendum, once
  T01's results exist. Every line says which of the two it describes.

## 2. Grids and their roles

| Grid | Role in the table | Fit | Event seeds (test weeks, week mod 4 = 3) |
|---|---|---|---|
| `1-LV-semiurb5--0-sw` | **development** (selection grid); fresh seeds, but the grid is not independent | own fault-free year, seed 1 | 301, 302, 303 (`cp7_dev_semiurb5`) |
| `1-LV-urban6--0-sw` | **held-out** (CP7, run once; later reused by p8, 07a, cadence, Tunisia) | own year, seed 1 | 301, 302, 303 (`cp7_heldout_urban6`) |
| `1-LV-rural3--0-sw` | **untouched**: "untouched, run once in Phase 1, since reused" | own year | 501, 502 stored; **503 added by this protocol** |
| `1-LV-rural2--0-sw` | **never used** before P2C-01: confirmatory (primary), run once; now spent | own year | 801, 802, 803 |
| `1-LV-semiurb4--0-sw` | **never used** before P2C-01: confirmatory (secondary), run once; now spent | own year | 801, 802, 803 |

Role names are those of the results README so the two never disagree. **Note:** no grid is untouched today (the role name "untouched" is the Phase 1 label of rural3); rural1 (13 loads) is unusable (protocol 00) and is not loaded; scenario-1 variants are not run here.

Seed 503 on rural3 is new (seeds used before: 1, 101–103, 201–202, 301–303, 401–458, 501–502, 701–721,
801–843, 851). It exists only to give three seeds; it is labelled "added post hoc, not independent evidence" and nothing depends on it.
The role column is copied into every output.

## 3. Consolidated results table (`results/p14/results_table.json`)
One row per grid, policy v1, test weeks. Positive class for precision and recall = OUTAGE verdict.
Definitions are those of `shahid.evaluate.rates` on labelled episodes (matching: addendum D, same onset,
Jaccard ≥ 0.5; a labelled episode with no matched group is MISSED):

| Column | Definition | Interval |
|---|---|---|
| coverage | share of labelled episodes with verdict OUTAGE or COMMS_FAILURE (1 − abstention; MISSED counts as not covered) | Wilson 95% |
| accuracy when deciding | correct cause among decided episodes | Wilson 95% |
| precision (outage), precision (comms) | `precision_outage`, `precision_comms` of `rates` | Wilson 95% |
| recall (outage), recall (comms) | `outage_recall`, `comms_recall` | Wilson 95% |
| false-outage rate | comms episodes called OUTAGE / comms episodes | Wilson 95%; also exact Poisson (section 6) |
| missed-outage rate | outage episodes called COMMS or MISSED / outage episodes | Wilson 95% |
| fault-free false outages | OUTAGE verdicts on fault-free years per transformer-year | exact Poisson 95% |
| ECE | section 7 | Wilson per bin |
| latency p50, p90 | section 8 | bootstrap |

Labelled-episode precision comes from an artificial mix (about one event per day, 40% outages) and is not
field precision; section 6 gives precision as a function of the outage rate.

**Where each value comes from**

| Grid | Per-episode values | Fault-free per transformer-year | Recomputed by a run? |
|---|---|---|---|
| semiurb5 (dev) | `results/records/cp7_dev_semiurb5__episodes.parquet`, `method == "bayes"`, `week == 3` (cross-check: `results/cp12.json` key `task5_headline.dev_test_weeks`) | `results/cp11_eval.json` `fault_free_pooled["semiurb5/v1"]` and `["semiurb5/v1.1"]` | no for the table; yes for group-level calibration (3) |
| urban6 (held-out) | `cp7_heldout_urban6__episodes.parquet` (cross-check `task5_headline.heldout_urban6`) | `fault_free_pooled["urban6/v1"]`, `["urban6/v1.1"]` | no |
| rural3 | `rural3_eps__episodes.parquet` (cross-check `task5_headline.untouched_rural3`) | `results/cp12.json` `task2_components` rows `v1` and `v1+gate`, key `false_outage_per_year.rural3` (1 transformer-year) | seed 503 only |
| rural2, semiurb4 | `results/p2/confirm.json` `<grid>.detection.v1` (aggregates only: recall, precision, rates, abstention, `latency_median`, `ci95`) and `<grid>.detection.v1.fault_free` (k, days, per_transformer_year) | same key | **yes**: per-episode records are not tracked (`results/p2/cache/` is ignored and absent) |

The tracked parquet files and JSON files are read as they are; they are never rewritten. The p14 rerun of
rural2 and semiurb4 (v1 only, seeds 801–803, same config as protocol 05: `p2_confirm.base/eps`, own fitted
year, band 0.03, test weeks) must reproduce `confirm.json` `<grid>.detection.v1` exactly on the keys
above. If it does not, that is reported with both values (protocol 00, section 3) and the stored value
remains the registered one. On any mismatch the run stops and the orchestrator is told before anything
else is built on it.

**Seed spread.** Per grid and per seed (listed above) every column except ECE is computed separately.
Reported: the three per-seed values, their min and max, and the pooled Wilson interval over all seeds.
No interval is built from three seeds (too few). rural3 shows seeds 501, 502 (stored) and 503 (added).
What varies with the seed: the labelled-episode draw (generator, `configs/cp5_episodes.yaml`) and the
observation noise, missing and late readings. What does not: the grid, the customer world (diversity seed
0), and the fitted parameters (fault-free year, seed 1). Spread therefore does not cover world or
parameter uncertainty; the table says so.

## 4. Ablations (`results/p14/ablation.json`)
Same labelled-episode metrics, same weeks, same seeds. Development grid first; the other grids are
reporting only, and no row feeds any choice. All variants reuse `detect.score`, `detect.fit` and the v1
thresholds; no parameter is searched.

- **A0 version 1** (reference), method `bayes`.
- **A1 without the energy balance.** The transformer meter is not used: only the structure of the silent
  set (`baselines.detect(method="structure")`, K=2, L=2, cover 0.9) and the count rule (`method="count"`).
  Stored for dev, urban6 and rural3 (`__episodes.parquet`, methods `structure`, `count`); rerun on rural2
  and semiurb4 with the same seeds. The energy-only counterparts already on file (naive share, step,
  z-test) are listed beside them, from the same files.
- **A2 without the feeder split.** Version 1 has no feeder split: it is protocol 03's variant P5
  (`shahid/p5_split.py`). The ablation is therefore reported in the direction the architecture allows:
  v1 (no split) against P5 (split by feeder), from `results/p5/p5_dev.json` (dev) and
  `results/p2/confirm.json` `<grid>.detection.P5` (rural2, semiurb4); urban6 and rural3 have no P5 run and
  show "not run". *Flag for review:* the brief's "without the feeder split" cannot be an ablation of v1;
  this is the honest reading.
- **A3 without load history.** New evidence variant in `shahid/p14_tables.py` (v1 untouched, equality
  test: with history it reproduces `detect.evidence` bit for bit). The expected energy of a silent group is
  the sum of per-meter means over the grid's training weeks (week mod 4 in {0, 1}), with no same-slot
  history, no anchoring on the last reading (rho = 0) and sd taken from the training weeks; the noise
  multipliers of `detect.fit` are fixed to 1 because they were fitted for the history estimator. **Label on every A3 output: "rough
  ablation: noise multipliers not refitted; not a clean estimate of what load history contributes;
  direction of the bias unknown".** No search over multipliers is made. Gap
  parameters, thresholds, abstention band and K, L are v1's. Also reported from stored families (dev only):
  history of 7 days and 28 days (`cp6_history_7`, `cp6_history_28`), which shorten the history but do not
  remove it. Fault-free false outages per transformer-year for A3 use the fitting year's test weeks (seed 1).
- Every ablation row states its guard: coverage change and false-outage change against A0 with the same
  seeds, paired bootstrap (1 000 resamples, seed 14, stratified by cause). No row is called "better".

## 5. Rates from small counts
Every rate built from few events carries an exact (Clopper–Pearson / chi-square) Poisson 95% interval:
`lower = chi2.ppf(0.025, 2k) / 2`, `upper = chi2.ppf(0.975, 2k + 2) / 2`, divided by exposure
(`cp11.poisson_ci`). Example: 2 false outage verdicts in 5.01 transformer-years is 0.40 per year with
0.048–1.44, not a point value; 0 events give 0 to 3.69 / exposure. Applies to the fault-free rates, the
safety cell (section 7) and the precision band (section 6).

## 6. Precision as a curve in the outage rate (`results_table.json`, key `precision_curve`)
For a policy line P and an assumed rate lambda of real outages per transformer-year:

precision_P(lambda) = lambda · r_P / (lambda · r_P + f_P)

- r_P = share of labelled outage episodes that policy P turns into an OUTAGE verdict (the *same* policy:
  for v1 the verdict share; for v1.1 the `outage_verdict` category of `results/cp12.json`
  `task2_components["v1+gate"]` outcomes. A gated line never borrows the ungated recall. Whole-feeder and
  single-connection outages are included as they occur in the stored families.)
- f_P = false OUTAGE verdicts per transformer-year on fault-free years (k events, exposure from the files
  of section 3; v1 and v1.1 separately).
- Band: precision at the Poisson 95% limits of f_P (r_P at its point value), and in a second band also at
  the Wilson limits of r_P (worst and best corner). lambda grid: 0.5, 1, 2, 5, 10, 20, 50, 100 per
  transformer-year, plotted on a log axis, one curve per grid and policy, with the event-mix precision
  as a marked point.
- **Field-mix caveat (printed on the figure):** the simulator has few single-customer outages. If real
  outages are mostly 1–2-customer events, r_P falls (and for v1.1 the gate removes them by design), so real
  precision is lower than the curve. The curve describes the simulated mix only.

## 7. Calibration (`results/p14/calibration.json`)
- Predictions: P(comms) of method `bayes` (posterior, prior 0.5). Three reported sets, never mixed:
  **G** all detected silent groups with a defined posterior at the deciding lead (as protocol 07a);
  **E-all** labelled episodes with a defined posterior; **E-decided** labelled episodes whose verdict is
  OUTAGE or COMMS_FAILURE.
- Bins: ten equal-width bins on [0, 1] (as protocol 07a); per bin n, mean predicted, observed share of
  COMMS_FAILURE, Wilson 95%. **ECE** = Σ n_b |mean predicted_b − observed_b| / N.
- Sources: G on urban6 and rural3 from `results/p7/reliability.json` (stored; ECE 0.492 and 0.496, pooled
  0.494); G on semiurb5 needs the group records, which are not tracked (`results/records/*__groups.parquet`
  is ignored): p14 recomputes them in memory through the functions of `shahid.records` without writing
  into `results/records`, and first checks that the regenerated episodes equal the tracked parquet.
  G on rural2 and semiurb4 comes from the rerun. E sets come from the episode parquet files and the rerun.
- **Framing (printed with every figure):** the held-out ECE is dominated by a base-rate mismatch: almost
  all silent groups are 1–2-meter random-loss groups that are truly COMMS, while the posterior assumes
  prior 0.5 and sees an outage-like residual. The labelled-episode ECE (E sets; 0.043 pooled on file) is
  reported next to it, without calling either "the" calibration.
- **Safety cell, reported explicitly:** groups with P(comms) < 0.1 whose true cause is COMMS_FAILURE
  (called or leaning OUTAGE although the customers have power): count k, n, share, exact interval, per
  grid; and the same cell after the v1.1 gate where the group files allow it.
- **Display calibration:** a monotone map (logistic on logit P) fitted on semiurb5 development records
  only, labelled "P(comms | simulated base rates)", shown beside the raw reliability diagram and applied to
  the other grids as a check. It is never used to re-decide, never replaces the posterior in any verdict,
  and its fit is not tuned against any held-out grid.

## 8. Latency (`results/p14/latency.json`)
`latency_intervals` is the delay from silent onset to the decision, K + L intervals (15 min each,
whole values 2 to 6), for labelled episodes with a matched group, by cause and for decided episodes.
Reported: p50 and p90 in intervals and minutes, with a 95% bootstrap interval over episodes (1 000
resamples, seed 14) and the per-seed medians; the full distribution as a histogram figure. Because the
values are integers from a 5-value grid, p90 is coarse and ties are stated. This is detection latency of
the frozen rule; it excludes the human approval time and the 8 h comms re-check. For rural2 and
semiurb4 only the median is stored; p50 and p90 come from the rerun.

## 9. Procedure, outputs, determinism
`python -m shahid.p14_tables` (no flags) reads the stored files, runs the reruns of sections 3, 4, 7
below, and writes `results/p14/{results_table,ablation,calibration,latency}.json` (stamped) and
`docs/figures/p14_*.png`. Every figure and file carries the label SIMULATED. Seeds are fixed (bootstrap
seed 14, event seeds above); the command is bit-identical on rerun except the stamp date. A test
(`tests/test_p14_tables.py`) checks: stored-file values equal the cross-check keys, A3 with history equals
v1, Poisson interval of 2 events in 5.01 years, precision monotone in lambda, the SIMULATED label, and that
no label column is read on the detector side.

Reruns: (R1) semiurb5, urban6, rural3: events, 3 seeds each, for A3 and group-level calibration, plus one
fault-free fitting year each; (R2) rural2, semiurb4: events 801–803 for v1, A1, and records; (R3) rural3
seed 503. No power-flow result is shared with any selection.

## 10. Compute budget (ESTIMATE, from a measured slice)
Slice: 71 days, `SHAHID_WORKERS=2`, cold cache (cache/ empty in this worktree), CP5-mix events with
`generator.n = 56`, plus one fault-free base run, fit and evidence table; times in seconds:

| Grid | events sim, cold (includes the world power flow) | events sim, warm | fault-free sim | fit | evidence |
|---|---|---|---|---|---|
| semiurb5 (104 loads) | 132 | 21.5 | 3.3–3.4 | 0.5–0.6 | 2.6 |
| rural2 (99 loads) | 145 | not measured | 3.6 | 0.6 | 2.4 |

Scaling by 366/71 = 5.15 (extrapolation, not measured at full length): cold world plus events about 11–12
min per grid-year the first time, warm events about 1.8 min, evidence about 13 s. Per grid: one cold world
(~11 min) + 3 seeds x ~2 min ≈ 17 min; the exact world cache is keyed by config hash, so grids already
cached on the machine are cheaper.

| Run | Content | Estimate (workers 2) |
|---|---|---|
| R0 | all stored-file reads, cross-checks, intervals, figures | 2 min |
| R1 | semiurb5, urban6, rural3 (3 grids x ~17 min), A3, groups, fault-free years | 55 min cold, 20 min warm |
| R2 | rural2, semiurb4 (2 x ~17 min), v1, A1, records | 35 min cold, 12 min warm |
| R3 | rural3 seed 503 | 3 min warm |
| Total | | about 95 min cold, about 40 min warm |

R1 and R2 each exceed 15 minutes: both go to an overnight slot scheduled by the orchestrator, run one
after the other, nothing heavy alongside. Memory is the limit, not time: `SHAHID_WORKERS` stays at 2.

## 11. Deviations
Changes after registration are committed as a dated addendum before the run they affect, stating that
no p14 output had been seen.

## 12. Items for the orchestrator's review (not decisions)
1. Role names follow the results README; no grid is untouched today.
2. rural3 has two stored seeds; a third (503) is added post hoc, not independent evidence (accepted).
3. "Without the feeder split" is read as v1 against P5, since v1 contains no split (accepted).
4. A3 needs a new evidence function; multipliers fixed to 1, with the label above (accepted).
5. rural2 and semiurb4 records are rerun only to regenerate protocol 05's per-episode data.

## Addendum B (2026-11-26): pooled descriptive safety bounds over the four grids not used for design
Registered before any code or result for it. Post hoc: the per-grid results (ledger rows P14-03 and P14-10 to
P14-11) were already seen. Descriptive: it chooses nothing, changes no threshold and feeds no selection.
- **Grids and data.** Held-out urban6, rural3 (seeds 501, 502), rural2 and semiurb4 (seeds 801–803); frozen
  version 1, method `bayes`, test weeks, from the committed rerun files `results/p14/run_<grid>_episodes.parquet`
  (rural3 from `run_rural3_episodes.parquet`). Development semiurb5 is excluded because it was used for design.
  rural2 and semiurb4 are spent (P2C-01) and reported only. Rural3 seed 503 is, under section 2 of this protocol,
  "added post hoc, not independent evidence" and is shown beside the registered pooled values, not inside: it is
  reported as a separate line (same definitions), never pooled.
- **Definitions, exactly those of ledger P14-03 (section 3).** Missed outage = labelled OUTAGE episode with verdict
  COMMS_FAILURE or MISSED, over labelled OUTAGE episodes. False outage = labelled COMMS_FAILURE episode with verdict
  OUTAGE, over labelled COMMS_FAILURE episodes.
- **Reported:** pooled missed k/n and false-outage k/n over the four grids, and per grid, each with an exact
  Clopper–Pearson 95% interval (`p14_tables.clopper`).
- **Independence check.** Cluster bootstrap over clusters = (grid, seed, calendar week of the episode start,
  from `start`), resampling clusters with replacement, B = 2000, numpy generator seed 14, 95% percentile interval of
  the pooled rate; both rates. Reported next to the exact interval. Where the bootstrap interval is degenerate
  (zero events in every resample) it is stated as such. The exact interval is the one quoted; the bootstrap only
  shows whether treating episodes as independent hides clustering.
- **Outputs.** New file `results/p14/pooled_safety.json` (stamped, labelled SIMULATED); command
  `python -m shahid.p14_tables` (assembly only, no simulation).
- **Not claimed.** An upper bound here describes the simulated mix of events on SimBench grids; it is not a
  field safety guarantee and does not transfer to real outage mixes.
