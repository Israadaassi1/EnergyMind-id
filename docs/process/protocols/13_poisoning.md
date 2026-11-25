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
