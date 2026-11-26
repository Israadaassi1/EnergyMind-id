# Speaker script

Thirty-eight meters go silent at the same moment. Did those customers lose power, or only their data? A crew can fix the first. A technician fixes the second. SHAHID tells them apart, from energy and not from guesses. Everything you will see today is simulated on public SimBench networks. When the meters go quiet, the transformer still talks.

---

A wrong call is expensive both ways. Call an outage when only data was lost, and a crew drives out for nothing. One visit costs 34.96 to 105.1 dinars, our estimate. Call it a data fault when power was lost, and customers wait in the dark. That second error is the dangerous one, so we count it on its own. Both errors matter, and we measure both.

---

Here is the idea. A meter at the transformer still sees the energy of customers whose data stopped. It stops seeing the energy of customers who lost power. If the unexplained energy is near zero, power was lost. If it is near what those customers normally use, only the data was lost. Each case has a spread, fitted on fault-free days.

---

The only AI here is that fitted statistical test. It is no black box. It decides when the evidence is decisive, and otherwise it abstains and hands the case to a person. We also trained classifiers, after the method was frozen. Under the same limits they missed 0.089 to 0.250 of outages. Our test missed 0.036.

---

Now the results of the frozen Phase 1 method, each run once. On a held-out urban network it decided 0.723 of events, with no false outage verdicts and 0.009 missed. Pooled over four networks, it missed 2 of 391 outages and made no false outage in 577. On two networks never used before, it decided 0.6705 and 0.5265, with no false outages and at most 0.0093 missed. The rest goes to a person. All simulated.

---

Then we tested our own rule against itself. The automatic closure rule closed real outages without a person in up to 1.8 percent of cases, and in 24.1 percent with heavy unmetered load. So we added a guard and an 8 hour re-check. With them, real outages closed automatically fell to zero on every simulated family we tested. That has a price. The guard sends 2 to 11 genuine communication failures per family to a person. A misrouted outage waits a median 8 hours. Now watch it work.

---

We promised that operators would see at most 1.93 items per transformer day. We did not meet it. On the rural network the new policy gives 4.3033, the old table 9.7992. Only a policy that lets real outages close with no person goes below 1.93, and we did not ship it. We kept safety and missed our promise. We report that plainly.

---

Collective defense means sharing what transfers, not what is personal. Readings and meter identities stay local. Sharing noise parameters bought nothing: 0.96 shared against 0.978 local. What did transfer is the frozen thresholds, which kept false outages at zero on new networks. We also poisoned the shared parameters. Two bad sites out of six break the mean and the trimmed mean. The median holds to two. At three, every rule breaks, and we claim nothing there.

---

We measured where it fails. Without a transformer meter, every method of this kind answers unsupported for 0.997 of cases. With hourly readings, 0.245 of outages are missed, against 0.006 at quarter-hour readings. Unmetered load that follows the load shape misses 0.122 at five kilowatts. Our drift monitor failed its test. And no operator has used the console.

---

For a district of 149 substations, reviewing every item costs 120486.23 dinars a year at minimum wage under the Phase 1 table, and 52911.14 under policy v1.2. These are estimates on simulated rates, not STEG prices. We ask STEG one question. Do your substations have a meter on the low-voltage side of the transformer? That answer decides whether this works. Every number here traces to our claims ledger. When the meters go quiet, the transformer still talks. Thank you.
