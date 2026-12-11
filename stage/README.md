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

Open `stage/dist/shahid-stage.html`, press Enter, and the day plays. Keys: Space play or pause, Right and Left one
interval, N next event, F camera follows new silent groups, P present mode, O overview. Click a house or a label for
the case card: the witness gauge (unexplained energy against the two hypotheses), the evidence score with the
abstention band, who decides, and the explanation. URL options: `?s=<scenario>` picks the day, `?t=<interval>` opens
paused at that interval, `?auto` skips the intro.
