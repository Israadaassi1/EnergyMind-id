# SHAHID Stage: the replayed days in 3D

A presentation view of the committed demo days (`results/demo/`), for the live pitch. One HTML file that opens
offline in any recent browser: the simulated low-voltage network in 3D, the transformer meter as the witness, energy
flowing out of the transformer, a data ping for every reading that arrives, and a glowing column over every meter that
has gone silent, in the colour of the class the console shows. Everything is SIMULATED.

Opened from disk or from the console it computes nothing. `stage/export.py` reads each replay through the operator console's own logic (`ui/state.py`),
so at every replay time the stage shows the same class, evidence and route as the console, and a verdict, route or
explanation appears only once the console would show it. Explanations are the console's template text, unchanged
(I6). The event configuration (the replay's `stamp`) is not exported; the day's description and its `shows` list are, as in the console, and they name the planted events: present in Present mode (P), which hides that panel, so the audience does not read the answer before the witness decides. `tests/test_stage_export.py` and the browser check below test the rest. The operator console
(`ui/app.py`) stays the working tool: operator actions (approve, override, defer, escalate), the operator log, the
trust measures taken from it and the shift report are there; the stage's pages name them and link to
the console. Live injection works in both: see the next section. `COMPARISON.md` lists, feature by feature, what the console shows and what the stage shows.

## Live injection: let the jury choose what fails

```bash
python stage/serve.py           # project environment; it opens in the browser (Ctrl+C stops it)
```

Build the page first (below). Press **Inject** at the top of the icon rail or in the top bar, or the key I; `?inject` in the address opens the panel
at once, without the film. Choose what fails (a feeder loses power, a data concentrator fails, or one meter stops sending
data), where (a list, or a click on a house: white rings mark the houses that will be hit) and when; **Add another** puts
up to four events on one day. Four examples fill the form in one click. After **Inject**, the day is simulated again with the events,
the frozen detector decides, and the day plays from just before the first event. The panel sets what was injected
beside what SHAHID says, right or wrong, and says nothing before the replay reaches the decision.

- **Nothing is written twice.** `serve.py` calls `shahid.live`, the engine of the console's Live injection
  (`ui/README.md`), and exports the day with the code of the stored days. The limits of the form come from the engine. The
  detector reads the simulated readings only; it is never told what was injected.
- **It is a demonstration, SIMULATED:** one computed day, not real-time data and not a measure of accuracy. Nothing is
  written in `results/`; the day goes to `ui/live/` (git-ignored), so the console shows it too.
- **Two of the four examples go wrong on purpose.** "Both at once" and "A hard case" are the documented failures of the
  stored days `both_at_once` and `feeder_outage` made live: the power cut is called a loss of data, and the panel says so.
  Tell the jury before you press them.
- **Time.** At the start the server computes one day to load the simulator (about 20 seconds; the terminal then prints
  "ready for live injection"). After that an injection takes about five seconds. Start it before the jury arrives.
- **This computer only.** The server listens on `127.0.0.1` (port `8601`, or `--port`), answers only its own page, and runs one injection at a time.
- **If it fails,** the panel says so in one sentence and the stored days stay usable; the error is in the terminal. The
  console's own Live injection is the fallback. Opened from disk or from the console, the stage is the replay alone and
  the panel gives the command above.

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
python stage/check_live.py      # live injection; needs Playwright in the project environment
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
eleven jump searches against `state.jump`. Last, the fit: at eight window sizes (every day at `1536 x 730`, the
usable window of a `1920 x 1080` laptop at 125 %; three days at the others, `1100 x 900` to `2560 x 1290`), every page,
queue, item tab, exchange and list page must not scroll, cut or push anything out of its
panel, and turning the pages of a list must show each of its rows exactly once; at a phone and a tablet size nothing may
need sideways scrolling. Any page or console error fails it.

`check_live.py` starts the server in its own process and uses the panel as a visitor does: an example, a click on a house,
then four events on one day. The panel must fit at the eight window sizes and show no verdict before its time; then the injected day goes
through the same comparison with the console as a stored day. `tests/test_stage_live.py` covers the server: refusals,
the one-machine rule, and an injected day equal to the stored `feeder_outage_morning` day.

Without network access, copy a `three` package into `stage/node_modules/` and point the `ESBUILD` environment
variable at an esbuild executable. `data/`, `dist/` and `node_modules/` are generated and not tracked.

## Use

Open `stage/dist/shahid-stage.html` and press "Enter the replay": the ring that hangs over the network lays itself
round it (the witness horizon), the camera comes down to the whole network and the day plays, the camera drifting
slowly while it plays. Keys: Space play or pause, Right and Left one interval, N next event, I live injection, F camera follows new
silent groups, P present mode, O overview. Click a house or a label for the case card: the witness gauge (unexplained
energy against the two hypotheses), the evidence strength with the abstention band, who decides, and the explanation.
A meter that falls silent, or whose group gets its verdict, sends out a shock wave in the colour of its class.
URL options: `#<page>` (such as `#queues`) opens that page with no film over it, `?s=<scenario>` picks the day, `?t=<interval>` opens paused at that interval, `?auto` skips the
opening, `?lite` turns off bloom, shadows and glass blur for a slow machine or projector. With reduced motion set in
the operating system the camera does not drift and the panels do not animate.

## Layout: the whole screen, no scrolling

`src/fit.js` draws the interface at one scale that maps a `1440 x 700` design on to the window (`--k`, up to twice), so at
125 % display scaling, on a projector or on a large screen every panel is complete and in the same place. Panels that
hold more than one subject have tabs (evidence, explanation, action). A list or text longer than its panel is split into pages
with a ‹ 1 / 3 › pager under it; nothing is dropped, and the selected row's page opens by itself. A trackpad pinch is
ignored, since it would crop the picture; the browser's own zoom still works and the page refits. Below `1100 x 500`
(phones, strong browser zoom) the page is one column that scrolls down only. The page carries a title, a description,
a language, one `h1` and a theme colour for browsers and search engines.

## Speed

The network is drawn in about `45` draw calls: what never moves is merged into one mesh per material, what changes per house
(colour, opacity, size) is one attribute of one mesh per kind (`Layer` in `src/scene.js`), and the shadows are drawn once
per network. Drawn house by house it took over `1300`, and frames were dropped. If a machine still drops frames, the page lowers the
sharpness of the 3D picture step by step, after two slow stretches in a row (`keepPace` in `src/main.js`); text and panels stay sharp. On a chip that shares
the processor's memory it starts at one pixel per pixel. Panels arrive in under a quarter of a second and animate opacity and position only:
a blur or a changing letter spacing cost whole frames. The page's script
(code, replays, sound) takes itself out of the document as it starts: a browser extension that rereads the document at every change read all of it
each time, and the replay froze for seconds at every step, in a browser with that extension only. `stage/check_ui.py` checks that it is gone. `?lite` is the last resort.

## Pages: the console's views

The icon rail on the left is the console's (same icons, drawn from its font by `stage/icons.py`, same order):
Situation, Queues, Network, Trace, Audit, Trust, Collective and Evaluation, then two story pages, How it works and
Results. Above them, the stage's own **Inject** icon opens the live injection panel beside the scene, from any page. Network is the 3D scene; every other button opens a page over the dimmed scene, at the same replay time:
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

Skip it with the button or Esc, Enter, Space or S; M or the **Sound** button switches the voice off and on (while it plays, keys do nothing else). It does not play with `?t`,
`?auto`, `?lite`, `?nofilm` or reduced motion. `?film=<seconds>` freezes it at that time, for review. Every frame
depends only on the film's clock, so a slow machine drops frames but keeps the timing. Before the clock starts, the
page compiles every shader and draws one frame of the film and one of the landing page (about a second of dark
screen on a laptop GPU), so the first second and the dissolve are not cut short. No light in the film flashes: the
transformer's light swells and breathes slowly, and the arc crackles in its thin lines only, never in brightness.

**Voice-over** (the film only; it fades out when the film is skipped). A synthetic woman's voice from ElevenLabs says the six
captions and the title, word for word, so the captions are its subtitles. `stage/voice.py` makes it once; the recording is
embedded in the page, which calls no service. The name is sent in Arabic script,
شَاهِد ("witness"), because phonemes came out, take by take, as that word or as شهيد ("martyr"): listen to every new take. The film follows the voice (`src/voice.js`): each caption starts with its line
and stays until it has been said. Browsers allow sound only after a click, so the page then opens on a **Play the
introduction** button, which asks the visitor to turn on the speakers. `stage/media/intro_voice.json` records the model, voice, seed, text and hash of the recording;
without a recording the film plays silent, in fourteen seconds. The recording was made on ElevenLabs' free plan, whose terms
allow non-commercial use only and ask for the credit "elevenlabs.io": the page
no longer shows it (team's choice, 12 Dec), so the credit stands here: voice by elevenlabs.io. To make or change it:

```bash
python stage/voice.py voices                       # needs ELEVENLABS_API_KEY, or the key in stage/.elevenlabs_key (untracked)
python stage/voice.py take --voice <id> <id>       # takes to listen to, in stage/takes/ (untracked)
python stage/voice.py use stage/takes/<take>.mp3   # then: python stage/sound.py, and node stage/build.mjs
```

**Music and sound effects** (the film only, a second track beside the voice). `stage/sound.py` composes them in code: no
recordings, samples or service, so there is no licence to clear. Each sound belongs to something on screen: a deep note and
a rising breath as the streets light up, a soft bell for each reporting meter, a short string pulse that stops when the
street goes silent, a slow heart beat, two small motifs for the two causes (one falls, one rises), then the transformer's
hum, the rings' soft pings and the pulse again as the witness wakes, a climbing line, and a deep soft hit on the title. All
of it is tuned to a low G of 50 Hz, the hum of the electricity grid, and the harmony climbs from G minor to G major. The music
steps back while the voice speaks. Its hits are placed by the voice's line times: after a new recording run
`python stage/sound.py` again (the build stops if it is out of date); `--preview` writes the mix to `stage/takes/`. The
**Sound** button and M switch both tracks; the last chord rings into the landing page unless the film is skipped.

Colours: the class colours are the console's (`ui/theme.py`); a meter that reports is periwinkle, apart from the grey
of a withheld verdict, and the energy flow is white-violet, apart from the amber of an uncertain group. The blue and
violet of sky, ring and cables carry no meaning. `check_ui.py` checks both.
