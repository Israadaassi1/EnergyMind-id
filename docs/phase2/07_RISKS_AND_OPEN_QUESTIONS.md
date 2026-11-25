# Risks, mitigations and open questions

**Status.** Audit of 15 November 2026. Risks are ordered by expected damage to the Phase 2 score.
Ledger identifiers refer to [../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md). Feature identifiers refer to
[05_FEATURE_PROPOSALS.md](05_FEATURE_PROPOSALS.md).

## 1. Risks

| # | Risk | Likelihood | Damage | Mitigation | Owner |
|---|---|---|---|---|---|
| R-01 | **The prototype is judged as a mock-up** because it replays stored days and the safe policy is not wired | high | Prototype 10, G3 rows | F-01 in week 1, F-02 by the freeze; if F-02 slips, the wired gate on the replay is still a visible step | engineer A |
| R-02 | **"Where is the Tunisian data?"** from a STEG engineer, followed by "your method fails at our loss level" | high | Technical 20, credibility | F-03 answers it with a measurement either way; [03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md) gives the sourced numbers; the STEG letter shows the questions were asked | engineer B, lead |
| R-03 | **Version 1.2 does not hold the safety limits at 7% unmetered energy** | medium | the Tunisia story loses its best slide | Report the boundary where it stops; the pitch then says "applicable where losses are low, and here is the number"; this is still ahead of any competitor without a boundary | engineer B |
| R-04 | **The judge's first command fails.** The submission repository (`github.com/Israadaassi1/EnergyMind`, seen during the audit) has a fresh history without the 44 cited commits, so `check_numbers` exits 1 on LEVEL 4 there (verified), and it nests the project under `shahid-tsyp14-main/` behind a 12-byte root README, so no quickstart command works from the root and the CI workflow is not at the root (C-06) | high | Deliverables 10 | Move the project to the repository root in week 1; F-13 (exit 0 outside git, or push the original history); state in the README what a zip can verify | engineer A |
| R-05 | **Python version drift.** The pins were frozen on Python 3.11.7; this audit installed them on 3.13.5 and the demo reproduced DEMO-01 exactly, but the full suite result on 3.13 is recorded in [02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md) and `requires-python` is not declared | medium | a judge on a newer Python gets a different result or an install error | `pyproject.toml` with `requires-python`; README says 3.11 in the first line; test the judge command on 3.11 and 3.13 | engineer A |
| R-06 | **Operator load numbers are quoted against the team.** 9.7992 items per transformer-day (P2C-04) and 121.7 review hours per day for a district (BUS-02) are our own figures | high | Impact, G3 | Present them as the reason the gate exists, next to 4.1516 and 51.5 (same rows), and say that the real level depends on STEG's data loss | lead |
| R-07 | **Mid-range probabilities are not calibrated** (expected calibration error 0.494, P2D-09) and a judge calls the confidence score wrong | medium | G2.1 | Say it first: extremes calibrated (C7-05), mid-range is evidence strength under an even prior; F-07 adds a display-only calibrated number; finding 10 explains why a size prior must not be used for the decision | engineer B |
| R-08 | **The showcase day looks bad** (abstention 75% on the demo day's KPI tile; a 37-meter outage flagged "below the resolution limit") | medium | Presentation, Prototype | Narrate it: the showcase is constructed so every queue has items (A-UI-SHOWCASE); rework the resolution warning so it fires only for abstained or low-confidence items, or explain its meaning on screen; use the `calm` and `feeder_outage_morning` days for the live demo | member D |
| R-09 | **The people study is underpowered or unfavourable** | medium | G2.2 | Fewer than 8 participants is reported as underpowered by design; an unfavourable result is a finding and a reason to rewrite the template (post-freeze, documented) | member C |
| R-10 | **Compute.** Overnight runs fail or the cached worlds for rural2 and semiurb4 are gone | medium | F-03, F-11 | Find the caches in week 1; book the overnight slots; F-11 is the first run to drop | engineer B |
| R-11 | **The hardware bench is started and not finished** | medium if started | 40 hours lost | The go or no-go rule on 21 November; no exceptions | lead |
| R-12 | **The video pipeline does not build** on the current machine (Manim, Kokoro, Playwright, ffmpeg) | medium | Demo video deliverable | Rebuild the explainer in week 1 as a pipeline test; a screen recording with a read narration is the fallback | member D |
| R-13 | **Document volume hides the work.** About 700 kB of Markdown and a 62 kB ledger; a judge who starts in the wrong file gives up | high | Deliverables 10 | `READ_ME_FIRST.md` (F-10), a README that points to it in line 1, and a two-minute "how to verify" in the deck | lead |
| R-14 | **Memberships.** The 4 bonus points for PES, IES, YP and PES-plus-IES membership need at least one member in each; status unknown to this audit | unknown | up to 4 points | Confirm in week 1; joining a society before the deadline may count (ask the organisers, Q-03) | lead |
| R-15 | **The organisers' report format differs** from the repository's Markdown | medium | Deliverables | Ask (Q-02); keep the Markdown as source and export | lead |
| R-16 | **A new feature changes a frozen number by accident** (for example a refactor of `detect.py` for live mode) | low with the tests | the whole integrity story | Live mode and version 1.2 live in new modules with equality tests against the frozen detector; `detect.py` is not edited; `verify_repro --long` before submission | engineer A |
| R-17 | **The hash chain is attacked in the Q&A** ("I can rewrite the whole file") | medium | G2.3 | F-08 (signatures and anchors) is 7 hours; if cut, say the limitation before the judge does | engineer D |
| R-18 | **Scope creep from this plan itself** | medium | everything | The cut line in [06_ROADMAP.md](06_ROADMAP.md); the four never-cut items | lead |
| R-19 | **Single-phase outages** (a third of a feeder's meters silent while the transformer still carries two phases) are raised by a STEG engineer; the simulator is balanced three-phase | medium | Technical | State it as a limitation with its mechanism; it is a Phase 3 item (needs an unbalanced power flow) | lead |
| R-20 | **Rotating cuts** (summer 2026) are raised as "your method fails exactly when the grid is stressed" | medium | Impact | F-05 coordinator: a dark transformer meter is an upstream event, answered UNSUPPORTED, merged across nodes; if F-05 is cut, the design slide still answers it | engineer D |

## 2. Findings the audit is least sure of

These are stated with their uncertainty so the team can check them before acting.

1. **That the full test suite passes on Python 3.13.** The install succeeded and the demo reproduced
   DEMO-01; the suite result is recorded in [02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md) once it
   finished. The committed stamps say 3.11.7. Treat 3.11 as the reference until both are green.
2. **The non-technical loss share of about 7%** rests on one anonymous STEG official quoted by two
   outlets in September 2026. The parliamentary figure of 19.7% does not split technical from
   non-technical. The conclusion (the method's failure boundary sits at the national average) holds
   for any split above about 5%; it would soften if the true non-technical share were 2 to 3%.
3. **The national average of about 53 customers per substation** is our arithmetic on 2020 figures
   and mixes dense urban cabins with pole-mounted rural stations. The pilot zones (Sfax, Sousse) may be
   closer to the Douz figure of about 164. F-11 should sweep the range, not target one number.
4. **The claim that judges will read "trained models" literally.** It is an inference from the
   deliverable wording, not feedback. The one-line framing costs nothing either way.
5. **The congress dates** (21 to 23 December 2026) come from an IEEE event listing read on 14
   November; the brief gives only the submission deadlines.
6. **The effort estimates.** They assume a team that already knows the codebase. A new member doubles
   the first week.

## 3. What could not be verified in this audit

- Any STEG primary source on substation metering, reading interval, cadence or communication stack
  (searched twice; nothing public).
- The organisers' Phase 2 report format and whether a Phase 1 jury comment exists (none was provided
  to the audit).
- The team's size, hours and IEEE memberships.
- The Tunisia and cadence study code paths, which live on branches not present in the audited
  checkout; their summary files and ledger rows were read, not re-run.
- The hardware bench parts list and prices (still pending from Phase 1).
- Behaviour of the console under a real browser session with clicks; it was launched headless, it
  answered on its port, and its views render under the headless test harness, but no human-driven
  session was recorded in this audit.

## 4. Questions only the team or the organisers can answer

| # | Question | Who | Why it matters | Needed by |
|---|---|---|---|---|
| Q-01 | How many members, how many hours per week each, and which IEEE society memberships (PES, IES, YP, both) does each hold? | team | capacity assumption of the whole plan; 4 bonus points | 16 Nov |
| Q-02 | Is there a required format or template for the Phase 2 "Full Project Report", a page limit, and a submission channel? | organisers | F-10 | 20 Nov |
| Q-03 | Does a membership taken out before 12 December count for the bonus points? | organisers | R-14 | 20 Nov |
| Q-04 | Was there any jury feedback on the Phase 1 proposal, even informal, and may the Phase 2 report drop the anonymous-submission format? | organisers | targets the right weaknesses; author names on the report | 20 Nov |
| Q-05 | Will the finals have a projector plus the team's own laptop, an internet connection, and how long is the Q&A? | organisers | live demo design (F-02) and the fallback recording | 5 Dec |
| Q-06 | Do the cached worlds for rural2 and semiurb4 still exist on the Phase 1 machine (`cache/truth_*.npz`)? | team | 8 hours of power flow | 16 Nov |
| Q-07 | Which parts of the hardware bench, if any, are already in hand? | team | F-12 go or no-go | 21 Nov |
| Q-08 | Is there a contact at STEG (through the PES chapter or a member's internship) who could answer the six questions informally before the pitch? | team | R-02; a dated answer is worth a slide | 20 Nov |
| Q-09 | May the demo use the `feeder_outage_morning` and `calm` days rather than the constructed showcase day, and is the team comfortable narrating a 75% abstention tile? | team | R-08 | 4 Dec |
| Q-10 | Who outside the team can take the people study (at least 8 people, never exposed to the project)? | team | F-06 | 20 Nov |
| Q-11 | Should the Phase 2 report keep the Phase 1 report's structure (bête à cornes, pieuvre, decision matrices) or follow the brief's three headings (workflow, escalation, collective defence)? | team, organisers | F-10 | 27 Nov |
| Q-12 | Is a second laptop available for overnight runs? | team | R-10 | 16 Nov |
