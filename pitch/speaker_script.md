# Speaker script (SIMULATED; about 620 words, about 4:49 at 130 words a minute)

Three parts: Project (slides 1 to 4), Results (slides 5 to 8, with the live demo between 6 and 7), Impact (slides 9
and 10). One block per slide of [deck.md](deck.md), with the seconds it needs. The numbers spoken are the numbers on
the slides; each traces to `docs/CLAIMS_LEDGER.md`. The demo (3:00) is in [demo_script.md](demo_script.md) and is
not counted here. Say SIMULATED within the opening 20 seconds.

## Project

### Slide 1. Hook (about 22 s)

Thirty-eight meters go silent at once. Did those customers lose power, or only their data? A crew fixes one. A
technician fixes the other. SHAHID tells them apart, from energy and not from guesses. All of it is simulated. When the meters go quiet, the
transformer still talks.

### Slide 2. Why a wrong call hurts (about 26 s)

A wrong call costs either way. Call an outage when only data was lost, and a crew drives out for nothing. One visit
costs 34.96 to 105.1 dinars, our estimate. Call a data fault when power was lost, and customers wait in the dark.
That second error is the dangerous one. We count it on its own.

### Slide 3. The transformer is the witness (about 26 s)

A meter at the transformer still sees the energy of customers whose data stopped. It stops seeing the energy of
customers who lost power. If the unexplained energy is near zero, power was lost. If it is near what those customers
normally use, only the data was lost. Each case has a spread, fitted on fault-free days.

### Slide 4. Where the AI is (about 22 s)

The only AI here is a fitted statistical test. It decides only when the evidence is decisive. Otherwise it abstains,
and a person decides. We also trained classifiers, after freezing the method. Under the same limits they missed 0.089
to 0.250 of outages. Our test missed 0.036.

## Results

### Slide 5. Frozen v1 on four networks (about 33 s)

This is the frozen Phase 1 method, each run once. On a held-out urban network it decided 0.723 of events, called no
communication failure an outage, and missed 0.009. Pooled over four networks, it missed 2 of 391 outages and called none of 577
communication failures an outage. On two networks never used before, it called none an outage either. Beside every accuracy figure, we show the share decided. The rest goes to a person.

### Slide 6. We tested our own rule and fixed it (about 34 s)

Then we tested our own rule against itself. It closed real outages with no person in up to 1.8 percent of cases, and
in 24.1 percent with heavy unmetered load. So we added a guard and an 8 hour re-check. Now no real outage closes
automatically on any family we tested. That has a price. The guard sends 2 to 11 genuine communication failures per
family to a person. Now watch it work.

*Demo, 3:00, between slides 6 and 7.*

### Slide 7. Promise 1 not met (about 24 s)

We promised at most 1.93 items per transformer-day. We did not meet it. On the rural network the new policy gives
4.5505, the old table 9.7992. Only a policy that lets real outages close with no person gets below 1.93. We did not
ship it. We kept safety and missed our promise.

### Slide 8. Collective defense and poisoning (about 42 s)

Collective defense means sharing what transfers, not what is personal. Readings and meter identities stay local.
Sharing noise parameters gave a negligible gain: 0.96 shared, 0.978 local. We also poisoned the shared parameters. Two bad
sites out of six break the mean. The median holds to two. At three, we claim nothing. A guard that accepts only shared values that widen our intervals held at three, but we designed it after seeing the result, and it adds abstentions. Frozen thresholds did transfer: no communication failure was called an outage on new networks.

## Impact

### Slide 9. Limits and Tunisia (about 24 s)

We measured where it fails. Without a transformer meter, SHAHID has no witness and hands the silence to a person.
With hourly readings it is unsafe: an earlier study showed it, and its code is lost. Unmetered load that follows the load shape misses 0.122 at
five kilowatts. Our drift monitor failed its test. No operator has used the console.

### Slide 10. Cost and what we ask (about 36 s)

For a district of 149 substations, review costs 120486.23 dinars a year at minimum wage under the Phase 1 table, and
55951.44 under policy v1.2. These are estimates on simulated rates, not STEG prices. We ask STEG one question. Do your
substations have a meter on the low-voltage side of the transformer? That answer decides whether this works. When the
meters go quiet, the transformer still talks. Every number here traces to our claims ledger. Thank you.
