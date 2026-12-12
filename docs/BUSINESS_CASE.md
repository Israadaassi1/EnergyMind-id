# Business case: deploying SHAHID in one STEG district

**Status.** Every figure here is a FACT with a public source (`configs/business.yaml`, sources quoted with
access dates in `docs/process/business_sources.md`), a ledger value from SIMULATED evaluations, an ESTIMATE or
ASSUMPTION derived from them (ledger BUS-01 to BUS-05 and BIZ-01 to BIZ-12), or a formula where a price has no
public source. No cost price was invented, and none is a STEG procurement price; our own selling price (§8) is a proposal. Two prices were not found: the
transformer meter unit and the operator course fee. They stay unknown: ask STEG (the deployment line and the budget use the hardware floor and operator time, as lower bounds). All money is in Tunisian dinars
(TND). Regenerate with `python -m shahid.business_model`.

**The main result.** In this simulation, compute and storage cost very little. The cost is operator
time. Under the version 1 escalation table, the review load of a district of 149 substations is
121.7 hours per day at 5 minutes per item (BUS-02), which costs 120486.23 TND per
district-year at the legal minimum wage, 359726.68 TND at the middle labour rate and 509834.86 TND at the
high rate (BIZ-01). The first figure (BUS-06) is a floor: it prices each hour at the legal minimum wage of
2.713 TND (Decree No. 67 of 2026, 40-hour regime), without employer charges or the qualification a
grid operator needs. The middle rate is 8.1 TND per hour and the high rate 11.48 TND per hour, both derived
from a job-board survey of candidate salary expectations plus employer charges (an ESTIMATE, not a salary grid).
Policy v1.2, now wired into the console (protocol 11), sends 4.5505 items per transformer-day to a person on
rural2 instead of 9.7992 (P11-09), with no real outage closed automatically (P11-12). That costs 55951.44 TND
per district-year at the legal minimum wage, 167049.99 TND at the middle rate and 236757.27 TND at the high
rate (BIZ-07). It does not reach the Phase 1 target of 1.93 items per transformer-day. STEG's real data-loss
level decides the rest of the budget.

## 1. Prerequisites

| Prerequisite | Why | Status |
|---|---|---|
| LV energy meter at each transformer, read every 15 min | Without it the method cannot decide: every energy-balance method answers UNSUPPORTED for 0.997 of episodes (TN-H2) | **Required.** A costed hardware line wherever absent; the share of substations without one is unknown (first question to STEG) |
| Head-end export of customer readings with arrival times | The detector needs readings and when they arrived (`docs/data_contract.md`) | adapter to build (integration) |
| Quarter-hour customer readings | Hourly readings are outside the measured envelope: missed-outage rate 0.264 (P17-07) | to confirm with STEG |
| Zone and topology register | Which customers a line opening isolates (`context/zones`) | from GIS |
| Concentrator mapping | Which meters share a concentrator (`context/meters`) | from the AMI head-end |

## 2. Implementation: one agency-sized pilot district

- **Size.** One district the size of the STEG Douz agency: about 24,400 customers, 149 transformer
  substations, 639 km of LV lines, 17 staff (Managers, 15 July 2026). The per-transformer rates
  below come from simulated grids of 99 and 41 customers and are an ESTIMATE for such a district.
- **Phase A, retrospective replay (no operator).** Run the frozen detector on 90 days of the district's
  historical data. Fit `detect.fit` per transformer on fault-free periods, then compare verdicts
  with the district's outage and AMI-ticket records.
- **Phase B, shadow operation.** Verdicts go to a review queue; no action depends on them.
- **Go/no-go criteria,** taken from the safety limits frozen in Phase 1 (`results/detector_params.json`
  stamp): missed-outage rate at most 0.05; false-outage rate at most 0.05; fault-free false outages at
  most 0.001 per meter-day. Coverage and human items per transformer-day are reported, not
  thresholded: their acceptable level is a STEG decision, taken before the pilot.

## 3. Production

- **Operations.** One process per district; a whole simulated year of one transformer is scored in
  13.36 s on one laptop process (BUS-04). Compute is not a cost driver.
- **Monitoring.** Daily: share of transformers with a current fit, human items per transformer-day,
  fault-free false outages per meter-day (the drift KPI, §4).
- **Audit-log retention.** Decision and operator logs are append-only and hash-chained; one entry is
  about 2688 bytes (BUS-05; decision-log format 2). The retention period is a legal decision for STEG. The
  log's head anchor is not signed yet and sits beside the log, so a deployment keeps it in a separate,
  access-controlled store or signs it ([LIMITATIONS.md](LIMITATIONS.md) item 37).
- **Role separation.** The detector annotates data and opens tickets only. Crew dispatch and customer
  contact always need a person (`configs/escalation.yaml`). Whoever maintains thresholds is not the
  person approving verdicts.
- **Data protection.** Interval consumption is personal data. Organic Law 2004-63 applies. A draft
  organic law of 132 articles was heard in parliament on 17 February 2026 and names data
  processing by artificial intelligence (Business News, 18 February 2026). Readings stay inside STEG;
  only fitted, dimensionless parameters may leave a site (`docs/EXTENDED_REPORT.md`, collective defence).

## 4. Continuous training (recalibration)

- **What is trained.** No labelled data is needed. `detect.fit` estimates noise and persistence
  parameters from each transformer's own fault-free readings. The decision thresholds stay frozen.
- **When.** Every 90 days (DESIGN CHOICE) and after every topology change of the feeder.
- **Drift KPI.** The fault-free false-outage rate per meter-day. A rise above the go/no-go limit
  triggers a refit and a review.
- **What it cannot fix.** Load-shaped unmetered energy breaks the balance assumption (TN-H4); a
  refit does not repair it.

## 5. Integration

| Interface | Direction | Content |
|---|---|---|
| AMI head-end | in | customer readings with arrival times, concentrator mapping |
| Transformer LV meter | in | 15-min energy series |
| GIS | in | line and zone register |
| Outage management or ticketing | out | outage alerts for approval, communication tickets, abstentions with evidence |
| Audit store | out | hash-chained decision and operator logs, with the head anchor kept apart or signed |

## 6. Deployment cost

**The six cost labels of the brief, one table (TND, ESTIMATE; no number here is a STEG price).** A range is a low
and a high case, never one invented number. "Ask STEG" marks a price that no public source gives.

| Label | What it covers | Amount, low to high, with its formula |
|---|---|---|
| Budget | first year: solution implementation + deployment + production + continuous training | 113214.56 to 353822.55 TND (BIZ-12); without operator review time 91075.87 to 117065.28. The high figure is **not an upper bound**: meters are at their hardware floor and course fees are unknown |
| Solution implementation | integration work plus the historical replay (Phase A), once | 1862.0 to 9502.5 TND (BIZ-08): integration + replay person-days × engineer day rate |
| Production | hosting + storage + operator review time of policy v1.2, per year | 22293.73 to 237723.27 TND (BIZ-11): 12 × hosting monthly (155.04 to 966.0, BIZ-04) + storage (included) + review time 22138.69 to 236757.27 (BIZ-07: semiurb4 at the legal minimum to rural2 at the high rate, 5 min per item) |
| Continuous training | recalibration review and operator refresher, per year | 124.16 to 2203.5 TND (BIZ-09): (365 / 90) × review person-days × engineer day rate + operators × refresher hours × operator hourly cost (operator time only, no course fee) |
| Integration | head-end, ticketing and GIS adapters, once | 1596.0 to 8145.0 TND (BIZ-05): an ASSUMPTION of person-days × a day rate of 53.2 to 90.5 TND |
| Deployment cost | transformer LV meters with installation, and operator training time, once | **lower bound** 88934.67 to 104393.28 TND (BIZ-10): 149 × (meter hardware floor 490.04 + installation labour 106.4 to 181.0) + operators × initial training hours × operator hourly cost (operator time only, no course fee). It assumes every substation lacks a meter (share 1); with share 0 the meter part is 0 |

**How the ranges are built.** Labour costs use the legal minimum wage (2.713 TND per hour) for the low case and
the high rate (11.48) for the high case; the engineer day rate is 53.2 to 90.5 TND (BIZ-01, BIZ-05). New
ASSUMPTIONS, each in `configs/business.yaml` with its reason and no source: 0.5 to 2 person-days per
recalibration cycle; 2 to 8 refresher hours per operator-year; 8 to 24 initial training hours per operator;
5 to 15 replay person-days; 3 to 16 operators (BUS-02). Only the meter hardware floor (BIZ-06) is a priced
quantity; the real meter price, the course fees and the share of substations without a meter are unknown (ask
STEG), so the deployment line and the budget are **lower bounds** on those parts. Every figure is an ESTIMATE
on SIMULATED rates; none is a STEG price.

The meter unit price has no public source. The only reference found is a retail CT-connected meter at
490.04 TND (BIZ-06): a floor for the hardware, not a cost line. Two three-phase meters with a data port sold in Tunisia
cost 419 and 577.9 TND (`docs/process/business_sources.md`, opened 12 Dec 2026), on both sides of that reference; none of the three
includes current transformers. The share of substations without a meter is
unknown, so no one-off meter total is given.

**Recurring per year (TND).**

| Line | Amount | Size, from the simulation |
|---|---|---|
| **Operator review time (main cost)** | 120486.23 TND per district-year under v1 at 5 min per item at the legal minimum wage, 359726.68 at the middle rate, 509834.86 at the high rate (BUS-06, BIZ-01); under policy v1.2 55951.44, 167049.99 and 236757.27 (BIZ-07); hours × operator hourly cost | 44410.7 hours at 5 min per item under v1 (BUS-02) |
| Hosting | 155.04 to 966.0 TND per year, excluding VAT (BIZ-04) | one process; 13.32 s of compute per transformer-year (BUS-04) |
| Storage | included in the hosting plan | 107.46 MB of readings per 1000 meter-years (BUS-05) |
| Recalibration review | part of the 124.16 to 2203.5 TND per year of BIZ-09: (365 / 90) × review person-days × day rate | — |
| Refresher training | part of the 124.16 to 2203.5 TND per year of BIZ-09: operators × refresher hours × operator hourly cost, operator time only (BIZ-09) | — |

**Operator review cost per district-year at three labour rates** (5 min per item, 1% random data loss, 149
substations; BIZ-01, BIZ-02, BIZ-07). The legal minimum is a floor; the middle and high rates are ESTIMATES.
Policy v1.2 is the wired policy; the two gates are study code (P2C-04).

| Policy | Legal minimum | Middle rate | High rate |
|---|---|---|---|
| Version 1, rural2 rates | 120486.23 | 359726.68 | 509834.86 |
| **Policy v1.2 (wired), rural2 rates** | 55951.44 | 167049.99 | 236757.27 |
| Gate that escalates (study code), rural2 rates | 51046.66 | 152406.16 | 216002.81 |
| Gate that closes (study code), rural2 rates | 134.38 | 401.2 | 568.62 |
| Version 1, semiurb4 rates | 49518.11 | 147842.5 | 209534.81 |
| **Policy v1.2 (wired), semiurb4 rates** | 22138.69 | 66097.84 | 93679.4 |
| Gate that escalates (study code), semiurb4 rates | 21970.72 | 65596.33 | 92968.63 |

**Operator review time by policy** (hours per day, district of 149 substations, 1% random data loss;
BUS-02):

| Policy | 2 min per item | 5 min per item | 10 min per item |
|---|---|---|---|
| Version 1, rural2 rates | 48.7 | 121.7 | 243.3 |
| Gate that escalates, rural2 rates | 20.6 | 51.5 | 103.1 |
| Gate that closes, rural2 rates | 0.1 | 0.1 | 0.3 |
| Version 1, semiurb4 rates | 20.0 | 50.0 | 100.0 |
| Gate that escalates, semiurb4 rates | 8.9 | 22.2 | 44.4 |

**Operator review cost by policy, lower bound** (at least … TND per district-year; same district,
BUS-06 and BUS-07). Each hour is priced at the legal minimum wage of 2.713 TND, which excludes employer
charges and the qualification of a grid operator, so every figure is a floor, not an estimate of the
real cost.

| Policy | 2 min per item | 5 min per item | 10 min per item |
|---|---|---|---|
| Version 1, rural2 rates | at least 48194.49 | at least 120486.23 | at least 240972.47 |
| Gate that escalates, rural2 rates | at least 20418.66 | at least 51046.66 | at least 102093.31 |
| Gate that closes, rural2 rates | at least 53.75 | at least 134.38 | at least 268.76 |
| Version 1, semiurb4 rates | at least 19807.24 | at least 49518.11 | at least 99036.22 |
| Gate that escalates, semiurb4 rates | at least 8788.29 | at least 21970.72 | at least 43941.45 |

The gate that closes is cheapest, but it lost 16 of 350 whole-feeder outages with no verdict on
development data (P2D-02). The gate that escalates lost none. Neither study gate is wired; the wired policy
v1.2 escalates small silences the same way and adds the "evidence fits neither cause" guard and the 8-hour
re-check, at a review cost close to the escalating gate's (BIZ-07). At 10% random data loss the load rises several-fold (`results/business/business.json`),
so STEG's real data-loss level decides the budget.

## 7. Value

- **Crew time.** Every communication failure that SHAHID calls correctly is a truck roll that is not
  sent. One visit by two technicians costs about 34.96, 78.06 or 105.1 TND at the three labour rates (BIZ-03).
  That is labour for 4 hours each plus 13.26 TND of diesel for 60 km at 10 L per 100 km and 2.21 TND per
  litre; crew, hours and distance are design choices, not observed. Either gate also avoids 14.46 false outage verdicts per transformer-year on rural2 and 9.973
  on semiurb4 (BUS-03).
- **Service quality.** Outages are confirmed from the transformer side with a median latency of
  2 intervals after the meters go silent (C7-01), with evidence attached for the operator.
- **What does not apply.** Lost-sales arguments do not apply: STEG sold electricity at 290.7 millimes
  per kWh in 2025 against an average production cost of 456.3 millimes (Managers, 29 June 2026), so
  restoring supply sooner does not recover margin. SHAHID does not address theft or non-technical
  losses; the reported network losses of 19.7% are outside its scope.

- **Break-even.** SHAHID is charged with all its review time (policy v1.2, 5 min per item) and credited only with crew
  visits avoided (BIZ-03). The review pays for itself at 4.25 to 5.98 avoided visits per substation and year on semiurb4
  rates and at 10.74 to 15.12 on rural2 rates (BIZ-07 divided by BIZ-03 and 149 substations, at the three labour rates). At
  2 min per item the range is 1.7 to 6.05. The one-off meter cost comes on top. How many needless visits STEG makes today is unknown, so no positive return is claimed.
- **Cost per customer.** For 24,400 customers, the first year costs 4.64 to 14.5 TND per customer (BIZ-12) and each later year
  0.92 to 9.83 TND (BIZ-09 plus BIZ-11).
- **Against version 1.** On rural2 rates policy v1.2 costs 64534.79 TND a year less than version 1 at the legal minimum wage, and
  273077.59 TND less at the high rate (BIZ-01 minus BIZ-07).

## 8. Who pays, the alternatives and the pilot

- **Customer.** First customer STEG; users: the district operator and the field crew. Households pay nothing.
- **Model: a subscription (a PROPOSAL; no contact with STEG).** A managed service: a setup fee of 10000 TND per district (our
  cost: 1862.0 to 9502.5, BIZ-08) and 10 TND per substation and month, 17880 TND per district and year. It covers hosting,
  recalibration every 90 days, updates, the decision log and support. The code stays open (MIT), so the utility is not locked in;
  it pays for the service. The price does not depend on the number of alerts. The setup fee covers the replay and shadow steps;
  the subscription starts with the assisted step. STEG pays for its meters and its operators itself.
- **Our side.** Direct cost per district and year at most 966.0 (hosting, BIZ-04) plus 2203.5 (recalibration, BIZ-09), which leaves
  14710.5 TND. Two engineers cost 39820 TND a year (an ASSUMPTION: 220 days each at 90.5 TND), so the service covers its
  team from the third district (39820 / 14710.5 = 2.71). About 190 districts would be about 3.4 million TND a year: a market size, not a forecast.
- **STEG's side at this price.** First year, every meter missing: 138953.36 to 369030.55 TND (BIZ-07 plus BIZ-10 plus 27880), 5.69
  to 15.12 TND per customer; later years 1.64 to 10.44 TND per customer, of which the subscription is 0.73. With the subscription
  the break-even moves to 7.12 to 7.68 avoided visits per substation and year on semiurb4 rates and 14.17 to 16.26 on rural2 rates;
  the subscription alone equals 1.14 to 3.43 visits. The review time weighs more than the price.
- **Alternatives.** Sending a crew each time costs one visit even when only data was lost. A last-gasp message or a ping is more direct when
  meters and link support it, and is silent when the link has failed. A trained classifier needs labelled outages
  and missed more of them under the same limits (CLF-02).
- **Pilot with exits.** (1) Replay: Phase A above, on substations that already have a meter; go on only inside the frozen limits. (2) Shadow:
  Phase B; go on only if STEG accepts the review load. (3) Assisted: operators use the verdicts and a person approves every
  dispatch; go on only if avoided visits reach the break-even. (4) Extend to the next district under the same gates.
- **What could sink it.** The plan depends on one buyer first. The review load on rural2 rates is 56.5 hours a day, about seven eight-hour shifts every day in a district with 17 staff
  (`results/business/business.json`, `workload_v1_2`): too much, so the one- and two-meter silences come first. The share of substations without a meter sets most of the one-off cost. A higher data-loss level raises the load several-fold.
- **Scale.** Calibration needs no labelled outage, and the adapters are built once. STEG has about 4.7 million subscribers (La Presse, 18
  February 2025; `configs/business.yaml`), the equivalent of about 190 districts of this size.

## 9. To verify with STEG before deployment

1. Which substations have an LV energy meter, its interval, and how fast its data arrive (TN-H1, TN-H2).
2. The customer reading interval and delivery cadence (P17-07, TN-H3).
3. The communication technology and whether meters store and forward readings after a link failure.
4. The real random data-loss level (it drives operator load, §6).
5. Real outage and communication-failure durations (they set the re-check timeout, CP12-T2b).
6. The loaded operator hourly cost (the middle and high rates here come from a job-board survey of candidate expectations, and the minimum wage is only a floor), STEG's procurement prices for meters, installation and operator training (none was found), the integration effort, and hosting rules.
7. The acceptable operator load and the audit-log retention period.
