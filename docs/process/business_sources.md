# Business-case sources (T08), opened and quoted on 25 Nov 2026 unless stated

Rule: a value is in `configs/business.yaml` only if its page was opened in this task and the sentence is quoted
here. Searches are not sources. A page that returned an error is listed under "not usable".

## Opened and used

| Config key | Page | Quoted | Access |
|---|---|---|---|
| diesel_pump_price (2.21 TND/L) | Tunisie Numerique, 8 Jun 2026, https://www.tunisienumerique.com/prix-des-carburants-en-tunisie-ou-en-est-on-aujourdhui/ | "le gazole avoisine 2,21 dinars le litre" | 2026-11-25 |
| employer_social_charge_rate (0.1707) | AfriCarrieres employer charges guide, https://africarrieres.com/tunisie/fr/guide/employeur-entreprise/charges-employeur | "17,07 % du salaire brut pour le régime général des salariés non agricoles depuis le 1er janvier 2025" (the body text of the same page says 16.57%, with components summing to 17.57%; the page's verified table is used; private guide, not CNSS) | 2026-11-25 |
| operator_hourly_cost_mid, _high, engineer_day_rate | Tanitjobs, https://www.tanitjobs.com/emploi/salaire-tunisie/ | "Les candidats en ingénierie visent une médiane de l'ordre de 1 200 DT (la moitié entre 1 000 et 1 700 DT)"; "Ce sont des souhaits de candidats, pas des salaires versés"; data from 2024 to 28 Oct 2026; gross or net not stated | 2026-11-25 |
| eur_tnd_rate (3.3749) | Tuniscope, 2 Oct 2026, https://www.tuniscope.com/article/441523/business/economie/taux-de-change-en-tunisie-l-euro-a-3-3749-dinars-le-dollar-a-2-9775-dinars-351411 | euro 3,3749 dinars "Au 30 septembre"; the article does not name the central bank | 2026-11-25 |
| meter_reference_low_tnd (490.04) | Wattuneed, CHINT DTSU three-phase meter with CT, https://www.wattuneed.com/fr/compteurs-d-energie/27610-compteur-intelligent-chint-dtsu-triphase-avec-ct-compatible-deye-sofar-0768563820656.html | "145,20 €" TTC; "3 pinces fournies"; shipping to France 12,72 € | 2026-11-25 |
| hosting_monthly low (12.92) | OVHcloud Tunisia VPS, https://www.ovhcloud.com/fr-tn/vps/ | VPS-1, 2 vCores, 4 GB, 40 GB NVMe, "12,920 DT" HT per month (listed "à partir de") | 2026-11-25 |
| hosting_monthly high (80.5) | whtop.com listing of ATI, https://www.whtop.com/plans/ati.tn/157848 | "VPS OPTIMIZED", "TND 80.50/mo", excluding tax, one-year commitment, 4 vCores, 8 GB, 200 GB; page says the plan is discontinued | 2026-11-25 |
| Earlier rows (SMIG, selling price, Douz, etc.) | unchanged, see the config | accessed 2026-10-14 | |

## Tunisian cross-check of the meter reference (12 Dec 2026; not used by the model)

Opened and quoted on 12 Dec 2026. Both are three-phase meters with an RS485 Modbus port, sold for direct connection; no
current transformers are quoted, and neither is a STEG price. They fall on both sides of `meter_reference_low_tnd` (490.04 TND),
which the model keeps.

| Product | Page | Quoted |
|---|---|---|
| GQ12 | https://www.electroquip.tn/produit/compteur-triphase-gq12/ | "419,000 TTC" (dinars); "Port de communication RS485"; "Supporte un courant d'entrée direct pouvant atteindre 80 A" |
| EM357 | https://www.electroquip.tn/produit/compteur-denergie-triphase-em357/ | "577,900 TTC" (dinars); "Avec une mesure directe jusqu'à 100 A AC"; "communication Modbus/RTU via RS-485" |

Not usable: win.tn and dari-shop.tn listed other three-phase meters in search results, but their pages did not open.

## Derived values (arithmetic, no new source)

- Hours per month 173.33 = 40 x 52 / 12 (DESIGN CHOICE: the 40-hour regime named in the SMIG row).
- Middle rate 8.1 = 1200 / 173.33 x 1.1707 = 8.105. High rate 11.48 = 1700 / 173.33 x 1.1707.
- Engineer day rate [53.2, 90.5] = [1000, 1700] / 22 x 1.1707 (22 working days: DESIGN CHOICE).
- Install labour [106.4, 181.0] = 2 x 1 x [53.2, 90.5]. Truck roll: 2 x 4 h x rate + 60 km x 10 L / 100 km x 2.21 TND
  (fuel 13.26 TND); crew, hours, distance and consumption are DESIGN CHOICES, not observed.
- Pilot operators [3, 16]: 22.2 and 121.7 review hours per day (BUS-02) / 8 h, rounded up.
- Meter reference 145.20 x 3.3749 = 490.04.

## Not usable or not found (stay null or unadopted)

- Transformer monitor or CT-metering-grade unit price: no Tunisian price found. Franklin DTM-4 resellers: "Price
  Available Upon Request" (search result snippet only; the page returned HTTP 403 when opened). The draft's
  3,590 USD (specialized.net) could not be re-opened (HTTP 403) and is not adopted. Ask STEG.
- Installation price, operator training price: none found. A Tunisian training document (150 to 200 EUR per day)
  appeared in a search result; its page returned HTTP 410, so it is not used.
- Draft values not re-verified: Next Step IT 44.90 TND hosting (fetch failed), Tanitjobs "1,400-2,500 / 3,000-5,000
  TND" ranges (the page says nothing of the kind; it gives the engineering median and quartiles above).
  Paylab and WorldSalaries pages returned an empty page or HTTP 403 when opened.
- Pump price for diesel is "avoisine" (approximate). Official decree text was not opened.
- The US$250-500 truck-roll figure for US utilities is cited in the brief only; it was not opened here.
- "3.5 billion TND of unpaid bills", "6.06 billion TND receivables (La Presse, 25 Jul 2026)", and the World Bank
  SAIDI 137 to 128 and losses 18.4% to 15% targets: not verified in this pass (not opened). Do not use until a
  page is opened.

## Press and World Bank leads checked

- Tunisie Numerique, 25 Jun 2026, https://www.tunisienumerique.com/steg-les-impayees-des-clients-selevent-a-6-061-millions-de-dinars/
  (accessed 2026-11-25): receivables "ont avoisiné 6 061 millions de dinars", owed by customers, public and
  private institutions. No "3.5 billion TND owed by public bodies" was found. Not used in any doc.
- World Bank PAD3220, Tunisia Energy Sector Improvement Project (STEG), 2019,
  https://documents1.worldbank.org/curated/en/296941561687292260/pdf/Tunisia-Energy-Sector-Improvement-Project.pdf
  (opened 2026-11-25, text extracted): "losses have risen reaching 18 percent in 2017". No SAIDI number in the
  document; the "137 to 128 minutes, 18.4% to 15%" claim is not supported by it.
