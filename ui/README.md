# Operator console (preview)

The operator screen proposed in Section V-C of the paper (decisions 0006 and 0007 in
`docs/process/decisions/`). It replays **SIMULATED** days from stored simulations. It is not deployed,
not real-time, and no operator has used or validated it.

```bash
pip install streamlit==1.65.0          # Altair comes with it
python -m shahid.demo_day              # replays the scenarios (already committed in results/demo)
python -m shahid.demo_eval             # simulation outcomes for the evaluation and trust views
streamlit run ui/app.py                # from the repository root (ui/dashboard.py also works); binds to localhost
```

## Design

A dark "neon" skin on the ISA-101 high-performance HMI principle, and where the two meet: surfaces still
carry no hue (one blue-grey background with a slight gradient of its own shade, translucent cards over it),
and saturation still marks state only: outage rose, uncertain amber, communication failure cyan, a verified
chain green. The neon is that state colour given off as light: a glow on a decided verdict card (the
strongest), along the verdict edge of a KPI tile (softer) and around a chip (the faintest), never on a surface
that carries no state. One point bends the principle, and it is stated here rather than hidden: cyan is also
the one interaction colour (selection, focus, primary buttons), so the selected item and the
communication-failure class share a hue. That is why every verdict also keeps its glyph and its coloured left
edge: no state is told by hue alone. Text colours meet WCAG AA contrast on every surface. The amber SIMULATED
banner and the LINK chip are never toned down; the chip breathes slowly, and stops when the system asks for
reduced motion. Every number on screen goes through the `fmt_*` formatters in `ui/theme.py` (checked by a test), and the
evidence strength (the detector's posterior: a score from 0 to 1, not a frequency) reads ">0.999" or
"<0.001" at the ends; the explanation text uses the same rule
(`shahid.explain.shown_p`), so no rounded 1.0 reads as certain, and a missing or out-of-range value
reads "—". Values come from `results/demo/*.json` and `ui/operator_log.jsonl` at render time.

All styling sits in one stylesheet, `theme.CSS` in `ui/theme.py`, scoped to the keyed containers
(`st-key-…` classes); the panels carry no style tags. It defines the palette, a type scale and three
elevation levels as CSS variables. Every panel opens with the same section header (icon tile, title,
optional count chip, hairline rule), and empty states share one card. Cards are translucent without blur;
frosted glass (blur) is kept for where content moves beneath: the top bar, the sidebar, pop-overs and chart
tooltips, with a solid fallback where the browser lacks `backdrop-filter`. The verdict glow marks only a
decided verdict card, never a forming group. Charts share one frame (`theme.chart_base`: transparent, a
quiet grid, no axis lines); lines run smoothly between the samples without overshooting one, the transformer
line and the hypothesis carry a soft wider copy of themselves as glow, filled areas fade downward, and the
abstention share is the one ring (`theme.ring`). Nothing scrolls sideways: the queue tabs wrap onto further
rows, and in a narrow window the two-column views and the top bar stack and the KPI tiles go three to a row.
A view fades in when it opens; with reduced motion it does not. The Present switch enlarges the type through
the same stylesheet. Text is
set in Inter, with JetBrains Mono for timestamps, hashes and probabilities: `.streamlit/config.toml`
loads both from Google Fonts when the machine is online, which also reaches the tables and charts;
offline the console falls back to the system font (Segoe UI on Windows) and the bundled icon font.

## Scenarios (`configs/demo_scenarios.yaml`)

One simulated June day on the development grid, frozen detector, 15 days of simulated history. Each
scenario opens at its own replay time (`default_cursor`).

| Scenario | Injected event | What the replay shows |
|---|---|---|
| `showcase` | constructed day (A-UI-SHOWCASE): five events, so every queue has items | largest-feeder outage decided; concentrator failure decided as a communication failure; midday outage of an eight-meter feeder abstained; two-meter data loss decided; one-meter data loss abstained |
| `calm` | none; ordinary random data loss | tiny silent groups, mostly abstained and sent to a person |
| `feeder_outage` | outage of the largest feeder at 10:00 | a confident wrong verdict by the frozen detector: a delayed large consumer joined the outage group (LIMITATIONS item 12); policy v1.2's guard sends the group to a person because the evidence fits neither cause |
| `feeder_outage_morning` | the same outage at 06:00 | decided correctly; added after the 10:00 replay, as its description says |
| `concentrator_comms` | a data concentrator fails at 14:00 | decided correctly and handled provisionally; the re-check runs from the silence onset (policy v1.2m) and closes the item once more than half of its meters' readings have arrived and their energy does not show a power cut (rule E2), otherwise sends it to a person |
| `both_at_once` | outage and communication failure at once | the merged group called a communication failure: the documented missed outage |
| `midday_pv` | doubled PV; outage at 13:00, communication failure at 15:00 | both abstained; a one-meter data loss called an outage (base-rate effect) |
| `small_group` | outage of a two-meter line at 09:00 | decided correctly here |
| `all_paths` | **constructed day (T29, A-UI-ALLPATHS), not a typical day and not evidence**: a nine-meter data loss, a 33-meter feeder outage, the largest-feeder outage, a seven-meter feeder outage, a 35-meter zone silent with no energy in its stored readings, a concentrator failure, short and long one-meter silences, a replaying meter, a frozen transformer meter and a transformer meter that stops with its meters; weekly review with one replaying and one frozen meter | every route the simulator can produce on this day fires once on one day so that a juror can click through all of them: R1, R2, R3 then E-closed, R3 then E2, R5, G1, A1-integrity, W-watch then W-closed or W-escalated, U-witness-unsupported, U-upstream, and the Meter health lane (H5 and H4). Not produced: R4, E1, W-outage-watch and its outcomes (no event type of the simulator gives them on this day). It carries no outcomes file: the Evaluation toggle says so and the Trust panel never counts it |
| `surge_or_bad_reading` | **constructed day (SURGEDAY, A-UI-SURGEDAY), not a typical day and not evidence**: one meter's readings ten times too high for an hour from 14:00 (a decimal-shift fault), and eight customers using three times their usual energy for an hour from 18:00 (a demand surge, not a voltage transient); runtime key `consistency` on | the bad reading breaks the balance (the meters report more energy than the transformer delivered) and consistency rule V2 flags it in the Runtime flags lane, a flag and never a verdict; the surge keeps the balance, because the transformer meter sees that energy too, so nothing is flagged; neither event silences a meter, so neither gets a verdict, and the day keeps the calm day's small silent groups; a negative result, kept: one of the calm day's small silent groups, a communication failure at 14:45, falls in the hour of the bad reading, and the inflated reading tips the detector to a confident wrong outage verdict (route W-outage-watch); the watch still hands it to a person at the same time as on the calm day, and nothing is dispatched; the V2 flag covers the same intervals, but the detector does not read it and the console does not link the two; no outcomes file, so the Trust panel never counts it; a path, never a rate |

The console runs the policy as it was measured. The stored replay (`results/demo/<scenario>.json`) keeps, per
interval and meter, when the reading arrived (`arrival`) and the energy it carried (`energy`, `null` if it never
arrived), so the re-check sees the delivered readings with their energy: rule E2 (a delivered backlog shows no
power) can fire, and a watched outage verdict closes only when every meter delivered a reading with energy. The
console label says so (profile `v1_2m`, development-only; first independent check: scenario-1 variants). Every
re-check that closed or escalated an item by the end of the replayed day is also a chained entry (`kind: recheck`)
of the scenario's decision log, written by `shahid.demo_day`; the console shows that logged outcome once the replay
time reaches its `at`, and computes it live before. The explanation in the detail view is
built from the verdict record and its policy v1.2 route (`shahid.explain.explain_policy`, templates only), and the
demo logs carry that same route; a net-export group is described in words, never as a negative energy.

**Meter health lane (T28).** A fourth lane beside Provisional, Audit and Supervisor, never merged into the three queues. `shahid.demo_day` runs the weekly meter-health review of protocol 12 once per replay, as the review of the previous week available from 00:00 (A-MH-REVIEW), over the 7 full days before the replayed day, and stores the findings in the replay (`meter_health`) and as chained `kind: meter_health` entries of the decision log. Each lane item carries the template text of `configs/p12_monitor.yaml` (I6) and who decides: a replay finding (R1_REPLAY, class H5) says "investigator only" and marks every silent group that contains the meter, which then routes to A1-integrity; M_LOW (H4 or H5) goes to a person and sets no flag; M_HIGH and R2_FROZEN (H4) read "maintenance ticket proposed". The lane is read-only: nothing is written to the outbox, no route of any other group changes, and nothing dispatches a crew or acts on a customer (I5). **M1 and M2 are not run:** they standardise each meter on its own training weeks, which `results/p12/` does not store and the 15-day demo world cannot hold (and no threshold is re-selected, I3); only rules R1 and R2 run. The committed days have no finding (a result, not a defect: no fault is injected into them); the all-paths day injects one.

**Runtime-hook lanes.** Two optional lanes, Planned work and Runtime flags, appear only when they hold an item, so the committed days show exactly the tabs above. They are filled through the runtime-hook seam (`shahid/runtime_hooks.py`; hook modules in `shahid/hooks/`: `t42_outbox` writes outbox tickets, `t43_consistency` fills Planned work (rule P-planned-work) and Runtime flags (kind `consistency`, rules V1 and V2), `t44_drift` fills Runtime flags (kind `drift_flag`) on a world with enough history, never on the committed 15-day days; only the constructed day `surge_or_bad_reading` (SURGEDAY) carries a runtime config (`consistency`), so these lanes stay hidden on every other committed day. The tests (`tests/test_t43_consistency.py`, `tests/test_t44_drift.py`) write a day with a `runtime` config into a temporary folder and load it in the console state; adding a `runtime` key to an existing scenario of `configs/demo_scenarios.yaml` would change its stamped day under `results/demo/` (I7), and the drift flag needs a longer world than any committed day): a hook may send a group to a person under a rule of `configs/runtime_routes.yaml` (queue `planned`, inform only) and may chain flags of its own kinds in the decision log. The console applies the same hook route as the logged one (`state._routed`), and loads a hook flag into its lane, never as a verdict. A flag never changes a route; a hook route is always handled by a person, never replaces the integrity, fits-neither or no-verdict routes or any route of a communication verdict (a communication verdict keeps its route, its re-check and its escalation), never uses the provisional or comms lane, carries only the route keys and urgencies the seam lists, and names no dispatch, disconnection or automatic closure (a word list, so it catches those words only; I5); the drift flag reads only readings that had arrived by 00:00 of the replayed day; a hook gets copies of everything it is given (the verdict record, group, route, inputs and context, and read-only copies of the arrays), so an edit in place changes nothing. A hook route may replace the one-hour watch of a small group that is not a communication verdict; that group then goes to a person at once.

The showcase day and the all-paths day exercise every part of the screen. They are not typical days, and their verdicts are not
results.

**Witness check and the all-paths day (T29).** `shahid.demo_day` runs the witness check (`shahid/witness.py`, protocol 11 addendum F; development-only, no measured detection rate) on every silent group, on the series the replay holds and the group's own unrounded `gap0`, and stores the result in the record (`record.witness`) before the route is chosen. On every committed day the status is `ok` and no route changes; only the new `witness` and `gap0` fields and the stamps differ. A transformer meter that is missing, frozen or implausibly low gives route `U-witness-unsupported`; one that stops together with its meters gives `U-upstream`. In both the verdict is withheld (`route.verdict_withheld`): the console calls the group **Unsupported** or **Upstream item** in neutral grey, in the card, the feed, the queue rows, the network, the Trace bands and the shift report, and shows no cause, no evidence strength, no balance or expected-energy figure and no alternative cause, also while the evidence is still forming (`state.shown`, `state.withheld`). An unsupported item sits in the Uncertain queue and an upstream item in the Outage queue, immediately, for a person; nothing is dispatched and no customer is contacted (I5). The scenario keys `witness_fault` (a list of `{mode: frozen|missing, hour, duration_steps}` applied to the OBSERVED transformer series only; truth and meters are untouched, no random draw, default off) and `inject` (the protocol 12 meter injectors, `hour` counted from the start of the replayed day and may be negative) exist for this day only. A replaying meter must replay inside the seven days before the replayed day to be found by that day's review.

## Views

- Top bar: grid and detector chips, scenario, replay window, speed and clock, the amber `LINK: SIMULATED REPLAY` chip,
  chain state, jump-search (meter id such as `m042`, group number or `hh:mm`) and the presentation
  toggle. "SIMULATED DATA — Phase 1/2 prototype, not a deployed system." stays visible.
- Icon rail: Situation, Queues, Network, Trace, Audit, Trust, Collective, and Evaluation (only with its toggle).
- Collective (T41): one exchange of the sharing protocol between three simulated nodes (`shahid.collective`): the
  bulletins the coordinator accepted or excluded and why, whether the median was published, what each node took
  tighten-only (coordinates widened, none narrowed) and the hash-chained exchange log. Four exchanges: all honest,
  a member with a valid key sending narrowed parameters, a bulletin altered after signing, a bulletin carrying a
  meter id. Files go to `ui/collective/` (git-ignored). A demonstration, never a measurement.
  Failure signatures from peers (EVENTS, `shahid.signatures`): the console's node shares its operator's approvals
  and overrides of outages and communication failures (cause, decision lead, size class only), the two other nodes
  share fixed SIMULATED placeholders, and an excluded bulletin's signatures are not counted. After an exchange the
  item detail adds one template sentence with the peers' confirmed events of the same size class and lead:
  context for the person, never a change to the verdict, its route or its re-check. It is labelled SIMULATED, is
  not shown for a withheld verdict, and a fast approval does not count as a confirmation.
- Situation, the landing view:
  - six KPI tiles: queue counts, abstention share, median decision latency with its IQR, and meters
    reporting. Deltas compare with one hour earlier (A-UI-DELTA);
  - the grid balance: transformer, reporting meters, and a dotted "if only data were lost" line (reporting
    plus the group's expected energy), with the gap shaded;
  - a rail with the abstention gauge, the verdict matrix, open-item evidence strength (a score, not a
    frequency; not validated accuracy) and a tick bar of today's decisions;
  - the event feed, newest first, and the selected item's evidence card or a grid-health card.
- Evidence card: expected against visible energy with their spreads, the evidence strength for a
  communication failure on its band (a score from 0 to 1, not a frequency: the likelihood ratio of the two
  causes combined with the prior; hidden when the verdict is withheld), the explanation from
  `shahid.explain` (it gives the strength, the abstention band for an abstained group, and what would change
  the call: the unexplained energy at which detect.score crosses a band edge, searched only up to the
  balance guard; T30), the rule, the action line (who acts: automatic, watch or a person; the route's own
  action text, verbatim; for a route handled automatically the ticket kind `shahid.outbox.kind_for` gives it,
  with the note that the replay sends it nowhere; after the re-check, closed or handed to a person;
  `tests/test_ui_action_line.py`), and the resolution-limit warning. The actions Approve,
  Override (with a reason), Defer and Escalate each enter the hash-chained operator log with the time
  taken. Override, Defer and Escalate need a reason, and Override also records the replacement cause.
  Escalate moves the item to a supervisor lane (a tab in Queues); the console never dispatches a crew or
  disconnects a customer.
- Queues: outages awaiting approval, uncertain cases and unconfirmed communication failures, never
  merged, plus the random audit sample. A selected row shows its balance chart.
- Network: the SimBench LV network at real bus coordinates. Meters are sized by previous-day energy and
  coloured by state; rooftop PV is ringed; the selected group glows. The tooltip shows meter, feeder, PV,
  lag and last voltage.
- Trace: the balance chart full size, with a group selector.
- Audit: chain state, the head anchor (entry count and head hash), the operator log, verification and a
  tamper test on a copy. The chain alone proves that no entry was edited in place; only the anchor also
  reveals a deleted tail, a deleted log or a rewrite from the start, and until an anchor exists the screen
  says so. A corrupted operator log shows a banner instead of an error.
- Trust: approval times with fast approvals flagged, the audit sample (T34: 20% of automatic closures, that is
  comms verdicts handled automatically plus groups the re-check or the watch closed; never a withheld group) and
  the override count. Two flags are written into the operator log and counted here: `approved_fits_neither`
  (an approval of a G1 item) and `override_strong` (an override of evidence strength shown as >0.999 or <0.001,
  or of a decided cause whose balance is at or beyond the measured resolution limit); never for a withheld
  group. Selecting an item writes an `OPENED` entry (no reason, not a decision), so approval time starts from a
  logged event; `oplog.append_action` demands the same reasons as the console. The track
  record and the override outcomes use simulated truth, so they sit behind an explicit switch labelled
  "evaluation only: uses simulated truth, never shown to an operator" (decision 0007).
- Simulation evaluation: verdicts against simulation labels, behind its own toggle and outside the
  operator path.

## Sidebar

- Scenario, with what the day demonstrates.
- Replay: time as HH:MM; Step, Next event, and Play at 0.5–4 s per interval. Scenario and replay time stay
  in the URL, for example `?scenario=feeder_outage_morning&cursor=06:30`.
- Session: operator name; Reset session moves `ui/operator_log.jsonl` (not tracked) to a dated archive, and the
  new session's first entry records the archived log's head hash. Nothing is deleted.
- Evaluation toggle (decision 0007) and About.
- Live injection (T40): see below.
- Export shift report: the replayed day, open queues, operator actions and chain head hash, in Markdown.

Presentation mode (top bar) is a recording aid: it enlarges type and disables the evaluation toggle.

## Live injection (T40)

The sidebar expander "Live injection" recomputes one simulated day on demand. Pick a base day (default `calm`),
an event (outage of a feeder, a data concentrator that fails, or one meter that stops sending data), its start
on the 15-minute grid and its duration, then press "Inject and decide"; "Add" collects up to four events for
one day. `shahid.live` appends the events to the base scenario and runs exactly the pipeline of
`shahid.demo_day`: simulate, observe, frozen detector, policy v1.2 (profile v1_2m), template explanation,
hash-chained log. The console then opens the new day as scenario `live`, at the decision time of the first
event, under a LIVE INJECTION · SIMULATED banner.

- The detector reads only the simulated meter and transformer readings; the injection is stored beside the
  replay, for the banner and the sidebar list only (`tests/test_live.py`).
- Injecting the event of `feeder_outage` into `calm` reproduces the stored `feeder_outage` replay value for
  value (`tests/test_live.py`): live mode runs the measured pipeline, not a copy of it.
- Output goes to `ui/live/` (git-ignored), never `results/`. A live day reports no rate and adds no ledger row:
  it is a demonstration. It is not real-time data either: "live" means computed now from an injected
  simulated event.
- The first injection after the console starts loads the simulator and takes longer; later ones take a few
  seconds. Without `cache/` (a fresh clone) the first one also builds the simulated world.
- **What the console accepts.** An event must last at least 2 intervals (30 minutes) and start at 22:30 or
  earlier. The frozen detector decides no group for a shorter event, and none for an onset later than 22:30, because
  a decision needs 6 intervals of readings after the onset (K = 2 and L_max = 4 in `results/detector_params.json`,
  which `shahid.live.validate` reads; nothing is typed in). Without this guard the day would show nothing. An event
  outside the limits is refused with one sentence under the form, for example "The detector decides no event that
  starts after 22:30 on the replayed day (it needs 6 intervals of readings from the start of an event to the end of
  the day): start the event at 22:30 or earlier." or "The event must last at least 2 intervals (30 minutes): a
  shorter silence is not a silent group, so the detector would show nothing."; nothing is simulated. The limit is
  a limit of the frozen detector (`shahid/detect.py`), not of the network.
- **If the computation fails** (`shahid.live.run` raises for any reason), the console shows "The live day could not
  be computed. The stored days are unchanged: pick another event, or open a stored day." and stays usable; the
  traceback is printed to the terminal that started the console (stderr), so a bug is not hidden (`tests/test_ui_live_guard.py`).
- The same injection from the command line: `python -m shahid.live calm outage:feeder=3@10:00+8`
  (`comms:concentrator=C@HH:MM+N`, `comms:meter=M@HH:MM+N`; N in 15-minute intervals).

## 3D stage for the pitch

[stage/README.md](../stage/README.md) builds SHAHID Stage, a 3D, offline, one-file view of the same committed replays,
exported through this console's display logic (`ui/state.py`), so it shows what the console shows and decides nothing.

When the page has been built, the sidebar shows **Open in the 3D stage** under the replay controls. It opens the stage
in a new tab, paused at the console's day and replay time, without the opening film. The build writes a copy to
`ui/static/shahid-stage.html` (not tracked), and Streamlit serves that folder at `app/static/`
(`enableStaticServing` in `.streamlit/config.toml`). Without the file there is no button; a live injection has none
either, since the built page holds the stored days only. `tests/test_ui_stage_link.py` tests the button.

The stage carries this console's views as pages behind the same icon rail (Situation, Queues, Network, Trace, Audit,
Trust, Collective, Evaluation), filled by the panels' own code (`stage/pages_export.py`), plus two story pages (How it
works, Results). What needs a person's action stays here: approve, override, defer, escalate, the operator log, the
trust measures taken from it and the shift report. Live injection works in both: `python stage/serve.py` serves the
stage with the same engine (`shahid.live`), and writes the day to the same `ui/live/`. The stage's pages link back to this console at the
same day, replay time and view (`?scenario=&cursor=&view=`). `stage/COMPARISON.md` compares the two feature by feature.

## Web demo (no install, offline)

[`web/shahid_demo.html`](../web/shahid_demo.html) is one self-contained page: open it in any browser, with no Python,
no server and no network (its Content-Security-Policy forbids every outside request). It shows the same stored
SIMULATED days as this console, in four tabs:

- **Watch a day** replays a stored day on an animated 3D city map, the full width of the page: one street per
  feeder, a building per meter, the concentrator masts, the substation's transformer meter and the utility's data
  center. From the stored files: whether each building's reading has arrived (its roof), the silent groups and
  their verdicts (coloured roofs), and the transformer reading. Decoration only: the street layout, building
  heights, parks, cars, lit windows, day and night, the moving lights of power and data, and the eased motion
  between two 15-minute steps (fades and glows only; every state shown at a step is the stored one).
  A line under the map says what is happening and opens the evidence. Below the map, a chart of the transformer meter against the sum of the reporting
  meters, each silent group as it forms and is decided, its explanation, the energy balance behind it and its
  decision-log entry. A what-if slider shows how the evidence strength would move if the transformer had seen
  more or less energy (an illustration of the formula, not a stored verdict).
- **Break the grid** lets the visitor pick a power cut on any feeder, a concentrator failure or a one-meter data
  loss, at one of a fixed set of hours. Each choice is a day precomputed by `shahid.live.run` (the Live injection
  pipeline above, frozen detector), stored in `ui/web/attacks.json` with its command and commit. On the map, the event itself is drawn (a cut street
  goes dark, a failed concentrator gets a red cross); SHAHID never sees it. The page shows
  whether the verdict matched the injected cause, abstained, was withheld, or was wrong; a wrong verdict that the
  policy guard sent to a person says so.
- **Try to cheat the log** recomputes the SHA-256 hash chain of a stored decision log in the browser; editing,
  deleting or cutting an entry breaks the chain at that entry.
- **How it works** repeats the README results table and how the page was built.

The page decides nothing: every verdict, record and log line is copied from `results/demo/` and
`ui/web/attacks.json`. The hash check and the evidence-strength formula run in JavaScript (`ui/web/core.js`);
`tests/test_web_demo.py` checks them against `shahid.explain.verify_log_ex`, `ui.state.meter_view` and the stored
posteriors with Node, when Node is installed. Rebuild after any change to `ui/web/` or the README results table:

```bash
python -m shahid.web_demo precompute   # the attack library (heavy: one simulated day per event, SHAHID_WORKERS)
python -m shahid.web_demo build        # writes web/shahid_demo.html; deterministic, checked by a test
python -m shahid.web_demo screenshot   # docs/figures/web_demo.png, the README figure (headless Chrome or Edge)
```

Deep links: `#view=attack&attack=cut-f3-10`, `#day=feeder_outage_morning&t=27&g=5`, `#view=audit&tamper=edit`.
