# SHAHID Stage against the operator console: what each one shows

Written 11 Dec 2026, after the request: "we polished the UI but removed a lot of functionalities; the site must
demonstrate the complete project". The reference is the console as the 3-minute demo video shows it
(`video/build/demo3/shahid_demo_3min_vo.mp4`, branch `p2/DEMO3`, commit `71cf782`).

Every day, verdict and figure named here is SIMULATED (SimBench grids; no utility data).

**Reading.** The console itself lost nothing. Between the video's commit and this branch, `ui/` changed only
by the styling tasks UIPOLISH and UINEON (each removed widget line comes back restyled) and by the
"Open in the 3D stage" button. Two tasks merged since then added to it: the action line on the item card
(ACTIONLINE) and the constructed day `surge_or_bad_reading` (SURGEDAY); the stage shows both. The gap is between the console and the **3D stage** (`stage/`), the page built
for the pitch: it showed the replay and one item card, and none of the console's other views.

Classes in the plan column:
- **replay**: the same every time for a given day and replay time. Exported through the console's own functions
  (`ui/state.py`, `ui/panels/*`, `ui/theme.py` formats) by `stage/export.py`, and checked by `stage/check_ui.py`.
- **results**: read from a stamped `results/` file by `stage/export.py`, with its ledger row named on the page.
- **session**: depends on a person's actions in a running console: an operator log.
  A static page cannot do these honestly (it would need a second implementation of the log and the rules), so
  the stage names them and links to the console. The link works when the stage is opened from the console.

## Before (stage at `9810f15`) and after

| Console view (video) | Feature | Stage before | Plan | Stage after |
|---|---|---|---|---|
| Icon rail | Situation, Queues, Network, Trace, Audit, Trust, Collective, Evaluation | none: one view only | the same icons (Material Symbols paths from the console's font) as a tab bar | tab bar, same icons and order, plus two story pages |
| Situation | Six KPI tiles: outages, uncertain, comms (each with the 1 h delta), abstention share, median latency with IQR, reporting n/N with missing, late, outstanding | four counts (reporting, outage, uncertain or forming, comms) | replay | all six tiles with their sub lines and deltas |
| Situation | Abstention gauge, verdict matrix, open-item evidence strength, decisions tick bar | none | replay | all four |
| Situation | Event feed (newest first; title, onset, feeder, route, rule) | captions only | replay | event feed with every item (the console lists the newest twelve), a click opens the item |
| Situation | Grid-balance hero chart | the timeline strip (transformer and reporting lines) | replay | the Trace chart, smaller |
| Queues | Outages awaiting approval, Uncertain, Comms unconfirmed: never merged | none | replay | three queue tabs with the console's columns (onset, meters, item, comms strength, visible energy by lead, waiting, handled by, status) |
| Queues | Provisional (re-check pending), Audit sample, Escalated to supervisor, Meter health, Planned work, Runtime flags | none | replay; Escalated is session | all lanes; Escalated explains that only an operator fills it |
| Queues | Grid balance of the selected item | none | replay | yes |
| Network | Map of the LV network, meters coloured by state, click to select | the 3D scene | keep | the 3D scene (unchanged) |
| Trace | Transformer, reporting meters, "if only data were lost" line, gap shaded, onset-to-verdict bands, verdict triangles, group picker | transformer and reporting lines only | replay | full chart with the group picker |
| Item detail | Expected vs visible energy with spreads, evidence-strength scale with the abstention band, log-odds (prior, log-LR, lead) | gauge of R against both hypotheses, strength scale | replay | both, plus the prior / log-LR / lead line |
| Item detail | Explanation (template), alternative cause, meta strip (onset, decided, handled, rule), policy notes (re-check due, re-check outcome), resolution warning | explanation and the authority line | replay | all of them |
| Item detail | Action line: who acts, the rule's own action text, the ticket kind of an automatic route (added after the video) | none | replay | the same line, word for word |
| Item detail | Approve, Override (reason and replacement cause), Defer, Escalate | none | session | the four actions listed with the rule "a reason is required to override, defer or escalate", and a link to the console |
| Audit | Operator log, Verify chain, tamper test | a chip "decision log verified" | the replay's **decision log** is replay; the operator log is session | the decision log (seq, kind, onset, verdict, hash, previous hash), the verifier's verdict, a tamper test run at export on an edited copy; the operator log is named and linked |
| Trust | Track record per class (behind the evaluation switch) | none | results (the committed `*_eval.json`) | behind the same switch, with the console's label |
| Trust | Overrides, trust flags, approval-time histogram (fast under 5 s), audit sample | none | session (the audit sample count is replay) | audit sample count; the rest named and linked |
| Collective | Four exchanges (honest, poisoned, tampered, meter id), bulletins accepted or excluded, aggregate, tighten-only table, noise multipliers, peer signatures, exchange log | none | replay: `shahid.collective.run` is deterministic without console events | all four exchanges as recorded runs (no events from an operator session) |
| Evaluation | Labelled episodes, coverage, false and missed outages, confusion | none | results (`*_eval.json`) | yes, with the "SIMULATION EVALUATION" banner; the constructed day says it measures nothing |
| Top bar | Jump search (meter id, group number, hh:mm) | none | replay | jump box, the console's three forms |
| Top bar | Present mode, chain chip | Present, decision-log chip | keep | kept |
| Sidebar | Scenario, replay time, Step, Next event, Play, speed | all | keep | kept |
| Sidebar | Operator name, Reset session, Export shift report | none | session | named on the Audit page with the link |
| Sidebar: Live injection | Base day, event, start, duration, up to four events | none | engine | the Inject panel, when the page is served by `stage/serve.py`: the same engine (`shahid.live`), base day `calm`; elsewhere the panel gives the command |
| Video slides | "Same alarm, opposite answers" (outage? send a crew / data lost? send no crew) | the intro headline | story | "How it works" page opens with it |
| Video slides | The trust layer: meters, concentrators, transformer meter, evidence, two causes, verdict, escalation table, log | the film (pictures, no diagram) | story | "How it works" diagram, each box links to its page |
| Video slides | Honest failures: `feeder_outage` (confident wrong verdict), `both_at_once` (outage missed) | the days were there, unmarked | replay (the days' own `shows` text and records) | "Results" page: both failures with their records, a button opens each day |
| Video slides | A naive rule against SHAHID on the held-out urban test weeks (decides, false outages, missed outages) | none | results: `results/studies/classifier_comparison/summary.json` (CLF-03, CLF-07) | bars and counters, every figure read from the file |

## What stays only in the console, and why
The console writes; the stage shows. Approve, Override, Defer and Escalate append to a hash-chained operator log.
Trust measures that log (approval times, overrides, trust flags). Each needs
the running console: a copy in the browser would be a second implementation that no check covers. The stage
names each one where the console shows it, with a link (`?scenario=...&cursor=...&view=...`).
