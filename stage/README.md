# SHAHID Stage: the replayed days in 3D

A presentation view of the committed demo days (`results/demo/`), for the live pitch. One HTML file that opens
offline in any recent browser: the simulated low-voltage network in 3D, the transformer meter as the witness, energy
flowing out of the transformer, a data ping for every reading that arrives, and a glowing column over every meter that
has gone silent, in the colour of the class the console shows. Everything is SIMULATED.

It computes nothing. `stage/export.py` reads each replay through the operator console's own logic (`ui/state.py`),
so at every replay time the stage shows the same class, evidence and route as the console, and a verdict, route or
explanation appears only once the console would show it. Explanations are the console's template text, unchanged
(I6). The event configuration (the replay's `stamp`) is not exported; the day's description and its `shows` list are, as in the console, and they name the planted events: present in Present mode (P), which hides that panel, so the audience does not read the answer before the witness decides. `tests/test_stage_export.py` and the browser check below test the rest. The operator console
(`ui/app.py`) stays the working tool: operator actions (approve, override, defer, escalate), the operator log, the
trust measures taken from it, the shift report and live injection are there; the stage's pages name them and link to
the console. `COMPARISON.md` lists, feature by feature, what the console shows and what the stage shows.

## Build

```bash
python stage/export.py          # stage/data/scenarios.js from results/demo (project venv), about 2 minutes
python stage/icons.py           # only when the icon list changes: src/icons.js from the console's icon font (needs brotli)
cd stage && npm install         # three.js and esbuild
node build.mjs                  # stage/dist/shahid-stage.html, and a copy in ui/static/ for the console
```

The copy in `ui/static/` is what the console's **Open in the 3D stage** button opens (`ui/README.md`): the same day,
paused at the console's replay time (`?s=<day>&t=<interval>`), without the film. Rebuild after any change to the
replays, so the console never links to a stale stage.

## Check in a browser

```bash
python stage/expect.py          # stage/data/expected.json, from the console's code only (project venv)
python stage/check_ui.py        # any Python with Playwright and Edge or Chromium; exit 0 = no difference
```

`expect.py` computes what the console shows (`ui/state.py`, `ui/panels/*.py`, `ui/theme.py`), without the
exporters. `check_ui.py` opens the built page and, for every day and every replay time, compares the clock, the four
tiles, the class colour of every house, the group labels and the case card of every visible group (class, energy
figures, evidence strength, authority line, explanation, the last two only once the verdict is final). It then plays
each day twice, the second time after a rewind, and checks the captions and the Next event stops. Last, it steps the
opening film through every frame its data panel is on screen: each count shown must be the console's "meters
reporting" tile at the clock shown, the clock must pass every replay time in order, and the curve must rank its points
as the console's counts rank them. Then the picture: every animated value stays a finite number through the end of
every shock wave and ping, no frame is black while the showcase day plays on the GPU, and no label that is shown sits
under a panel or the caption (labels under one fade out; the check also moves the case card over a label to prove
it). Then the pages: every rail button opens its page; at every sixth replay time of every day, and at every onset
and decision, the Situation tiles, event feed, verdict matrix and abstention ring, every queue lane with its rows, the
Trace chart's "if only data were lost" line and the item detail of every visible group (title, meta strip, notes,
log-odds line, alternative cause, action line, explanation), with every queue column under its header; per day the decision log's entries and verdict, its tamper test and
the evaluation; once the held-out comparison against the results file, the four collective exchanges (run again) and
eleven jump searches against `state.jump`. Any page or console error fails it.

Without network access, copy a `three` package into `stage/node_modules/` and point the `ESBUILD` environment
variable at an esbuild executable. `data/`, `dist/` and `node_modules/` are generated and not tracked.

## Use

Open `stage/dist/shahid-stage.html` and press "Enter the replay": the ring that hangs over the network lays itself
round it (the witness horizon), the camera comes down to the whole network and the day plays, the camera drifting
slowly while it plays. Keys: Space play or pause, Right and Left one interval, N next event, F camera follows new
silent groups, P present mode, O overview. Click a house or a label for the case card: the witness gauge (unexplained
energy against the two hypotheses), the evidence strength with the abstention band, who decides, and the explanation.
A meter that falls silent, or whose group gets its verdict, sends out a shock wave in the colour of its class.
URL options: `#<page>` (such as `#queues`) opens that page with no film over it, `?s=<scenario>` picks the day, `?t=<interval>` opens paused at that interval, `?auto` skips the
opening, `?lite` turns off bloom, shadows and glass blur for a slow machine or projector. With reduced motion set in
the operating system the camera does not drift and the panels do not animate.

## Pages: the console's views

The icon rail on the left is the console's (same icons, drawn from its font by `stage/icons.py`, same order):
Situation, Queues, Network, Trace, Audit, Trust, Collective and Evaluation, then two story pages, How it works and
Results. Network is the 3D scene; every other button opens a page over the dimmed scene, at the same replay time:
play, step or scrub the timeline and the page follows. The address keeps the page (`#queues`, `#trace`, ...), and the
jump box in the top bar takes the console's three forms (a meter id `m042`, a group number `7`, a time `10:15`).

- **Situation**: the six KPI tiles (with the one-hour deltas and sparklines), the grid balance, the event feed, the
  abstention ring, the verdict matrix, the open-item evidence strength, the decisions bar, and the item detail or grid
  health.
- **Queues**: the three queues, never merged, and the lanes beside them (provisional, audit sample, supervisor, meter
  health, and planned work and runtime flags when they hold an item), with the console's columns and captions; a row
  opens the item detail and its grid balance.
- **Trace**: the grid balance with the "if only data were lost" line of the chosen group, the gap, the onset-to-verdict
  bands and the verdict triangles.
- **Item detail** (Situation, Queues, Trace): expected against visible energy with their spreads, the evidence strength
  on the abstention band with the prior and log-likelihood ratio, the explanation, the alternative cause, the meta strip
  (onset, decided, handled, rule), the re-check notes and the resolution warning. Approve, Override, Defer and Escalate
  are listed with their rules and a link: the console records them.
- **Audit**: the day's decision log (`results/demo/<day>_log.jsonl`) entry by entry, the verifier's verdict and its
  anchor, and a tamper test run when the page is built (one entry of a copy edited, the same verifier finds it).
- **Trust**: the track record per verdict class behind the evaluation switch, the audit sample, and what the operator
  log measures (overrides, trust flags, approval times), with the link.
- **Collective**: the four exchanges of the sharing protocol, run by `shahid.collective` when the page is built as a
  fresh console runs them (no confirmed events yet): bulletins accepted or excluded, aggregate, tighten-only receipts,
  noise multipliers, peer signatures, the exchange log's verdict.
- **Evaluation**: behind its switch and banner (decision 0007), the day's labelled episodes and confusion table; a day
  without outcomes says so.
- **How it works**: the two answers to one alarm, the trust layer as a diagram (each box opens its page), what SHAHID
  never does, and a guided tour that sets the day, time and page for each step of the demo video.
- **Results**: the naive share rule against SHAHID on the held-out urban test weeks, every figure read from
  `results/studies/classifier_comparison/summary.json` (ledger CLF-03, CLF-07) with its source line, and the documented
  failures (`feeder_outage`, `both_at_once`, `midday_pv`) with a button that opens each day.

The links to the console work when the stage is opened from it (`/app/static/shahid-stage.html`): they open the
console at the same day, replay time and view (`?scenario=&cursor=&view=`). Opened as a file, the page says how to
start the console instead.

## Opening film

Before the landing page, a film of about fourteen seconds (`src/film.js`, drawn live, no video file) flies over an
illustrated smart city, framed by letterbox bars, a vignette and a fine grain, in four acts:

- **The city.** The streets light up from the substation and every roof sends its meter's reading. A holographic panel
  plots the meters reporting through the showcase day, drawn as the film runs, with the count and the clock at its
  tip. It is the one panel with data: the console's "meters reporting" tile of that SIMULATED replay (`trace` in
  `data/scenarios.js`), labelled so, with no cause named.
- **The silence.** One street's meters go quiet (their readings stop; the buildings are left as they are, so the film
  does not answer the question) and an amber dashed outline marks it. A second panel, marked "schematic, not data",
  shows the two causes as two traces: if power was lost the transformer meter drops with the reporting meters; if only
  data was lost it keeps counting, and the gap opens.
- **The witness.** The transformer meter at the street's corner wakes (beam, ring, measuring sweeps), an arc of energy
  crosses the roofs from the substation to it, and the camera comes down its street. A third schematic panel shows
  the witness gauge: the unexplained energy R moves between "power lost: R near 0" and "only data lost: R near M" and
  settles on neither.
- **The title.** The camera pulls back to the ring, the bars open, and SHAHID, the witness, follows. It then
  dissolves into the landing page.

The city is procedural and carries an "illustration, SIMULATED" tag. The captions:

1. A smart city listens to its meters.
2. Every home reports every fifteen minutes.
3. A street goes silent. Power lost, or only data?
4. Each cause leaves its own trace at the transformer.
5. Its transformer meter still counts the energy.
6. SHAHID weighs the evidence. It never sends a crew.

Skip it with the button or Esc, Enter, Space or S (while it plays, keys do nothing else). It does not play with `?t`,
`?auto`, `?lite`, `?nofilm` or reduced motion. `?film=<seconds>` freezes it at that time, for review. Every frame
depends only on the film's clock, so a slow machine drops frames but keeps the timing. Before the clock starts, the
page compiles every shader and draws one frame of the film and one of the landing page (about a second of dark
screen on a laptop GPU), so the first second and the dissolve are not cut short. No light in the film flashes: the
transformer's light swells and breathes slowly, and the arc crackles in its thin lines only, never in brightness.

Colours: the class colours are the console's (`ui/theme.py`); a meter that reports is periwinkle, apart from the grey
of a withheld verdict, and the energy flow is white-violet, apart from the amber of an uncertain group. The blue and
violet of sky, ring and cables carry no meaning. `check_ui.py` checks both.
