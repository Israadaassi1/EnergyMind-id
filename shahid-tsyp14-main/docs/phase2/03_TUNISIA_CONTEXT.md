# Tunisian realism: how far the simulation is from STEG's distribution reality, and what to do about it

**Status.** Audit of 14 November 2026. Web sources were read on that date; each factual claim about
Tunisia or STEG carries its source. Where nothing could be verified the row says UNKNOWN. Nothing here
is STEG data obtained by the team. Numbers from our own results carry a ledger identifier
([../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md)). The repository's own evidence review
([../tunisia/TUNISIA_EVIDENCE_REVIEW.md](../tunisia/TUNISIA_EVIDENCE_REVIEW.md), 10 October 2026) is
the baseline; this file records what changed since and what it missed.

## 1. Verdict in one paragraph

The physics of the method (an energy balance at one MV/LV transformer) does not depend on the country.
Four things do, and all four are currently unknown or unfavourable for Tunisia: (1) whether an
LV-side energy meter exists at the substation and reports at the customer-meter interval (no public
evidence, unchanged since October); (2) the customer-meter reporting interval and delivery cadence
(no public figure); (3) non-technical losses, which press reports put at about 7% of production
nationally, the same order as the load-shaped unmetered energy at which the frozen method breaks its
missed-outage limit (between 2 and 3 kW on a transformer averaging about 43.8 kW, that is 5 to 7% of
mean transformer energy, [../process/AUDIT.md](../process/AUDIT.md) Section 10 and C6 cells); (4)
small substations (about 53 LV customers on the national average, inferred from STEG's 2020 report),
half the size of the grids every result was produced on. Items (3) and (4) can be addressed in
simulation before the deadline. Items (1) and (2) can only be answered by STEG, and the pitch must
say so.

## 2. What is verified, what changed since the October review

### 2.1 Smart-meter (AMI) rollout

| Fact | Status | Source |
|---|---|---|
| Programme phase 1: AMI for LV and MV electricity and LP gas, with a dedicated information system (SI-AMI); phase 2 to 2030 adds national rollout and "SCADA DMS" | CONFIRMED (primary) | STEG, "Programme Smart Grid", https://www.steg.com.tn/fr/page/programme-smart-grid |
| About 80,000 LV smart meters installed by end of March 2026 in the pilot zones (Sfax, Kerkennah, Sousse, Béja; one source adds Kram and another Tunis-Est); target 450,000 electricity and 100,000 gas meters by end of 2026; about 5 million by 2035 if budgets allow | CONFIRMED (secondary, STEG chief executive quoted) | Managers, 31 March 2026, https://managers.tn/2026/03/31/le-compteur-intelligent-de-la-steg-ce-que-change-pour-les-tunisiens/ ; Tunisie Tribune, 31 March 2026, https://www.tunisie-tribune.com/2026/03/31/steg-450-mille-compteurs-electriques-intelligents-et-100-mille-compteurs-de-gaz-dici-fin-2026/ ; Tunisie Numérique, https://www.tunisienumerique.com/steg-pres-de-80-mille-compteurs-intelligents-basse-tension-installes-a-fin-mars-2026/ |
| A second count: more than 86,000 operational meters in March 2026, total target 500,000 (340,000 LV electricity, 140,000 gas, more than 24,000 large consumers) | CONFIRMED (secondary); conflicts with the row above | La Presse, 25 April 2026, https://www.lapresse.tn/2026/04/25/steg-500-000-compteurs-intelligents-seront-installes-dici-la-fin-de-lannee/ |
| No published count after March 2026 was found (a July 2026 article repeats the March figures) | UNKNOWN (searched) | Webdo, July 2026, https://www.webdo.tn/fr/actualite/national/reseau-electrique-les-compteurs-intelligents-une-reponse-aux-coupures-de-courant/401910/ |
| Vendors: Sagemcom (meters), Siemens Advanta (meter data management), efluid (customer system), SIA Partners (owner's assistance), SIAME (Tunisian partner); AFD loan of 120 million euros | CONFIRMED (primary for AFD; vendor case study for Siemens) | AFD, https://www.afd.fr/fr/actualites/communique-de-presse/compteurs-electriques-intelligents-tunisie ; French Treasury, 28 February 2025, https://www.tresor.economie.gouv.fr/Articles/2025/02/28/projet-smart-grid-de-la-steg-finance-par-l-afd-succes-de-la-phase-experimentale-et-lancement-de-la-mise-en-production |
| Stated purposes include "détection à distance des pannes et anomalies" (remote detection of faults and anomalies) | CONFIRMED (secondary) | Business News, 1 April 2026, https://businessnews.com.tn/2026/04/01/smart-grid-la-steg-deploie-des-compteurs-intelligents-pour-plus-defficacite-de-transparence-et-des-factures-reelles/1394594/ |

**Still UNKNOWN after a second search (14 November 2026):** the communication technology (PLC or
radio), whether data concentrators sit in MV/LV substations, the recording interval of the load curve,
the collection cadence (near real time, several times a day, or daily), last-gasp capability, and
the head-end's latency. "En temps réel" appears only in press wording. A 2019 statement relayed by an
advocacy site mentioned data sent three times a day; it is old and unverified and must not be used.
These are exactly the unknowns U1, U2 and U4 of the October review. Nothing public resolves them.

### 2.2 Transformer-level (MV/LV substation) metering

| Fact | Status | Source |
|---|---|---|
| No STEG or AFD source mentions an energy meter at the LV side of MV/LV substations, a "compteur de bilan" or substation supervision in phase 1 | UNKNOWN (searched twice, October and November 2026) | STEG programme page as above |
| "SCADA DMS" is listed for phase 2 (to 2030), which concerns MV supervision, not LV energy metering | CONFIRMED (primary) | STEG programme page |
| A US-funded pilot in Moknine commissioned on 27 March 2026 deploys fault location, isolation and service restoration (FLISR) on the distribution network with a private LTE network; partners E3 International, Schweitzer Engineering Laboratories, G&W Electric; 15 million dinars in total, 5 million commissioned | CONFIRMED (primary, US Embassy; secondary, press) | US Embassy in Tunisia, https://tn.usembassy.gov/the-united-states-of-america-and-the-republic-of-tunisia-celebrate-the-commissioning-of-innovative-u-s-technological-solutions-within-the-electricity-distribution-network-in-moknine/ ; L'Économiste Maghrébin, 27 March 2026, https://www.leconomistemaghrebin.com/2026/03/27/tunisie-etats-unis-mise-en-service-reussie-de-solutions-smart-grid-innovantes-a-moknine/ |

**Consequence.** The method's essential input is still not evidenced anywhere in Tunisia. The Moknine
pilot is MV automation, not LV substation metering; it does not change the verdict of TN-H2 (without a
transformer series every energy-balance method answers UNSUPPORTED for 0.997 of episodes). It does
show that STEG is willing to pilot foreign distribution-automation technology in one delegation, which
is the right framing for a SHAHID pilot proposal.

### 2.3 Network structure

| Fact | Status | Source |
|---|---|---|
| 2020: 79,180 MV/LV transformer substations; 121,074 km of LV lines; 4,213,725 LV customers | CONFIRMED (primary) | STEG, Rapport annuel 2020, pages 29 to 31, https://www.steg.com.tn/system/files/pdf/Rapport_Annuel_steg_2020_fr.pdf |
| Average of about 53 LV customers and 1.5 km of LV line per substation, nationally | INFERRED (our arithmetic on the row above; the distribution is unknown) | same |
| 2022: 189,659 km of MV and LV lines, about 4,419,053 electricity customers, 50 districts, 113 agencies | CONFIRMED (primary) | STEG, "Distribuer", https://www.steg.com.tn/fr/page/distribuer |
| No 2023, 2024 or 2025 substation count was found | UNKNOWN (searched) | — |
| LV network 230/400 V, TT earthing, mostly overhead twisted aluminium cable; prosumers have a bidirectional meter at the customer | CONFIRMED (primary) | ANME, Référentiel technique PV BT, version 5 (2018), https://www.anme.tn/sites/default/files/2025-03/referentiel-technique-des-installations-photovoltaiques-raccordees-au-reseau-electrique-national-basse-tension.pdf |
| One agency (Douz): about 24,400 customers, 149 transformer substations, 639 km of LV lines, 17 staff | CONFIRMED (secondary) | Managers, 15 July 2026, https://managers.tn/2026/07/15/a-douz-la-steg-renforce-un-reseau-electrique-de-913-km/ (already in `configs/business.yaml`) |

**Consequence.** The Douz agency figures give about 164 customers per substation, three times the
national average; the two numbers bracket the SimBench grids used (41 to 118 loads). Coverage already
falls with grid size in our own results (semiurb4 with 41 meters: coverage 0.5265 against rural2 with
99 meters: 0.6705, RPT-01), and single connections are below the resolution limit everywhere (CP10-T4).
A national-average substation of about 53 customers has not been simulated. This is item (4) of the
verdict and is buildable: feeder subsetting of the existing SimBench grids.

### 2.4 Non-technical losses

| Fact | Status | Source |
|---|---|---|
| About 19% of the electricity STEG produces is not counted in sales: about 12% technical losses and about 7% illegal consumption, according to an unnamed STEG official | CONFIRMED (secondary, anonymous source) | Mosaïque FM, September 2026, https://www.mosaiquefm.net/fr/national-tunisie/1530923/electricite-entre-fraudes-et-pertes-techniques-19-de-perdus ; La Presse, 21 September 2026, https://www.lapresse.tn/2026/09/21/steg-19-delectricite-perdue-ou-volee-un-gouffre-financier-pour-lentreprise |
| A parliamentary document (June 2026) puts technical and non-technical losses at about 19.7% without splitting them | CONFIRMED (secondary) | Entreprises Magazine, https://www.entreprises-magazine.com/tunisie-entre-pertes-techniques-et-vol-denergie-la-steg-perd-pres-de-19-de-sa-production-electrique/ |
| A commentator warns against reading the gap between total and technical losses as theft | opinion | Réalités, https://realites.com.tn/fr/steg-le-probleme-nest-pas-seulement-de-produire-plus-mais-de-mieux-gerer-lexistant/ |
| Reducing losses and fraud is a stated purpose of the smart-grid programme | CONFIRMED (secondary) | WMC, 1 April 2026, https://www.webmanagercenter.com/2026/04/01/563886/adieu-la-fraude-bonjour-la-surveillance-comment-la-steg-va-verrouiller-votre-consommation-delectricite/ |

**Consequence (the most important realism finding).** The business case already records 19.7% as a
fact (`configs/business.yaml`, `steg_network_losses`) and declares theft out of scope. That is not
enough. Illegal connections are unmetered load that follows the neighbourhood's load shape. Our own
sensitivity cells show that load-shaped unmetered energy of 5 kW on a transformer averaging about
43.8 kW (C3-04) raises the missed-outage rate to 0.122, and 10 kW to 0.241 ([../process/AUDIT.md](../process/AUDIT.md)
Section 10, cells `cp6/unmetered_profile_*.json`); the 5% missed-outage limit breaks between 2 and
3 kW, which is 5 to 7% of mean transformer energy. The Tunisia study confirmed the failure on all
three grids at 5 kW (TN-H4). A national non-technical loss share of about 7% therefore sits exactly
at the method's failure boundary, and the share varies strongly by neighbourhood. The frozen method
cannot be presented as applicable to Tunisian LV networks until the load-dependent gap baseline
(Phase 2 candidate 3, [../process/phase2_candidates.md](../process/phase2_candidates.md)) is built
and evaluated. This moves that candidate from "nice to have" to "required for the Tunisia story".

### 2.5 Rooftop PV

| Fact | Status | Source |
|---|---|---|
| Residential rooftop PV above 500 MW and more than 200,000 households (ANME director general, 2026); the energy balance to end of August 2026 gives about 528 MW residential | CONFIRMED (secondary, agency statement) | Webdo, https://www.webdo.tn/fr/actualite/national/energie-solaire-quand-les-foyers-tunisiens-deviennent-des-mini-centrales/396650/ ; Protunisie, https://protunisie.com/energie-solaire/installation-photovoltaique/630-mw-solaire-tunisie-menages-en-tete/ |
| Total installed solar about 630 MW at end of June 2026, of which about 500 MW residential | CONFIRMED (secondary) | same |
| Prosol Elec continues in 2026 with a subsidised variant for low-income households | CONFIRMED (secondary) | Managers, 19 August 2026, https://managers.tn/2026/08/19/prosol-elec-2026-les-entreprises-passent-elles-a-letape-concrete/ |

**Consequence.** The October review's order of magnitude ("about 2% of customers", from a stale
90,000-family figure) is out of date. With more than 200,000 PV households among about 4.4 million
customers the national share is about 5%, and clustering in Sfax, Sousse and the Sahel is likely but
unquantified. Our PV cells (0, 1, 2, 3 times SimBench PV) still cover this range: SimBench semiurb5
already carries PV on a minority of loads, and the pv2 cell transferred on all three grids (TN-H4).
The net-export mechanism (finding 09, EXP-01) matters more as PV grows: midday groups with negative
expected energy widen the comms hypothesis. No new simulation is needed; the report should update the
figure and cite the 2026 sources.

### 2.6 Load shape, seasonal peaks, rotating cuts

| Fact | Status | Source |
|---|---|---|
| Summer 2026 peak: 5,000 MW between 14:00 and 16:00 according to the STEG chief executive in mid-July; later reports of more than 6,000 MW (21 July) and a government figure of 6,400 MW for July 2026 against 5,175 MW in 2025; figures conflict and none carries a date and hour from STEG | CONFIRMED (secondary, conflicting) | WMC, 15 July 2026, https://www.webmanagercenter.com/2026/07/15/570197/steg-la-consommation-electrique-atteint-5-000-mw-les-delestages-pour-eviter-le-black-out/ ; WMC, 3 August 2026, https://www.webmanagercenter.com/2026/08/03/570920/crise-electrique-en-tunisie-lete-2026-revele-la-fracture-structurelle-entre-demande-record-et-sous-investissement/ ; Tunisie Numérique, https://www.tunisienumerique.com/electricite-tunisie-11-mesures-steg-2026/ |
| Rotating cuts in July 2026 announced day by day, by governorate and urban sector, in windows of about 2 to 5 hours (for example 13:00 to 16:00 on 16 July in Greater Tunis and Cap Bon; 10:00 to 16:00 on 20 July) | CONFIRMED (secondary, STEG announcements relayed) | La Presse, 16 July 2026, https://www.lapresse.tn/2026/07/16/alerte-delestage-la-steg-annonce-des-coupures-delectricite-durgence-cet-apres-midi-dans-ces-quartiers-du-grand-tunis-et-du-cap-bon/ ; Mosaïque FM, https://www.mosaiquefm.net/mobile/fr/national-tunisie/1524745/steg-le-delestage-tournant-concerne-ces-zones-de-10h-a-16h |
| Eleven measures presented on 9 October 2026, including about 300 MW of peak demand reduction and 300 MW of batteries | CONFIRMED (secondary) | Echos Plus, 11 October 2026, https://echosplus.com/2026/10/11/electricite-en-tunisie-le-plan-de-la-steg-pour-securiser-lapprovisionnement-electrique/ |
| Air conditioning drives the summer peak; about 2.8 million units cited for 2024 | CONFIRMED (secondary) | L'Économiste Maghrébin, 31 July 2026 (as in the October review) |

**Consequence.** Two things follow. First, the Tunisian residential load shape has an afternoon
air-conditioning peak that the German 2016 profiles do not have; the expected-load estimator uses
each meter's own 14-day history, so it adapts to any shape, but the detectability boundary depends on
load level and variability at the time of the event, and no summer-afternoon cell exists. A labelled
sensitivity cell that scales the afternoon hours (an assumption, not "Tunisian data") is cheap.
Second, rotating cuts are now a documented, recurring event in Tunisia. They de-energise whole MV
feeders, which takes the transformer meter down with the customers (A-ROTCUT); the frozen detector
then has no transformer reading and must answer UNSUPPORTED rather than guess. The upstream
coordinator sketched in proposal Section VIII is the natural, and now topical, multi-node component:
many transformers going dark at the same minute is one upstream event, not many local ones. The
rotating-cut schedules are public and announced in advance, which is itself shareable knowledge
between nodes.

### 2.7 Regulation and data protection

| Fact | Status | Source |
|---|---|---|
| Organic Law 2004-63 remains the applicable data-protection law; the INPDP is the authority | CONFIRMED (secondary, legal directories updated October 2026) | https://dataprotection.gi/jurisdictions/tunisia/ ; https://research.lawlab.africa/tunisia/ |
| Draft organic law PLO 095/2025 (132 articles) heard in the ARP rights and liberties committee on 17 February 2026; still in committee as of this audit; it names data processing by artificial intelligence | CONFIRMED (secondary) | Business News, 18 February 2026, https://businessnews.com.tn/2026/02/18/arp-audition-autour-du-projet-de-loi-sur-la-protection-des-donnees-personnelles/1388983/ ; WMC, 23 February 2026, https://www.webmanagercenter.com/2026/02/23/562193/tunisie-vers-un-nouveau-cadre-legal-pour-renforcer-la-protection-des-donnees-personnelles/ |
| A claim that the new law takes effect on 11 July 2026 appears on one commercial site and is contradicted by the directories above | UNVERIFIED, likely wrong | https://regulations.ai/news/tunisia-data-protection-law-2026-deadline-gdpr-like-rules |

**Consequence.** The business case's statement (2004-63 applies, draft law pending) is still correct.
The G4 privacy design (readings never leave the site; only dimensionless parameters and anonymous
signatures are shared) is the right posture under both the current law and the draft.

### 2.8 Metering and communication standards

| Fact | Status | Source |
|---|---|---|
| Tunisian LV grid code (decision of 9 February 2017) exists; not read in this audit | UNVERIFIED | listing at https://rise.esmap.org/data/files/library/tunisia/Energy%20Efficiency/Tunisia_Decision%20of%2009%20F%C3%A9vrier%202017%20-%20Grid%20Code%20LV%20-%20%20FR.pdf |
| Meter accuracy class, register resolution and load-profile interval of the Sagemcom meters supplied to STEG | UNKNOWN (not published; tender documents not public) | — |

## 3. Gap table: simulator against Tunisian reality

| Dimension | Simulator today | Tunisian reality (sourced above) | Distance | Addressable before 12 December 2026? |
|---|---|---|---|---|
| Transformer LV meter present and timely | always present, never late (A-TCOMMS); modes B and C studied on a side branch (TN-H1, TN-H2) | no evidence it exists | decisive unknown | No (STEG question). Mode C behaviour (UNSUPPORTED) should be in the main branch |
| Customer reading interval | 15 min hard-wired in version 1; 30 and 60 min studied (CAD-1 to CAD-4) | unknown | decisive unknown | Partly: 30-min safety is "inconclusive" (CAD-4); a version with K at least 2 readings at any interval is designed, not built |
| Delivery cadence | per reading, near real time; batch modes on a side branch (TN-H3) | unknown; "temps réel" in press | decisive unknown | Port mode D to the main branch |
| Non-technical losses | none nominal; load-shaped cells break the method above 2 to 3 kW | about 7% of production nationally (anonymous STEG official) | **method fails at the national average** | Yes: load-dependent gap baseline (candidate 3), developed on training weeks, evaluated once |
| Customers per substation | 41 to 118 (five SimBench grids) | about 53 on average (inferred); 164 in Douz | the average case is below the smallest grid except semiurb4 | Yes: feeder subsetting (candidate in the Tunisia feasibility plan, item 7) |
| Load shape | German 2016 household profiles, evening peak | afternoon air-conditioning peak in summer | shape differs; estimator adapts; boundary untested | Yes, as a labelled sensitivity cell (afternoon scaling), never as "Tunisian data" |
| PV share | SimBench PV on some loads, scale 0 to 3 | about 5% of customers nationally, clustered | covered by existing cells | No new work; update the number |
| Rotating cuts | not simulated; A-ROTCUT assumption | recurring in summer 2026, announced by sector and window | missing scenario | Yes: a multi-transformer scenario where all transformer meters go dark; coordinator design (F-05) |
| Communication technology and concentrator layout | aligned (one per feeder) or random | unknown | moderate; both layouts are already measured (P2C-02 price of the split depends on it) | No new work; ask STEG |
| Meter error model | gain sd 0.5%, noise 0.2%, 1 Wh (A-METERERR), not from a standard | meter class unknown | moderate | Cite a meter class (IEC 62053-21 class 1 or 2) as the assumption's source |
| Phase imbalance, single-phase outages | balanced three-phase power flow only | single-phase customers (7 kVA) are common (ANME reference T2) | a single-phase fault can silence a third of a feeder's meters while the transformer meter still sees two phases | No (needs an unbalanced power flow); state it as a limitation |
| Data protection | readings local, parameters shared | 2004-63 in force; draft law pending | consistent | None |

## 4. What `results/tunisia/` already addresses, and what it does not

Already addressed (on branch `tunisia-study`, summary files copied to the main branch): the three
deployment modes (delayed, absent and batched data, TN-H1 to TN-H3), PV 0 and 2, loss 5% and 10%,
long communication failures, constant and load-shaped unmetered energy (TN-H4), the safe-abstention
variant (TN-SAFE), and a sourced evidence review with the six questions for STEG.

Not addressed: smaller substations, the summer load shape, rotating cuts, non-technical losses as the
nominal case rather than a stress cell, single-phase events, and any code on the main branch that a
judge can run (`shahid.tunisia` and `shahid.deploy` exist only on the side branch, so TN-* rows are
not reproducible from a clone of `main`: see [02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md), M-11).

## 5. What to do about it (ordered)

1. **Make non-technical losses the Tunisian nominal case, and fix the method for it.** Build the
   load-dependent gap baseline as a separate, named version under a registered protocol; evaluate it
   once on the two untouched grids with load-shaped unmetered energy at 2, 5 and 7% of mean transformer
   energy. If it holds the safety limits, SHAHID has a credible answer to the single most Tunisian
   objection. If it does not, the report says so and the pitch presents SHAHID as applicable to
   neighbourhoods with low losses only. Either outcome is honest; only one wins.
2. **Port the deployment modes to the main branch** (UNSUPPORTED when the transformer series is
   absent; batch-aware silence) with their tests, so the "what happens without a transformer meter"
   answer is one command away for a judge.
3. **Add a small-substation family** (feeder subsets of about 25 to 60 customers) and report the
   resolution limit there. Expect coverage to drop; say so.
4. **Add a rotating-cut scenario** across three simulated transformers with an upstream coordinator
   that merges simultaneous silences and treats a dark transformer meter as an upstream event. This is
   the G4 component that is both buildable and topical (summer 2026).
5. **Write the STEG letter** with the six questions of the evidence review, plus two new ones: the
   loss share of the pilot zones and the single-phase customer share. Send it through the IEEE PES
   Tunisia chapter before the deadline so the pitch can say "asked on date X".
6. **Update three numbers in the documents**: PV households (more than 200,000, about 5% of
   customers), the loss split (about 12% technical, 7% non-technical, anonymous source), and the
   summer 2026 peak and rotating-cut facts, each with its source and label.

## 6. What could not be verified

- Any STEG primary document on the AMI data interval, cadence, communication stack or substation
  metering. Tender documents are not public.
- STEG substation and customer counts after 2022.
- The 2017 LV grid code text (listed, not read).
- Whether the Moknine pilot includes any LV-side measurement.
- The accuracy class and register resolution of the deployed meters.
