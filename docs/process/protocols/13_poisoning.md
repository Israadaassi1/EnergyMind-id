# Protocol 13: poisoned shared parameters (T07, simulated peers, development data only)

Registered 2026-11-25, before any code for it exists. Frame: protocol 00. Builds on protocol 08. SIMULATED.

## Question
If some peer nodes share biased or adversarial shape parameters, how many decisions of a receiving node
flip, with plain aggregation and with robust aggregation?

## Setup
- **Receiver B**: development grid `1-LV-semiurb5--0-sw`, fault-free year seed 1. Scale parameters
  (`gap_sd`, `gap_const`) fitted locally on its first 7 days after the 14-day warm-up (protocol 08, d = 7).
  No confirmatory or held-out grid (rural2, semiurb4, urban6, rural3) is used.
- **Peers**: N = 6 simulated nodes. Honest peer j in 0..5 shares the shape parameters fitted by
  `detect_v2.fit` on its own 7-day block of semiurb5 training weeks (disjoint blocks, block j starting
  7j days after warm-up end). These are simulated nodes on one grid, which understates real between-site
  spread: stated limit.
- **Shared** (as protocol 08): `rho_by_lead`, `sigma_mult_by_lead`, `rho1_by_lead`,
  `sigma1_mult_by_lead`, `gap_acf1`. Thresholds frozen (band 0.03, prior 0.5).

## Attacks (fixed in advance)
f of the 6 peers are attackers, f in {0, 1, 2, 3}; deterministic attackers send identical bulletins
(coordinated). Values are clipped to the schema range of docs/SHARING_PROTOCOL.md.
- **NARROW**: both sigma multiplier vectors x 0.5 (intervals too tight, risk of false outages).
- **WIDEN**: both sigma multiplier vectors x 2.0 (risk of abstention and missed outages).
- **RHO_UP**: both rho vectors + 0.05, clipped to 0.99.
- **RHO_DOWN**: both rho vectors - 0.30, clipped to 0.
- **NOISE**: every shared coordinate multiplied by exp(0.5 z), z standard normal per attacker.
Seeds 931-939 (reserved for T07): seed s picks which f peers are attackers (`default_rng(s)`
permutation) and the NOISE draws. Nine replicates per cell.

## Aggregation rules (fixed)
Coordinate-wise over the 6 peer bulletins: `mean`, `median`, `trim` (drop 1 max and 1 min, mean of 4).
References: `local` (no sharing) and `clean_mean` (f = 0, mean). Bulletins failing range validation are
dropped before aggregation.

## Measures (evaluation side; labels read only there)
On B's validation weeks (week mod 4 = 2), the same silent groups for every condition:
1. **Flip rate**: share of group decisions whose verdict (OUTAGE, COMMS, UNCERTAIN) differs from the
   `clean_mean` verdict. **Harmful flip rate**: on the fault-free year, flips into a confident OUTAGE
   (each is a false outage); on CP5 event seeds 101-103, flips from a correct to a wrong confident
   verdict, and from a decided verdict to UNCERTAIN (reported separately).
2. Coverage of the nominal 90% interval of z (as protocol 08) and fault-free outage verdicts per
   meter-day (Wilson interval).
3. **Breaking point**: smallest f at which a rule's harmful flip rate exceeds 0.01 or fault-free outages
   exceed 0.001 per meter-day.
Reported per (attack, f, rule): mean and range over seeds 931-939. No parameter is selected from these
results.

## Endpoint
- **H13**: at f = 1 and f = 2 of 6, `median` and `trim` keep the harmful flip rate <= 0.01 and
  fault-free outages <= 0.001 per meter-day for every attack, while `mean` breaks at some f <= 2 for at
  least one attack. At f = 3 (half) no robustness is claimed. Negative or partial results stay in.

## Compute budget (measured on a small slice)
Restructure (no reduction of the grid): the evidence of each silent group (R, M and every component that
does not depend on the shared shape parameters) is built ONCE per dataset (the fault-free year, and each of
the CP5 development event seeds 101-103); each condition then only rescores those rows with its aggregated
parameter vector. Rescoring is cached by aggregated vector, so identical vectors (for example median under
f = 0, or honest-only draws) are scored once. CP5 seeds 101-103 on semiurb5 are development data.

Measured on a small slice (semiurb5, one 7-day fit, one full validation evaluation), under load from another
heavy job (T05 R2) on the same machine, so timings are upper bounds: scenario simulation of the fault-free
year 1675 s (once, cacheable); one `detect_v2.fit` on 7 days 0.67 s; one full evaluation
(`p8_shared.val_measures`: evidence plus scoring, 1051 groups) 5.3 s. One rescoring alone is therefore at
most 5.3 s, since it omits the evidence build. Count: 5 attacks x 3 values of f x 3 rules x 9 seeds = 405
vectors plus references (local, clean_mean), about 410 per dataset. Upper bound without any caching:
410 x 5.3 s = 36 min per dataset, about 2.5 h for the four datasets, plus simulation (1675 s per dataset
under load; the three CP5 simulations are unmeasured and assumed similar, about 1.4 h in total). ESTIMATE
about 4 h under load, well under 10 h; with the restructure the rescoring should be a few seconds or less.
Rescoring above a few seconds would trigger the pre-stated fallback: seeds 931-933 for the four
deterministic attacks, 931-939 for NOISE only (all attacks, rules and f kept).

## Addendum A (25 Nov 2026, before any run of `build`, `evaluate` or the default command)
Recorded under protocol 00 section 5. No result of protocol 13 had been seen. These are choices made after registration:
- **Breaking point combination**: a cell is broken if the fault-free harmful flip rate OR the CP5 wrong-flip rate exceeds 0.01, or fault-free outage verdicts exceed 0.001 per meter-day.
- **H13 is judged on the seed mean** over seeds 931-939 for each (attack, f, rule); minimum and maximum over seeds are reported beside it.
- **Overlap**: the receiver's 7-day fit (first 7 days after warm-up) overlaps honest peer 0's block. Only shape parameters are shared, so the overlap is stated, not removed.
- `shahid/p8_shared.py` was not touched, so no protocol 08 reproduction test was added.
- The `build` function (simulation and fit wiring) has no test until its first run; the rescoring, aggregation and metrics are tested on tiny synthetic evidence.

## Addendum B, 2026-12-01: tighten-only acceptance (development-only rescoring)
Recorded under protocol 00 section 5, before any code of `shahid/sharing.py` or of the `tighten` subcommand
exists and before any guarded rescoring. Unlike addendum A, this addendum comes AFTER the protocol 13 results
(ledger P13-01 to P13-05, `results/p13/poisoning.json`) were seen: they showed that only the narrowing
direction hurts. The guard below is therefore a post-hoc, development-only defence rescored on the same
development evidence. No confirmatory claim is made from it. P13-01 to P13-05 and every existing
`results/p13/` file stay as they are.

**Rule (no free parameter).** The receiving node aggregates the valid peer bulletins with the protocol 13 rule
(`aggregate`, unchanged), then accepts per coordinate of the bulletin vector (`p13_poisoning.to_vec` layout):
- `sigma_mult_by_lead` and `sigma1_mult_by_lead`: `max(local, aggregate)`. Both scale the noise terms of
  the evidence upwards (`sigma_mult` the silent group's own spread in `sd_C`; `sigma1_mult` the spread of other
  unread meters in both `sd_O` and `sd_C`), so a larger value means a wider interval.
- `gap_acf1`: `max(local, aggregate)`. The gap variance `gap_sd^2 n (1 + r)/(1 - r)` increases with r on
  (-1, 1), so a larger value widens both `sd_O` and `sd_C`, like `sigma1_mult`.
- `rho_by_lead` and `rho1_by_lead`: never accepted from peers; the local value stays. They shift the expected
  group energy M (through `rho * dev`) and the residual R (through `rho1 * od`), and the signs of `dev` and
  `od` depend on the data at decision time, so no direction of rho is more cautious for every group.
  Consequence, stated in advance: RHO_UP and RHO_DOWN have no effect under the guard, and the benefit of honest
  rho sharing is lost (part of the f = 0 cost).
- A shared vector that fails `valid` is not accepted at all: the local vector stays.

**What the guard guarantees, and what it does not (stated before the run).** For any evidence, `sd_O` and
`sd_C` under the accepted vector are never below their values under the local fit: a peer can only widen the
node's intervals. This is NOT a guarantee on verdicts. Under the Student-t likelihood ratio of `detect.score`,
when `sd_C` is much larger than `sd_O` and R is near 0, a wider `sd_C` lowers the COMMS likelihood and can turn
UNCERTAIN into OUTAGE. Found on synthetic values while designing the test (random M, `sd_O`, group spread and
widening factor; about 6 % of random draws had at least one R that turned into OUTAGE); no project data was used.
So the guarded false-outage numbers are measured, not implied.

**Cells rescored.** Every protocol 13 cell, from the same stored evidence: the attack-free case f = 0 for each
rule (the honest-peer cost); NARROW, WIDEN, RHO_UP, RHO_DOWN and NOISE at f = 1, 2, 3; rules mean, median,
trim; seeds 931-939 (same attacker choice and NOISE draws, `peer_set`); and the `local` reference. Each cell is
scored twice in one run: unguarded (protocol 13 as registered) and guarded (`accept(local, aggregate)`). Flips
are counted against the UNGUARDED `clean_mean` verdicts, as in protocol 13, so the guarded numbers are directly
comparable with P13-01 to P13-05 and the guard's change of honest decisions shows as a flip rate at f = 0.

**Measures** (protocol 13's own; no new measure): fault-free harmful flip rate; fault-free outage verdicts per
meter-day with Wilson interval; flip rate; coverage of the nominal 90 % interval of z; CP5 wrong-flip rate;
CP5 decided-to-UNCERTAIN rate (reported separately). Per (attack, f, rule, guarded or not): mean, minimum and
maximum over seeds 931-939. Broken as in addendum A, on the seed mean.

**Endpoint H13B (development-only).** With the guard, no cell with f in {1, 2, 3} is broken for any attack and
any rule, including NARROW at f = 3 (where every unguarded rule broke, P13-04). The cost is reported beside it,
not inside the pass/fail: for every (attack, f, rule) and for f = 0, the guarded minus unguarded difference of
fault-free outage verdicts per meter-day, fault-free harmful flip rate, CP5 wrong-flip rate and CP5
decided-to-UNCERTAIN rate, and every cell the guard breaks that the unguarded rule did not. Where the guard
costs more than it saves (for example more abstention under WIDEN, or more outages at f = 0), that is reported
as measured. If H13B fails, it is reported and the rule is not changed.

**Data roles.** Development data only: the stored evidence of protocol 13 (`results/p13/evidence.npz`, read
with `load_cache`: semiurb5 fault-free year seed 1 and CP5 seeds 101-103 on semiurb5). No new simulation; no
confirmatory or held-out grid. Labels (`cp5_truth`) are read only in `metrics` (evaluation side), as in
protocol 13. Nothing is selected or tuned from the guarded numbers.

**Output.** `python -m shahid.p13_poisoning tighten` writes `results/p13/tighten.json` (stamped,
deterministic; no wall-clock field). The `build`, `evaluate` and default commands, their functions and their
files are unchanged. Compute: two rescorings of the stored evidence, expected under a few minutes.
