"""Checks the built stage page against the operator console, in a real browser.

The expected values come from stage/expect.py (the console's own code: ui/state.py, ui/panels/network.py,
ui/theme.py); the page is read through its probe hook (window.__probe in src/main.js). For every replay day and every
replay time 0..96 it compares the clock, the four KPI tiles, the colour of every house, the group labels and the case
card of every visible group; then it plays each day forward twice (the second time after a rewind) and checks the
captions, and walks the "Next event" button. Last, the opening film: its one panel of data (meters reporting through
the showcase day) is stepped through every film frame it is on screen (?film=<s>, then the probe's filmAt): every
count it shows must be the console's "meters reporting" tile at the clock it shows, the clock moving forward only and
reaching every replay time the panel passes; and its curve must rank the 96 points as the console's counts rank them.
Any page error or console error fails the check.

Needs Playwright with Microsoft Edge or Chromium (pip install playwright); run after `python stage/expect.py` and
`node build.mjs`:

    python stage/check_ui.py [scenario ...]        exit 0 = no difference
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PAGE = HERE / "dist" / "shahid-stage.html"
EXPECTED = HERE / "data" / "expected.json"
CODES = ["REPORTING", "UNCERTAIN", "OUTAGE", "COMMS_FAILURE", "UNSUPPORTED", "UPSTREAM"]

SWEEP = """(name) => {
  const P = window.__probe; P.load(name); const out = [];
  for (let c = 0; c <= 96; c++) {
    P.seek(c); P.deselect(); const s = P.snapshot(); s.cards = {};
    for (const x of P.ui.sc.frames[c].g) { P.select(x.g); s.cards[x.g] = P.snapshot().card; }
    out.push(s);
  }
  return out;
}"""

PLAY = """(name) => {
  const P = window.__probe; P.load(name); const passes = [];
  for (let pass = 0; pass < 2; pass++) {
    P.captions.length = 0; P.step(0);
    for (let c = 1; c <= 96; c++) P.step(c);
    passes.push(P.captions.map((x) => [x.ci, x.title]));
  }
  P.seek(0); const stops = [];
  for (let k = 0; k < 400 && P.ui.ci < 96; k++) {
    const before = P.ui.ci; document.querySelector("#next").click(); if (P.ui.ci === before) break; stops.push(P.ui.ci);
  }
  return { passes, stops };
}"""


FILM_SPAN = (2.75, 6.35, 0.02)  # seconds into the opening film while its data panel is on screen; step
FILM_PANEL = """([a, b, d]) => { const out = [], P = window.__probe, el = document.querySelector("#hud-a");
  if (!el) return null;
  for (let t = a; t <= b + 1e-9; t += d) {
    if (!P.filmAt(t)) return null;
    out.push({ t: +t.toFixed(2), n: el.querySelector(".v b").textContent, clock: el.querySelector(".v span").textContent,
      shown: getComputedStyle(el).visibility === "visible" });
  }
  return { frames: out, label: el.querySelector("header").textContent,
    path: el.querySelector("path.ln").getAttribute("d") };
}"""


def main(names):
    exp = json.loads(EXPECTED.read_text(encoding="utf8"))
    days = names or list(exp["days"])
    problems, errors, checked = [], [], 0

    def bad(where, what, got, want):
        if len(problems) < 60:
            problems.append(f"{where}: {what}: page {got!r}, console {want!r}")
        else:
            problems.append(None)

    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel="msedge")
        except Exception:
            browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        page.on("pageerror", lambda e: errors.append(f"page error: {e}"))
        def on_console(m):
            if m.type == "error":
                errors.append(f"console error: {m.text}")
        page.on("console", on_console)
        page.goto(PAGE.as_uri() + "?t=0")
        page.wait_for_function("window.__probe !== undefined")

        hue = page.evaluate("Object.fromEntries(Object.entries(window.__probe.HUE).map(([k, v]) => [k, v.toString(16).padStart(6, '0')]))")
        hex_of = {k: hue[k] for k in CODES}
        for k, want in exp["colors"].items():  # verdict colours are the console's (ui/theme.py COLORS)
            if "#" + hue[k] != want.lower():
                bad("colours", k, "#" + hue[k], want)
        distinct = {k: v for k, v in hex_of.items() if k != "UPSTREAM"}  # UNSUPPORTED and UPSTREAM share one, as in the console
        if len(set(distinct.values())) != len(distinct):
            bad("colours", "two classes share a colour", distinct, "one colour per class")
        if "FLOW" in hue and hue["FLOW"] in hex_of.values():
            bad("colours", "energy flow uses a class colour", hue["FLOW"], "a colour of its own")
        name_of = {}
        for k in CODES:
            name_of.setdefault(hex_of[k], k)

        for name in days:
            want_day = exp["days"][name]
            got = page.evaluate(SWEEP, name)
            for c, (g, w) in enumerate(zip(got, want_day["frames"])):
                at = f"{name} {w['time']} (c={c})"
                checked += 1
                if g["time"] != w["time"]:
                    bad(at, "clock", g["time"], w["time"])
                if g["k"] != w["k"]:
                    bad(at, "KPI tiles", g["k"], w["k"])
                gm = [name_of.get(h, "#" + h) for h in g["meters"]]
                wm = ["UNSUPPORTED" if x == "UPSTREAM" else x for x in w["meters"]]
                if gm != wm:
                    diff = [(i, a, b) for i, (a, b) in enumerate(zip(gm, wm)) if a != b]
                    bad(at, f"house colours ({len(diff)} meters differ, first: meter, page, console)", diff[:3], len(wm))
                if g["labels"] != w["labels"]:
                    bad(at, "group labels", g["labels"], w["labels"])
                if sorted(g["cards"], key=int) != sorted(w["cards"], key=int):
                    bad(at, "groups with a case card", sorted(g["cards"]), sorted(w["cards"]))
                for gi, wc in w["cards"].items():
                    gc = g["cards"].get(gi)
                    if gc is None:
                        bad(at, f"group #{gi} card", None, "shown")
                        continue
                    for key in ("chip", "title", "sub", "forming", "auth", "explanation", "R", "M", "p"):
                        if gc[key] != wc[key]:
                            bad(at, f"group #{gi} card {key}", gc[key], wc[key])
                    if wc["explanation"] is None and (gc["auth"] and gi not in map(str, want_day["withheld"])):
                        bad(at, f"group #{gi}", "route shown before the verdict is final", "nothing")

            play = page.evaluate(PLAY, name)
            for i, p in enumerate(play["passes"]):
                if p != want_day["captions"]:
                    first = next((j for j, (a, b) in enumerate(zip(p, want_day["captions"])) if a != b), min(len(p), len(want_day["captions"])))
                    bad(name, f"captions, pass {i + 1}{' (after a rewind)' if i else ''}, from entry {first}",
                        p[first:first + 2], want_day["captions"][first:first + 2])
            if play["stops"] != [e for e in want_day["events"] if e > 0]:
                bad(name, "Next event stops", play["stops"], [e for e in want_day["events"] if e > 0])
            print(f"{name}: {len(got)} replay times checked", flush=True)

        if not names or "showcase" in names:  # the opening film's data panel against the console's tile
            frames = exp["days"]["showcase"]["frames"]
            want = {f["time"]: f["k"][0] for f in frames}
            page.goto(PAGE.as_uri() + f"?film={FILM_SPAN[0]}")
            page.wait_for_function("document.querySelector('#hud-a .v span') && document.querySelector('#hud-a .v span').textContent !== ''")
            g = page.evaluate(FILM_PANEL, list(FILM_SPAN))
            if g is None:
                bad("opening film", "data panel", "missing, or the film is not frozen", "shown")
                g = {"frames": [], "label": "SIMULATED", "path": ""}
            if "SIMULATED" not in g["label"]:
                bad("opening film", "data panel label", g["label"], "says SIMULATED")
            last, seen = "", []
            for x in g["frames"]:
                at = f"opening film at {x['t']} s"
                if not x["shown"]:
                    bad(at, "data panel", "hidden", "shown")
                if want.get(x["clock"]) != x["n"]:
                    bad(at, f"meters reporting at {x['clock']}", x["n"], want.get(x["clock"]))
                if x["clock"] < last:
                    bad(at, "clock", x["clock"], f"not before {last}")
                if x["clock"] != last:
                    seen.append(x["clock"])
                last = x["clock"]
            passed = [f["time"] for f in frames[:frames.index(next(f for f in frames if f["time"] == last)) + 1]] if last else []
            if seen != passed:
                bad("opening film", "replay times the panel shows", [t for t in passed if t not in seen][:4], "every one it passes")
            ys = [float(p.split(",")[1]) for p in g["path"].replace("M", " ").replace("L", " ").split()]
            ns = [int(f["k"][0]) for f in frames[:96]]
            if len(ys) != 96:
                bad("opening film", "points on the curve", len(ys), 96)
            elif any((ns[i] > ns[j]) != (ys[i] < ys[j]) for i in range(96) for j in range(96) if ns[i] != ns[j]):
                bad("opening film", "curve", "ranks the points differently", "as the console's counts")
            print(f"opening film: data panel checked at {len(g['frames'])} film frames, {len(seen)} replay times "
                  f"(to {last}), curve of {len(ys)} points", flush=True)
        browser.close()

    more = problems.count(None)
    problems = [p for p in problems if p]
    for p in problems + errors[:20]:
        print("DIFF " + p if not p.startswith(("page error", "console error")) else p)
    if more:
        print(f"... and {more} more differences")
    ok = not problems and not errors
    print(f"{'PASS' if ok else 'FAIL'}: {len(days)} days, {checked} replay times, "
          f"{len(problems) + more} differences, {len(errors)} page or console errors")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
