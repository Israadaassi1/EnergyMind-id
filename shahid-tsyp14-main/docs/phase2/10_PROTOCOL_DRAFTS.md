# Protocol drafts for the two Phase 2 features that need overnight runs (F-03, F-04)

**Status.** DRAFTS written during the Phase 2 audit (17 November 2026). They are not registered. A
draft becomes a protocol when the team copies it to `docs/process/protocols/` as protocol 11 or 12
and commits it **before any code for it exists**, as protocol 00 requires
([../process/protocols/00_common_frame.md](../process/protocols/00_common_frame.md)). Every
DESIGN CHOICE below is a proposal the team can change before registering, and not after. Frame,
safety rule (v3), matching rule (addendum D) and reporting conventions are those of protocol 00.
Ledger identifiers refer to [../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md).

## 0. Data available for a confirmatory test (applies to both drafts)

**The untouched grids are exhausted.** Every scenario-0 SimBench LV grid has now produced detector
outcomes: semiurb5 (development), urban6 (CP7), rural3 (CP11), rural2 and semiurb4 (protocol 05).
`1-LV-rural1--0-sw` has 13 loads and was declared too small in protocol 00. A Phase 2 confirmatory
test therefore cannot be "a grid never used before" in the sense of protocol 05.

**Proposed confirmatory data (DESIGN CHOICE, to be stated as such in every result).** The
scenario-1 variants of two examined grids that carry no storage
(`results/cp1_simbench_facts.json`, network facts only; no detector has run on them):

| Grid | Loads | PV units | Storage | Relation to an examined grid |
|---|---|---|---|---|
| `1-LV-urban6--1-sw` | 112 | 7 | 0 | same topology as urban6 (111 loads, 5 PV); different load set and more PV |
| `1-LV-rural2--1-sw` | 103 | 9 | 0 | same topology as rural2 (99 loads, 8 PV); different load set and more PV |

Phase 1 used scenario 0 only because SimBench storage has no profile (A-STORAGE); these two
variants have no storage, so that reason does not apply. They are **partly new**: new customers,
profiles and PV, but the same feeders and zones. Results on them are labelled
"confirmatory, run once, on scenario-1 variants of examined grids", never "untouched grid".

**Seeds.** Protocol 00 lists seeds already used (1, 101–103, 201–202, 301–303, 401–458, 501–502,
701–721, 8xx, 9xx). These drafts use the block 1101–1199 (event streams seed + 1000, offset streams
seed + 2000, so no collision with any earlier stream).

**Compute.** Each scenario-1 grid needs a new fault-free year of power flow. CP7 needed about
1 121 s for one new grid's fault-free year and three event seeds with two workers (FC-01), so both
grids fit in one overnight slot of [06_ROADMAP.md](06_ROADMAP.md).

---

## Draft protocol 11 (feature F-03): version 1.2, a load-dependent gap baseline

### Question

Does replacing version 1's constant recent-gap baseline with a baseline that depends on the
reporting load keep the safety rule (v3) when load-shaped unmetered energy is present at the levels
reported for Tunisia, without breaking it in the nominal case?

### Background (measured, post-hoc)

- Version 1 breaks the 5% missed-outage limit between 2 and 3 kW of load-shaped unmetered energy on
  the development grid, about 5 to 7% of mean transformer energy
  ([../process/AUDIT.md](../process/AUDIT.md) Section 10); it fails on three grids at 5 kW (TN-H4).
- The gap residual correlates with load change under load-shaped unmetered energy (0.56) and under
  transformer-meter gain error (−0.71); a load-dependent fit cuts the residual spread by 21% and 26%,
  against 2% nominal (CP10-T8, `results/cp10.json` `gap_diagnostic`).
- Press reports put STEG's non-technical losses at about 7% of production
  ([03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md), Section 2.4).

### Simulator issue to settle before registration

In `shahid/scenario.py`, `simulate` computes unmetered energy as
`unmetered_kwh(cfg["world"], w["lp"])` from the **baseline** load of the world and adds it to the
transformer after the power flow. It does not see physical events. During a simulated outage the
unmetered energy therefore keeps flowing at its full value, as if every illegal connection sat
upstream of the opened line. This is realistic for public lighting or upstream theft, and wrong for
theft connected behind the customers who lost supply. It changes the residual R during outages, so
it changes the very failure F-03 is meant to fix. (Verified by reading the code; its effect on the
published unmetered cells is not measured.)

**DESIGN CHOICE for the protocol:** two placements, both reported.
- **upstream** (version 1's existing model, unchanged): unmetered energy ignores outages.
- **distributed** (new): the same total split over customers in proportion to their baseline
  energy, and set to zero for a customer while that customer has no supply (`no_supply` in
  `scenario.simulate`). Requires one new simulator option, off by default, with a test that the
  default output is byte-identical to today's.

### Method under test

Version 1.2 (new module, for example `shahid/detect_v12.py`; `shahid/detect.py` is not edited):
- gap baseline per decision: `gap = a + b × S(t)`, where S(t) is the summed energy of the meters
  reporting at t, fitted by least squares on the fully reported intervals of the last W days before
  onset (version 1 uses the median gap of the last day, which is the case b = 0, W = 1);
- the residual R subtracts `a + b × S(t)` instead of `gap0`;
- `fit` estimates `gap_sd` and `gap_acf1` on the residual of the same load-dependent fit;
- everything else (expected energy M, its spread, Student-t ratio, prior 0.5, abstention band 0.03,
  K = 2, L_max = 4) is version 1 unchanged.

**Equality test, written before any run:** with b forced to 0 and W = 1, version 1.2 equals
`shahid.detect` verdict for verdict and posterior for posterior, as `tests/test_phase2.py` does for
version 2.

### Candidates and selection (development only)

- Window W ∈ {1, 3, 7} days. Nothing else is tuned; the band stays 0.03.
- Development data: semiurb5, fitting on the fault-free year's training weeks (week mod 4 ∈ {0, 1}),
  selection on validation weeks (week mod 4 = 2) of new event seeds 1101–1103 (CP5 mix) and of the
  fault-free year (seed 1).
- Unmetered levels (share of the grid's mean true transformer power over its fault-free year,
  computed once from simulator truth and written into the protocol's parameter file before any
  detector run): 0, 2, 5 and 7%; load-shaped (`kind: profile`); both placements.
- Rule: among W meeting rule v3 at **every** level up to 5% under both placements, choose the one
  with least abstention at 5%. If none meets it, choose the W with the lowest missed-outage rate at
  5% and report the result as "not feasible at 5%". Freeze W and commit the parameter file.

### Confirmatory run (once)

- Grids: `1-LV-urban6--1-sw` (primary) and `1-LV-rural2--1-sw` (Section 0). Fit on each grid's own
  fault-free year, training weeks, as in `docs/eval_protocol.md`.
- Event seeds 1111–1113 (CP5 mix), test weeks; fault-free exposure: the fitting year's test weeks
  plus observation seeds 1121–1122.
- Levels 0, 2, 5 and 7%, both placements; version 1 is run on identical inputs as the reference.

### Endpoints

- **H12a (primary).** At 5% load-shaped unmetered energy, version 1.2 meets rule v3 on the primary
  grid under both placements, and version 1 does not. Supported, not supported, or harmful.
- **H12b (safety, nominal).** At 0%, version 1.2 meets rule v3 on both grids, and its coverage is at
  most 0.05 below version 1's (paired bootstrap, 1 000 resamples).
- **H12c (Tunisian average).** At 7%, version 1.2 meets rule v3 on the primary grid. Reported either
  way; a failure here sets the applicability statement ("applies where load-shaped losses are below
  X% of transformer energy").
- Secondary: transformer-meter gain error 2% cell (as CP6), because the same mechanism drives it
  (CP10-T8).
- Every number with Wilson or bootstrap intervals; failures by mechanism (missed, merged, false).

### What would make the team stop

If the development sweep shows version 1.2 breaking rule v3 at 0%, the protocol ends at development
with the registered outcome "recommend version 1", as protocols 01 and 04 did.

### Compute ESTIMATE

Development: 4 unmetered levels × 2 placements × 3 seeds on cached semiurb5 worlds (re-solves of
outage rows only) plus 3 windows of evidence: about 3 to 4 h with two workers. Confirmatory: two
new fault-free years plus the same matrix: one overnight slot.

---

## Draft protocol 12 (feature F-04): drift and falsified readings, and a weekly meter-health monitor

### Question

With all four injection classes the brief names now present in the simulator (synthetic faults,
sensor drift, biased readings, falsified readings), what does a weekly per-meter monitor detect, at
what false-alarm rate, and how soon?

### Background (measured)

- CP8: single-meter gain, bias and noise faults detected in at most 20% of 7-day episodes (C8-01).
- Protocol 06, confirmatory on rural2: per-meter gap regression (D2) detects gain × 0.5 in 0.3467 of
  cases, gain × 0.8 in 0.1067, bias −0.05 in 0.0067; neighbour voltage at most 0.0533; false alarms
  0.0101 per meter-window (P2C-06). On development, D2 named the right meter in 0.88 of detections
  (P2D-08).
- The stuck-meter result of CP8 was withdrawn as a simulator artefact: the simulator never repeats
  a reading.

### New injection classes (observation layer only; truth unchanged)

All are new options in `shahid/observe.py`, off by default, with a test that the default output is
byte-identical. One meter per episode; onset on a random day after the 14-day history.

| Class | Rule | Settings (DESIGN CHOICE) | Label |
|---|---|---|---|
| Drift | gain rises or falls linearly from 1 at onset by r per week | r ∈ {−2, −1, −0.5, +0.5, +1, +2}% per week, 8 weeks | DRIFT |
| Under-reporting (tamper) | reported = (1 − f) × true from onset | f ∈ {0.3, 0.5} | FALSIFIED_SCALE |
| Replay | the meter reports the same interval of the previous day | 7 days | FALSIFIED_REPLAY |
| Frozen | the meter reports its last true reading, constant | 7 days | FALSIFIED_FROZEN |

Gain and bias settings of protocol 06 are kept as the "biased readings" class, unchanged.

### Monitor under test

Weekly job, never automatic, its own escalation rule (a weekly ticket to a person, naming the meter
with its evidence):
- **D2** as registered in protocol 06 (7-day ridge regression of the transformer gap on every meter's
  reported energy), threshold re-set to 1% false alarms per **meter-week** on fault-free weeks;
- **R1 replay rule**: a meter whose 96 readings of one day equal those of the previous day within the
  register resolution for at least 24 consecutive intervals with a same-slot expectation of at least
  0.05 kWh;
- **R2 frozen rule**: the same reading for at least 8 consecutive intervals with a same-slot
  expectation of at least 0.05 kWh.

R1 and R2 detect exact repetition, which the simulator never produces naturally (the reason CP8's
stuck-meter score was withdrawn). Their detection rates are therefore reported as **properties of
the simulator, not results**, as the CP8 artefact rule requires. Only D2's rates are claims.

### Data

- Development: semiurb5 fault-free year, observation seed 1131; 150 episodes per setting.
- Confirmatory: `1-LV-urban6--1-sw` fault-free year, seed 1141; same settings, run once.
- False-alarm exposure: the fault-free weeks of each year, every meter, every week.

### Endpoints

- **H13a (primary, D2).** For under-reporting with f = 0.5, detection within 2 weeks of onset is at
  least 0.5 at the measured false-alarm rate (at most 1% per meter-week). This is the tamper case the
  brief calls "feeding the system false information".
- **H13b (drift).** For |r| = 2% per week, median weeks to detection by D2 is at most 4.
  Reported for every r; a drift never detected within 8 weeks is reported as such.
- Localisation: share of detections in which the corrupted meter has the largest statistic.
- Secondary: interaction with silent-group diagnosis. A meter under-reporting by half adds its
  missing energy to the transformer gap; report the version 1 fault-free false outage verdicts per
  transformer-year with and without one tampered meter on the grid (a tampered meter is load-shaped
  unmetered energy in miniature).

### Compute ESTIMATE

No power flow (observation layer only, cached worlds): development about 1 h, confirmatory about
1 h after the scenario-1 world exists (shared with draft 11).

---

## Registration checklist (for the team)

1. Decide the DESIGN CHOICES above (placements, windows, levels, settings, confirmatory grids).
2. Copy each draft to `docs/process/protocols/11_v12_gap_baseline.md` and
   `12_meter_health.md`; add the new seeds to protocol 00's list in an addendum.
3. Commit the two protocols alone, before any code for them. Record the commit hash.
4. Only then write the simulator options and their byte-identical default tests, then the methods
   with their equality tests.
