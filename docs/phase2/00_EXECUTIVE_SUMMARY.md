# Phase 2 audit: executive summary

**Date.** 15 November 2026, 27 days before the Phase 2 deadline (12 December 2026). **Scope.** The
whole repository as submitted for Phase 1 (ranked second), read in full and run: test suite, both
number checkers, the demo, the console. Every number below carries a ledger identifier
([../CLAIMS_LEDGER.md](../CLAIMS_LEDGER.md)); all results are SIMULATED on German SimBench grids.
The detailed documents are listed at the end.

## Where we stand

SHAHID has the most disciplined evidence base a judge will see in this challenge: a method frozen
before its held-out test, evaluated once on five networks with a false-outage rate of 0.0 on
labelled communication failures everywhere and coverage of 0.49 to 0.72 (CP12-T5), 0.6705 and 0.5265
on two grids never used before (RPT-01); a measured resolution limit (SNR about 6, CP10-T3); a
measured operating envelope (hourly readings unsafe, CAD-4); registered protocols with negative
results reported; a claims ledger checked by code; and a fresh-clone reproduction of 177 of 178
result files (CP11-REPRO2). The test suite, both checkers (levels 1 to 3) and the demo pass on this
machine, and the demo reproduces its committed count exactly (DEMO-01), even on Python 3.13.

What SHAHID is not yet is a product that a judge can watch working, or a system a STEG engineer
would believe fits Tunisia. The safe escalation policy that the team measured (escalating gate,
provisional communication ticket) runs only in study code; the console replays stored days; the
explanations have never been read by anyone outside the team; the second node is a paragraph; and
the team's own numbers show the method breaking at the non-technical loss level that press reports
attribute to STEG. Second place rewarded the discipline. First place needs the same discipline
applied to a thing that visibly works and visibly answers the Tunisian objections.

## The five things that most threaten a Phase 2 win

1. **The prototype's only autonomous action is the one the team measured as harmful.** Rule R3
   still auto-closes confident communication verdicts; the committed demo log shows it closing an
   8-meter outage called a communication failure with probability 0.996 (C9-01). The gate and the
   re-check that fix this (human items per transformer-day 9.7992 to 4.1516 on rural2, false outage
   verdicts 14.959 to 0.4986 per transformer-year, no silent closure, P2C-04) are not wired into the
   runtime. Finding C-02 and C-03.
2. **Tunisia's reported losses sit at the method's failure boundary.** Load-shaped unmetered energy of
   5 to 7% of mean transformer energy breaks the 5% missed-outage limit (AUDIT Section 10, TN-H4);
   press reports of September 2026 put STEG's non-technical losses at about 7% nationally. A STEG
   judge will ask; today the answer is "out of scope". Finding C-04.
3. **The submission repository breaks the integrity story and the quickstart.** The new repository
   that appeared during the audit (remote `github.com/Israadaassi1/EnergyMind`) has a fresh history
   without any of the 44 cited commits, so `python -m shahid.check_numbers` (the README's fourth
   quickstart command) exits 1 after passing every content check; it also nests the project one folder
   down behind a 12-byte README, so no quickstart command works from the root and the CI workflow is
   invisible to GitHub. Two cited studies cannot be re-run from the main branch either. Findings
   C-05, C-06 and M-11; all three are cheap, and they come first in the roadmap.
4. **Goal 1 breadth.** Degraded sensors, biased readings and falsified readings are honest negative
   results or not addressed at all (C8-01, P2C-06); sensor drift and falsified readings are not even
   injected, although the brief names both as injection classes. A competitor with a crude per-meter
   monitor looks more complete. Finding C-01.
5. **Shared learning is a design note.** The proof of concept correctly showed that sharing noise
   parameters buys nothing (P2D-10); nothing runs between two nodes, and there is no protocol
   document. It is the goal where a competitor can most easily look stronger. Finding M-05.

Close behind: no one outside the team has read an explanation (the registered people study is
pending), the business case contains no price, and the console's resolution-limit warning fires on
16 of 18 groups of the demo day, including its headline 37-meter outage (M-07, M-09, M-08).

## The five moves that most improve our odds

1. **Wire the escalating gate and the provisional ticket into the runtime** (F-01, about 14 hours).
   The numbers exist and are confirmatory; the demo then shows an autonomous action that was
   measured, corrected and now runs, and the operator-load objection gets a number instead of a
   promise.
2. **Make the prototype live** (F-02, about 26 hours): readings released by arrival time through an
   incremental detector into the console, with an event injected on stage. This turns "a replay"
   into "a trust layer between arriving data and the queue", which is the brief's own sentence.
3. **Build and test version 1.2 for load-shaped unmetered energy** under a registered protocol,
   evaluated once (F-03, about 26 hours plus two overnight runs). Whether it holds at 7% or stops
   earlier, the pitch gets a measured boundary where competitors have none.
4. **Close the Goal 1 and Goal 4 gaps cheaply and honestly**: inject drift and falsified readings
   and ship a weekly meter-health monitor with its measured floor (F-04, about 20 hours); write the
   sharing protocol, sign a threshold bulletin, and demonstrate a two-node coordinator for rotating
   cuts, which are a documented Tunisian event of summer 2026 (F-05, about 22 hours).
5. **Deliver for a judge with ten minutes** (F-10 and F-13, about 42 hours): a two-page entry point,
   a one-command verification that passes on a zip download, the people study run as registered
   (F-06, about 10 hours), the report chapter, the deck, the video rebuilt after a code freeze on
   4 December, three rehearsals.

Everything above is a policy layer, a new module with an equality test against the frozen detector,
or a document. Nothing changes version 1 or any reported number; nothing weakens the sentence
"every result is simulated".

## Budget and cut line

Ranks 1 to 10 of the proposals total about 175 person-hours against an assumed 160 (four people, ten
hours a week, four weeks: the team must correct this on day 1). The roadmap cuts, in order: the
Tunisia sensitivity cells, the coordinator demo, the display-only calibration, then live mode and the
meter-health monitor. Never cut: the wired policy, the people study, the deliverables, the judge
command.

## What could not be verified, and what we are least sure of

Not verified: any STEG primary source on substation metering, reading interval or communication
stack (searched twice; nothing public); the organisers' report format and any Phase 1 jury
feedback (none provided); the team's size, hours and IEEE memberships; the two side-branch studies
(read, not re-run); the hardware parts list. Least sure of: the full-suite result on Python 3.13 was
63 passed and 1 failed, where the failure was a link in this folder to a file not yet written when
the test ran (it passes on re-run), but 3.11 remains the reference; the 7% non-technical loss share
rests on one anonymous official quoted by two outlets; "about 53 customers per substation" is our
arithmetic on 2020 figures. Questions only the team or the organisers can answer are in
[07_RISKS_AND_OPEN_QUESTIONS.md](07_RISKS_AND_OPEN_QUESTIONS.md), Section 4; the first four are due
by 20 November.

## Documents in this folder

| File | Content |
|---|---|
| [01_BRIEF_COMPLIANCE.md](01_BRIEF_COMPLIANCE.md) | requirement-by-requirement matrix with the brief quoted verbatim |
| [02_AUDIT_FINDINGS.md](02_AUDIT_FINDINGS.md) | defects, errors and weaknesses by severity, with the run record |
| [03_TUNISIA_CONTEXT.md](03_TUNISIA_CONTEXT.md) | sourced realism assessment and what to do about it |
| [04_PRODUCT_VISION.md](04_PRODUCT_VISION.md) | from the Phase 2 submission through the pitch to a pilot story |
| [05_FEATURE_PROPOSALS.md](05_FEATURE_PROPOSALS.md) | sixteen proposals, ranked, with effort, risk and demo |
| [06_ROADMAP.md](06_ROADMAP.md) | dated milestones back-planned from 12 December, with the cut line |
| [07_RISKS_AND_OPEN_QUESTIONS.md](07_RISKS_AND_OPEN_QUESTIONS.md) | risks with mitigations; questions for the team and the organisers |
| [08_QUESTIONS_TO_ORGANISERS.md](08_QUESTIONS_TO_ORGANISERS.md) | draft e-mail to the organisers (report format, feedback, bonus points, finals logistics) |
| [09_STEG_LETTER.md](09_STEG_LETTER.md) | draft letter to STEG, in French, with the eight applicability questions |
| [10_PROTOCOL_DRAFTS.md](10_PROTOCOL_DRAFTS.md) | unregistered protocol drafts for F-03 (version 1.2) and F-04 (meter health), and the confirmatory-data problem |
| [11_READ_ME_FIRST_DRAFT.md](11_READ_ME_FIRST_DRAFT.md) | draft two-page entry page for the jury, with Phase 2 placeholders |
| [12_DECK_OUTLINE.md](12_DECK_OUTLINE.md) | 12-slide pitch outline with timings, demo script and rehearsal questions |
| [13_BUSINESS_PRICES_DRAFT.md](13_BUSINESS_PRICES_DRAFT.md) | sourced unit prices for the business case (meter, software, engineer day rate, hosting), with the gaps stated |
