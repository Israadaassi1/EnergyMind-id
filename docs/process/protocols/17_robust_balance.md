# Protocol 17: robust balance (research paper, post hoc, SIMULATED)

Written on 10 Dec 2026 after the development run on `1-LV-semiurb5--0-sw` (seed 201) and before any run on another
network. Code: `scripts/paper_robust_balance.py`. Frozen version 1, the policy and the console are not changed.

## Why
Version 1 has three measured weaknesses with one cause each: an outage that starts inside an interval leaves part of
its energy in the transformer reading; energy that follows the load (theft) and customers on the wrong transformer
leave a gap that is not constant, while version 1 models it as the last-day median.

## Candidate (fixed here)
"robust" = two changes to the evidence, nothing else:
1. **onset**: the interval in which the silence starts is left out of R and M.
2. **gap**: the unexplained energy is predicted like one more customer (same slot and its two neighbours over the 14
   history days, last deviation decayed with the single-customer persistence, single-customer spread).
No parameter is fitted for it and no threshold is re-selected (band 0.03, 4 degrees of freedom, version 1's values).

## Seen on development data
Limiting the residual to the range between the two predictions ("clamp") was also tried. It lowered coverage at
nominal conditions and raised false outages under theft, so it is dropped. All variants are in
`results/paper/robust_dev.json`.

## Test, one run per network
Networks: urban6, rural3, rural2, semiurb4. None was used to develop the candidate, but all four were used in earlier
evaluations of version 1, and the mid-interval and theft weaknesses of version 1 were already known on some of them.
This is therefore a test on networks not used for the design of the change, not a confirmatory test on untouched data.
Event seeds 951 and 952 (new). Scored weeks: 2 and 3 of every four (the noise fit uses 0 and 1).
Families: nominal; onsets 3, 6, 9 or 12 minutes into an interval; load-shaped unmetered energy 5 and 10 kW; 3 customers
missing from the map; 3 foreign customers (5 draws per seed each). Fault-free year: false outage verdicts.

## Rule
The change is **supported** if, pooled over the four networks, its missed-outage rate and its false-outage rate are at
most 0.05 in every family and its fault-free false-outage rate is at most 0.001 per meter-day. Otherwise it is **not
supported** and the failing family is named. Coverage is reported beside every rate, whatever the outcome.
