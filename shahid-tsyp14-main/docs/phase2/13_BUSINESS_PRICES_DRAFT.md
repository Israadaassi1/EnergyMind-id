# Sourced unit prices for the business case (feature F-09), draft

**Status.** Research draft, 17 November 2026. Nothing here has been written into
`configs/business.yaml`; the team decides which values to adopt, and then reruns
`python -m shahid.business_model`. Every price below is a public listing or a published salary range,
read on 17 November 2026, tagged ESTIMATE, with its source. None is a STEG procurement price. Money is
in Tunisian dinars (TND); the one USD price converts at the rate already stored in
`configs/business.yaml` (`bct_tnd_per_usd`, 3.0085 TND per USD, Central Bank of Tunisia, 8 October
2026). Arithmetic is shown so it can be checked.

**Why this matters.** The brief gives a bonus point for "Covering the business scope — budget,
solution implementation, production, continuous training, integration and deployment cost". Today
every unit cost in the business case is a blank formula, and the only price is the legal minimum wage
used as a floor (finding M-09 in [02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md)).

## 1. What was found, line by line

| Cost line (`configs/business.yaml` key) | Proposed value | Basis | Source | Confidence |
|---|---|---|---|---|
| LV energy meter at the transformer (`transformer_lv_meter_unit`) | **10800.5 TND** per substation, hardware only | One distribution-transformer monitor (Franklin DTM-4-VZ) listed at 3,590 USD; 3,590 × 3.0085 = 10,800.5 TND | retailer listing, https://www.specialized.net/test-equipment/power-grid-monitoring/transformer-monitors.html | low: one US retail list price, not a tender; likely an upper value |
| Monitor software subscription (new line, recurring) | **475.3 TND** per substation per year | 158 USD per year on the same listing; 158 × 3.0085 = 475.3 TND | same | low |
| Installation of the transformer meter (`transformer_lv_meter_install`) | **not found** | Market-report summaries quote 3,000 to 15,000 USD per transformer for installation and commissioning; methodology not visible, so not adopted | https://www.marketgrowthreports.com/market-reports/distribution-transformer-monitor-market-111808 | not usable |
| Engineer day rate (`engineer_day_rate`) | **63.6 to 113.6 TND** (junior) and **136.4 to 227.3 TND** (confirmed) per day | Published monthly ranges 1,400–2,500 TND (junior, 0–3 years) and 3,000–5,000 TND (confirmed, 5–8 years), divided by 22 working days (DESIGN CHOICE). Whether the ranges are gross or net is not stated; employer charges are not included | Tanitjobs, "Salaires en Tunisie 2026", https://www.tanitjobs.com/emploi/salaire-tunisie/ | medium: job-board survey, not a salary grid |
| Hosting (`hosting_monthly`) | **44.90 TND** per month (one virtual server in a Tunisian data centre: 4 virtual cores, 4 GB memory, 80 GB SSD) | Price list of a Tunisian host. A Tunisian data centre is preferred because interval readings are personal data under Organic Law 2004-63 ([../BUSINESS_CASE.md](../BUSINESS_CASE.md) Section 3). A cheaper foreign option: OVHcloud VPS-2 at 28.70 TND per month excluding VAT | Next Step IT, https://hosting-nextstep.com/store/vps-cloud-linux ; comparison, https://solutions.khaledxab.com/guides/vps-tunisie-dinars/ | medium: public price lists; tax basis differs between them |
| Storage (`storage_per_gb_month`) | **not needed as a separate line** | The measured volume is 107.46 MB of readings per 1000 meter-years (BUS-05), far inside the 80 GB disk of the server above | — | — |
| Operator training (`operator_training_per_person`) | **not found** | No public price for a short operator course in Tunisia was found | — | — |
| Integration effort (`integration_person_days`) | **not a price; team estimate needed** | Example only: 60 person-days at the confirmed rate would cost 60 × 136.4 = 8,184 to 60 × 227.3 = 13,638 TND. The 60 days is an ASSUMPTION for illustration and must be replaced by the team's own estimate or left as a formula | — | — |

## 2. Prices that were considered and rejected

- **Tunisian retail three-phase meters (343 to 1,011 TND).** Listings exist (for example a Makel
  three-phase 100 A meter at 457.24 TND, https://www.win.tn/makel-compteur-electronique-triphase-100a-717391),
  but they connect directly, up to about 100 A. A transformer of 250 to 630 kVA at 400 V carries
  several hundred amperes per phase, so the meter must work through current transformers and have a
  communication module. No Tunisian price for that combination was found.
- **Hobby current sensors (32 to 52 TND).** Split-core sensors and modules sold for electronics
  projects (https://souilah-electronique.tn/158-electricite) are not metering grade. They would suit
  the low-voltage DC bench (F-12), not a substation.
- **STEG's customer fees for a technician visit.** STEG's site lists travel fees charged to customers
  (6 or 10 TND before tax, depending on the bill, https://www.steg.com.tn/fr/faq/faq_fr.php?id=43&cat=FACTURE&ind=0).
  These are tariffs charged to customers, not STEG's cost of a crew visit, so they cannot price an
  avoided truck roll.

## 3. What the found prices give for the example district

The district is the Douz-sized example already in the business case: 149 substations. The share of
substations without an LV meter is unknown (`share_substations_without_lv_meter`, the first question
to STEG), so the one-off line is shown at three shares.

| One-off: transformer meters, hardware only | Share without a meter: 10% | 50% | 100% |
|---|---|---|---|
| Substations to equip (149 × share, rounded up) | 15 | 75 | 149 |
| Hardware at 10,800.5 TND each | 162,007.5 | 810,037.5 | 1,609,274.5 |
| Software at 475.3 TND each per year | 7,129.5 | 35,647.5 | 70,819.7 |

Installation is not included in either line (not found).

| Recurring, per district-year | Value | Basis |
|---|---|---|
| Hosting | 538.8 TND | 44.90 × 12 |
| Operator review time under the escalating gate, at least | 51046.66 TND | BUS-06: 5 minutes per item at the legal minimum wage, a floor |
| Operator review time under the registered table, at least | 120486.23 TND | BUS-06, same basis |

**Reading.** Even with the most expensive meter price found, the recurring cost is dominated by
operator time, and the gate cuts that line by more than half (BUS-06). The meter is the largest
one-off item, and whether it is needed at all depends on STEG's answer to question 1 of
[09_STEG_LETTER.md](09_STEG_LETTER.md).

## 4. The benefit side stays a formula, and the report should say why

An avoided truck roll per correctly identified communication failure needs two numbers nobody has
published: how often communication failures happen per transformer-year (A-PREVALENCE: the
simulation uses an artificial mix) and what a crew visit costs STEG. The honest form is:

    avoided crew visits per transformer-year = communication failures per transformer-year
                                               × share correctly identified (0.54 to 0.75, CP12-T5)

priced at STEG's internal cost of one visit. Both inputs go into the STEG letter if the team wants a
benefit number before the pitch.

## 5. Checks done on this draft

- 3,590 × 3.0085 = 10,800.515; 158 × 3.0085 = 475.343; 44.90 × 12 = 538.8.
- 15 × 10,800.5 = 162,007.5; 75 × 10,800.5 = 810,037.5; 149 × 10,800.5 = 1,609,274.5.
- 15 × 475.3 = 7,129.5; 75 × 475.3 = 35,647.5; 149 × 475.3 = 70,819.7.
- 1,400 / 22 = 63.6; 2,500 / 22 = 113.6; 3,000 / 22 = 136.4; 5,000 / 22 = 227.3.
- Operator floors copied from ledger row BUS-06 without change.
