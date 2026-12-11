# SHAHID Stage: the replayed days in 3D

A presentation view of the committed demo days (`results/demo/`), for the live pitch. One HTML file that opens
offline in any recent browser: the simulated low-voltage network in 3D, the transformer meter as the witness, energy
flowing out of the transformer, a data ping for every reading that arrives, and a glowing column over every meter that
has gone silent, in the colour of the class the console shows. Everything is SIMULATED.

It computes nothing. `stage/export.py` reads each replay through the operator console's own logic (`ui/state.py`),
so at every replay time the stage shows the same class, evidence and route as the console, and a verdict, route or
explanation appears only once the console would show it. Explanations are the console's template text, unchanged
(I6). The event configuration (the replay's `stamp`) is not exported; the day's description and its `shows` list are, as in the console, and they name the planted events: present in Present mode (P), which hides that panel, so the audience does not read the answer before the witness decides. `tests/test_stage_export.py` and the browser check below test the rest. The operator console
(`ui/app.py`) stays the working tool: live injection, queues, operator actions and the operator log are there.

## Build

```bash
python stage/export.py          # stage/data/scenarios.js from results/demo (project venv)
cd stage && npm install         # three.js and esbuild
node build.mjs                  # stage/dist/shahid-stage.html
```

## Check in a browser

```bash
python stage/expect.py          # stage/data/expected.json, from the console's code only (project venv)
python stage/check_ui.py        # any Python with Playwright and Edge or Chromium; exit 0 = no difference
```

`expect.py` computes what the console shows (`ui/state.py`, `ui/panels/network.py`, `ui/theme.py`), without the
exporter. `check_ui.py` opens the built page and, for every day and every replay time, compares the clock, the four
tiles, the class colour of every house, the group labels and the case card of every visible group (class, energy
figures, evidence strength, authority line, explanation, the last two only once the verdict is final). It then plays
each day twice, the second time after a rewind, and checks the captions and the Next event stops. Any page or console
error fails it.

Without network access, copy a `three` package into `stage/node_modules/` and point the `ESBUILD` environment
variable at an esbuild executable. `data/`, `dist/` and `node_modules/` are generated and not tracked.

## Use

Open `stage/dist/shahid-stage.html` and press "Enter the replay": the ring that hangs over the network lays itself
round it (the witness horizon), the camera comes down to the whole network and the day plays, the camera drifting
slowly while it plays. Keys: Space play or pause, Right and Left one interval, N next event, F camera follows new
silent groups, P present mode, O overview. Click a house or a label for the case card: the witness gauge (unexplained
energy against the two hypotheses), the evidence strength with the abstention band, who decides, and the explanation.
A meter that falls silent, or whose group gets its verdict, sends out a shock wave in the colour of its class.
URL options: `?s=<scenario>` picks the day, `?t=<interval>` opens paused at that interval, `?auto` skips the
opening, `?lite` turns off bloom, shadows and glass blur for a slow machine or projector. With reduced motion set in
the operating system the camera does not drift and the panels do not animate.

## Opening film

Before the landing page, a film of a few seconds (`src/film.js`, drawn live, no video file) flies over an illustrated
smart city: the streets light up from the substation, every roof sends its meter's reading, one street's meters go
quiet (their readings stop; the buildings are left as they are, so the film does not answer the question), the
transformer meter at its corner lights up and measures, and the title SHAHID, the witness, follows. It then dissolves
into the landing page. The city is procedural and carries an "illustration, SIMULATED" tag; no replay data is used.
The captions:

1. A smart city listens to its meters.
2. Every home reports every fifteen minutes.
3. A street goes silent. Power lost, or only data?
4. Its transformer meter still counts the energy.

Skip it with the button or Esc, Enter, Space or S (while it plays, keys do nothing else). It does not play with `?t`,
`?auto`, `?lite`, `?nofilm` or reduced motion. `?film=<seconds>` freezes it at that time, for review. Every frame
depends only on the film's clock, so a slow machine drops frames but keeps the timing.

Colours: the class colours are the console's (`ui/theme.py`); a meter that reports is periwinkle, apart from the grey
of a withheld verdict, and the energy flow is white-violet, apart from the amber of an uncertain group. The blue and
violet of sky, ring and cables carry no meaning. `check_ui.py` checks both.
