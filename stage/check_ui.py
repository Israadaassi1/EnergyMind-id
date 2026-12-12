"""Checks the built stage page against the operator console, in a real browser.

The expected values come from stage/expect.py (the console's own code: ui/state.py, ui/panels/network.py,
ui/theme.py); the page is read through its probe hook (window.__probe in src/main.js). For every replay day and every
replay time 0..96 it compares the clock, the four KPI tiles, the colour of every house, the group labels and the case
card of every visible group; then it plays each day forward twice (the second time after a rewind) and checks the
captions, and walks the "Next event" button. Last, the opening film: its one panel of data (meters reporting through
the showcase day) is stepped through every film frame it is on screen (?film=<s>, then the probe's filmAt): every
count it shows must be the console's "meters reporting" tile at the clock it shows, the clock moving forward only and
reaching every replay time the panel passes; and its curve must rank the 96 points as the console's counts rank them.
Then the picture itself: every animated material value stays a finite number in range through the end of every shock
wave and ping (one NaN through the bloom blanks the whole picture for a frame), and while a day plays on the GPU no
frame is black; and no label that is shown sits under a panel or the caption. Then the console's pages (src/pages.js)
behind the icon rail: every rail button opens its page; at sampled replay times of every day the Situation tiles, feed,
matrix and abstention ring, every queue lane with its rows, the Trace chart's "if only data were lost" line and the
detail of every visible group; per day the decision log, its tamper test and the evaluation; once the held-out
comparison, the four collective exchanges and the jump search. Any page error or console error fails the check.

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


FINITE = """() => {  // every house's shock wave and ping at its last frame, then every material value in the scene
  const S = window.__probe.stage, bad = [];
  for (const dt of [0.004, 0.016, 0.05, 0.1]) {
    for (const h of S.houses) { h.waveT = 1.6 - dt / 2; h.pingT = 1.2 - dt / 2; }
    S.frame(dt);
    S.scene.traverse((o) => {
      const ms = o.material ? [].concat(o.material) : [];
      for (const m of ms) {
        if (!Number.isFinite(m.opacity) || m.opacity < 0) bad.push(`${o.type} opacity ${m.opacity} (dt ${dt})`);
        for (const [k, u] of Object.entries(m.uniforms || {})) if (typeof u.value === "number" && !Number.isFinite(u.value)) bad.push(`${o.type} ${k} ${u.value}`);
      }
      if (o.isInstancedMesh) { if (!o.instanceMatrix.array.every(Number.isFinite)) bad.push(`a glow's transform (dt ${dt})`);
        if (!o.col.array.every((v) => Number.isFinite(v) && v >= 0)) bad.push(`a glow's colour or opacity (dt ${dt})`); }
      for (const v of [o.scale.x, o.scale.y, o.scale.z, o.position.x, o.position.y, o.position.z]) if (!Number.isFinite(v)) { bad.push(`${o.type} transform ${v}`); break; }
    });
  }
  return [...new Set(bad)].slice(0, 8);
}"""
BLACK = """async ([name, a, b]) => {  // play intervals a..b fast on the GPU; read a few pixels back after every frame
  const P = window.__probe, S = P.stage, gl = S.renderer.getContext(), px = new Uint8Array(4), black = [];
  let frames = 0; const orig = S.composer.render.bind(S.composer);
  S.composer.render = (...args) => {
    orig(...args); frames++;
    const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight; let sum = 0;
    for (const [fx, fy] of [[0.3, 0.8], [0.5, 0.9], [0.5, 0.5], [0.7, 0.4], [0.2, 0.3]]) {
      gl.readPixels(Math.floor(w * fx), Math.floor(h * fy), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); sum += px[0] + px[1] + px[2];
    }
    if (sum < 15) black.push(P.ui.ci);
  };
  P.load(name); P.seek(a); P.ui.speed = 0.25; P.ui.playing = true;
  await new Promise((res) => { const t = setInterval(() => { if (P.ui.ci >= b || !P.ui.playing) { clearInterval(t); res(); } }, 50); });
  P.ui.playing = false; S.composer.render = orig;
  return { frames, black };
}"""
LABELS = """() => {  // every shown label against the glass panels and the caption, once the camera has settled
  const pads = ["#top", "#rail", "#left", "#case", "#bottom", "#caption.show"].map((s) => document.querySelector(s))
    .filter((e) => e && !e.hidden && getComputedStyle(e).display !== "none").map((e) => [e.id, e.getBoundingClientRect()]);
  const gap = (r, q) => Math.max(q.left - r.right, r.left - q.right, q.top - r.bottom, r.top - q.bottom);
  const under = [], stale = []; let overlapping = 0;
  for (const el of document.querySelectorAll("#labels > div")) {
    if (el.style.display === "none") continue;  // not drawn
    const r = (el.firstElementChild && el.firstElementChild.classList.contains("glabel") ? el.firstElementChild : el).getBoundingClientRect();
    if (!r.width || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) continue;  // off screen
    const near = pads.filter(([, q]) => gap(r, q) < 0).map(([id]) => id), faded = el.classList.contains("occluded");
    if (near.length) overlapping++;
    if (near.length && !faded) under.push(`${el.textContent.slice(0, 40)} under #${near[0]}`);
    if (faded && !pads.some(([, q]) => gap(r, q) < 8)) stale.push(el.textContent.slice(0, 40));
  }
  return { under, stale, overlapping };
}"""
# Nothing scrolls and nothing is cut: at every window size below, every page, queue, item part, exchange and pager page
# fits its panel, and the pages of a list show each of its rows once (src/fit.js). 1536 x 730 is a 1920 x 1080 laptop
# at 125 % with the browser's bars; below 1100 x 500 the page is one column that scrolls down (checked: never sideways).
FIT_VIEWPORTS = [(1536, 730), (1440, 700), (1920, 970), (1366, 650), (1280, 600), (1852, 916), (1100, 900), (2560, 1290)]
FIT = r"""([name, times]) => {
  const P = window.__probe, G = P.pages, bad = []; let n = 0;
  const id = (e) => e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + "." + (e.getAttribute("class") || "");
  const look = (where) => { n++;
    const d = document.scrollingElement; if (d.scrollWidth > innerWidth || d.scrollHeight > innerHeight) bad.push([where, "the window scrolls"]);
    for (const e of document.querySelectorAll("#top,#rail,#left,#case,#page,#bottom,#top *,#rail *,#left *,#case *,#page *,#bottom *")) {
      if ((e.closest("svg") && e.tagName !== "svg") || e.tagName === "INPUT" || e.tagName === "SELECT" || !e.getClientRects().length || !e.checkVisibility()) continue;
      const c = getComputedStyle(e);
      if (c.display !== "inline" && c.overflowY !== "visible" && e.clientHeight && (e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2)) bad.push([where, id(e) + " is cut", e.scrollWidth - e.clientWidth, e.scrollHeight - e.clientHeight]);
      const p = e.parentElement.closest((e.classList.contains("full") ? "" : ".fit,") + ".pcard,#page,#left,#case,#rail,#top,#bottom"), b = e.getBoundingClientRect(), q = p ? p.getBoundingClientRect() : { left: 0, top: 0, right: innerWidth, bottom: innerHeight };
      if (b.right > q.right + 2 || b.bottom > q.bottom + 2 || b.left < q.left - 2 || b.top < q.top - 2) bad.push([where, id(e) + " leaves " + (p ? id(p) : "the window"), Math.round(b.right - q.right), Math.round(b.bottom - q.bottom)]);
    } };
  const leaf = (root) => [...root.querySelectorAll(".fit tbody tr, .fit > .units > *, .fit > * > .units > *, .fit > *:not(table):not(.units):not(:has(> .units))")];
  const all = (where, root) => { for (const d of root.querySelectorAll("details")) d.open = true;  // the long meter lists of the runtime flags
     // every page of every paged list in this panel
    look(where); const seen = new Map(leaf(root).map((e) => [e, 0])), count = () => { for (const e of seen.keys()) if (e.getClientRects().length) seen.set(e, seen.get(e) + 1); };
    for (const bar of [...root.querySelectorAll(".pager")].filter((x) => x.getClientRects().length)) {
      const el = bar.previousElementSibling; let b, k = 0; const rows = [...el.querySelectorAll("*")].filter((e) => seen.has(e)); rows.forEach((e) => seen.set(e, 0));
      const tick = () => rows.forEach((e) => { if (e.getClientRects().length) seen.set(e, seen.get(e) + 1); });
      while ((b = el.nextElementSibling.querySelector('[data-turn="-1"]:not(:disabled)')) && k++ < 60) b.click();
      tick(); while ((b = el.nextElementSibling.querySelector('[data-turn="1"]:not(:disabled)')) && k++ < 99) { b.click(); tick(); look(where + " page+"); }
      const wrong = rows.filter((e) => seen.get(e) !== 1); if (wrong.length) bad.push([where, `${wrong.length} of ${rows.length} rows not shown exactly once`, id(wrong[0])]);
      while ((b = el.nextElementSibling.querySelector('[data-turn="-1"]:not(:disabled)')) && k++ < 160) b.click();
    } };
  P.load(name); const page = document.querySelector("#page"), keep = { ...G.pg };
  const cases = document.querySelector("#case"), left = document.querySelector("#left");
  for (const c of times) {
    P.seek(c); const at = `${innerWidth}x${innerHeight} ${name} c=${c} `;
    G.show("network"); for (const b of left.querySelectorAll("[data-left]")) { b.click(); all(at + "network left " + b.dataset.left, left); } left.querySelector("[data-left]").click();
    for (const x of P.ui.sc.frames[c].g) { P.select(x.g); for (const k of ["ex", "ev"]) { cases.querySelector(`[data-part=${k}]`).click(); all(`${at}network card #${x.g} ${k}`, cases); } }
    P.deselect(); G.pg.evaluation = G.pg.trusteval = true;
    for (const t of ["situation", "trace", "audit", "trust", "evaluation", "how", "results"]) { G.show(t); all(at + t, page); }
    G.pg.evaluation = G.pg.trusteval = false; for (const t of ["trust", "evaluation"]) { G.show(t); all(at + t + " off", page); }
    G.show("queues"); for (const [k] of G.read().lanes) { G.pg.lane = k; G.refresh(); all(at + "queue " + k, page); }
    G.pg.run = null; G.show("collective"); all(at + "collective", page); for (const r of Object.keys(P.PROJECT.collective)) { G.pg.run = r; G.refresh(); all(at + "collective " + r, page); }
    for (const x of P.ui.sc.frames[c].g) { P.select(x.g); for (const t of ["situation", "queues", "trace"]) { G.show(t); for (const k of ["ex", "ac", "ev"]) { G.pg.part = k; G.refresh(); all(`${at}${t} #${x.g} ${k}`, page); } } }
  }
  Object.assign(G.pg, keep); G.show("network"); return { n, bad: bad.slice(0, 12), count: bad.length };
}"""
LABEL_VIEWPORTS = [{"width": 1600, "height": 900}, {"width": 1852, "height": 916}, {"width": 1366, "height": 768}]
LABEL_TIMES = [("showcase", 26), ("showcase", 40), ("showcase", 52), ("showcase", 62), ("feeder_outage", 41)]
BLACK_SPAN = ("showcase", 24, 66)
PAGES = """([name, times]) => {  // the console's pages at the given replay times (src/pages.js read)
  const P = window.__probe, G = P.pages, out = {}; P.load(name);
  for (const c of times) {
    P.seek(c); const r = {};
    G.show("situation"); r.sit = G.read();
    G.show("queues"); r.lanes = {}; const lanes = G.read().lanes; r.laneLabels = lanes;
    for (const [k] of lanes) { G.pg.lane = k; G.refresh(); const q = G.read(); r.lanes[k] = { rows: q.rows, other: q.other, skew: q.skew }; }
    P.seek(c); G.show("trace"); r.trace = G.read();
    r.details = {};
    for (const x of P.ui.sc.frames[c].g) { P.select(x.g); G.refresh(); r.details[x.g] = G.read().detail || null; }
    out[c] = r;
  }
  P.seek(P.ui.sc.default_cursor);
  G.show("audit"); const audit = G.read().audit;
  G.pg.evaluation = true; G.show("evaluation"); const ev = G.read().evaluation; G.pg.evaluation = false;
  G.show("network");
  return { at: out, audit, evaluation: ev };
}"""
PROJECT = """() => {
  const P = window.__probe, G = P.pages, out = { rail: [], collective: {}, jump: {} };
  P.load("showcase"); P.seek(40);
  for (const b of document.querySelectorAll("#rail button[data-tab]")) {
    b.click(); const r = G.read();
    out.rail.push([b.dataset.tab, location.hash, r.hidden, r.title, document.body.classList.contains("paged")]);
  }
  G.show("results"); out.results = G.read().results;
  G.show("collective");
  for (const run of Object.keys(P.PROJECT.collective)) { G.pg.run = run; G.refresh(); out.collective[run] = G.read().collective; }
  G.show("network");
  return out;
}"""
JUMP = """(texts) => { const P = window.__probe; P.load("showcase"); const out = {};
  for (const t of texts) { const r = P.pages.jump(t); out[t] = [r.g ?? null, r.c ?? null, r.hint ?? ""]; } return out; }"""  # the morning outage, the concentrator failure and the midday groups: many shock waves


def main(names, exp=None, url=None, prepare=None):  # exp, url, prepare(page): stage/check_live.py checks an injected day
    exp = json.loads(EXPECTED.read_text(encoding="utf8")) if exp is None else exp
    url, prepare = url or PAGE.as_uri(), prepare or (lambda page: None)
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
        page.goto(url + "?t=0")
        page.wait_for_function("window.__probe !== undefined")
        prepare(page)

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

        page.goto(url + "?t=0")
        page.wait_for_function("window.__probe !== undefined && window.__probe.ui.ci >= 0")
        prepare(page)
        heavy = page.evaluate("() => document.documentElement.outerHTML.length")
        if heavy > 500_000:  # an extension that rereads the page at every change then freezes the replay (stage/README.md, Speed)
            bad("page", "size of the document", heavy, "under half a million characters: the script removes itself")
        nonfinite = page.evaluate(FINITE)
        for b_ in nonfinite:
            bad("picture", "animated value", b_, "a finite number in range")
        bk = page.evaluate(BLACK, list(BLACK_SPAN))
        if bk["black"]:
            bad("picture", f"black frames while {BLACK_SPAN[0]} plays (at intervals)", bk["black"][:10], "none")
        if bk["frames"] < 50:
            bad("picture", "frames drawn while playing", bk["frames"], "at least 50")
        under = faded = 0
        for vw in LABEL_VIEWPORTS:
            page.set_viewport_size(vw)
            for day, c in LABEL_TIMES:  # with the case card of the first group open, as an operator would have it
                page.evaluate("([d, c]) => { const P = window.__probe; P.load(d); P.seek(c); const f = P.ui.sc.frames[c].g; if (f.length) P.select(f[0].g); }", [day, c])
                page.wait_for_function("!window.__probe.stage.tween", timeout=20000)  # the camera move has ended
                page.wait_for_timeout(900)  # the label stacking and the fade settle
                g = page.evaluate(LABELS)
                at = f"labels {vw['width']}x{vw['height']} {day} c={c}"
                faded += g["overlapping"]
                for x in g["under"]:
                    under += 1
                    bad(at, "label shown under a panel", x, "faded out")
                for x in g["stale"]:
                    bad(at, "label faded with no panel over it", x, "shown")
        page.set_viewport_size({"width": 1600, "height": 900})
        # settled views rarely put a label under a panel (it happens while the camera moves), so move the case card
        # over a shown label: it must fade, and come back once the card moves away (in a fresh page)
        main_page, page = page, browser.new_page(viewport={"width": 1600, "height": 900})
        page.on("pageerror", lambda e: errors.append(f"page error: {e}"))
        page.on("console", on_console)
        page.goto(PAGE.as_uri() + "?t=0")
        page.wait_for_function("window.__probe !== undefined && window.__probe.ui.ci >= 0")
        page.evaluate("() => { const P = window.__probe; P.load('showcase'); P.seek(40); P.select(P.ui.sc.frames[40].g[0].g); }")
        page.wait_for_function("!window.__probe.stage.tween", timeout=20000)
        page.wait_for_timeout(900)
        moved = page.evaluate("""() => { const shown = (e) => { const r = e.firstElementChild.getBoundingClientRect();
            return e.style.display !== "none" && r.left > 340 && r.right < innerWidth - 40 && r.top > 120 && r.bottom < innerHeight - 140; };
          const el = [...document.querySelectorAll("#labels > div")].find((e) => e.firstElementChild && e.firstElementChild.classList.contains("glabel") && shown(e));
          if (!el) return null; const r = el.firstElementChild.getBoundingClientRect(), c = document.querySelector("#case");
          const k = +getComputedStyle(document.documentElement).getPropertyValue("--k"); Object.assign(c.style, { left: `${(r.left - 30) / k}px`, top: `${(r.top - 20) / k}px`, right: "auto" }); return el.textContent.slice(0, 40); }""")
        page.wait_for_timeout(700)
        g = page.evaluate(LABELS)
        faded += g["overlapping"]
        if moved is None or not g["overlapping"]:
            bad("labels", "a label under the moved case card", moved, "one")
        for x in g["under"]:
            bad("labels, case card moved over a label", "label shown under a panel", x, "faded out")
        page.evaluate("() => { const c = document.querySelector('#case'); c.style.left = c.style.top = c.style.right = ''; }")
        page.wait_for_timeout(700)
        for x in page.evaluate(LABELS)["stale"]:
            bad("labels, case card moved back", "label faded with no panel over it", x, "shown")
        page.close()
        page = main_page
        if not faded:
            bad("labels", "labels that reach a panel", 0, "some: the check would prove nothing")
        print(f"picture: {len(nonfinite)} animated values out of range; {bk['frames']} frames played, "
              f"{len(bk['black'])} black; labels at {len(LABEL_TIMES)} replay times, {faded} reach a panel, {under} shown under one", flush=True)

        fits = 0  # nothing scrolls, nothing is cut
        still = page.add_style_tag(content="*, *::before, *::after { animation: none !important; transition: none !important; }")  # panels at rest, not sliding in
        for w, h in FIT_VIEWPORTS:
            page.set_viewport_size({"width": w, "height": h})
            page.wait_for_function("""() => { const s = getComputedStyle(document.documentElement);  // the page has refitted to this size
              return Math.abs(s.getPropertyValue("--k") * parseFloat(s.getPropertyValue("--vh")) - innerHeight) < 1; }""", timeout=20000)
            page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
            for day in (days if (w, h) == FIT_VIEWPORTS[0] else [d for d in ("showcase", "all_paths", "surge_or_bad_reading") if d in days] or days[:1]):
                r = page.evaluate(FIT, [day, [exp["days"][day]["events"][len(exp["days"][day]["events"]) // 2], 96]])
                fits += r["n"]
                for x in r["bad"]:
                    bad("fit", x[0], x[1:], "inside its panel")
        for w, h in ((390, 780), (820, 1100)):  # phone, tablet: one column, scrolls down only
            page.set_viewport_size({"width": w, "height": h})
            for tab in page.evaluate("() => [...document.querySelectorAll('#rail button[data-tab]')].map((b) => b.dataset.tab)"):
                wide = page.evaluate("""(t) => { const P = window.__probe; P.pages.show(t); const r = [];
                  for (const e of document.querySelectorAll("#top,#rail,#page,#bottom,#top > *,#rail > *,#page .pcard")) { const b = e.getBoundingClientRect();
                    if (e.getClientRects().length && (b.right > innerWidth + 1 || b.left < -1)) r.push(e.id || e.className); }
                  const p = document.querySelector("#page"); if (!p.hidden && p.scrollWidth > p.clientWidth + 1) r.push("page scrolls sideways"); return r.slice(0, 4); }""", tab)
                if wide:
                    bad("fit", f"{w}x{h} {tab}", wide, "inside the window")
        still.evaluate("(e) => e.remove()")
        page.evaluate("() => window.__probe.pages.show('network')")
        page.set_viewport_size({"width": 1600, "height": 900})
        print(f"fit: {fits} views at {len(FIT_VIEWPORTS)} window sizes, plus phone and tablet", flush=True)

        pages_checked = 0  # the console's pages
        for name in days:
            wp = exp["days"][name]["pages"]
            got = page.evaluate(PAGES, [name, [int(c) for c in wp["at"]]])
            for c, w in wp["at"].items():
                g, at = got["at"][c], f"pages {name} c={c}"
                pages_checked += 1
                for key in ("tiles", "feed", "matrix", "ring"):
                    want = [str(x) for x in w[key]] if key == "matrix" else w[key]
                    if g["sit"][key] != want:
                        bad(at, f"Situation {key}", g["sit"][key], want)
                labels = {k: v for k, v in g["laneLabels"]}
                if list(labels) != list(w["lanes"]):
                    bad(at, "queue lanes", list(labels), list(w["lanes"]))
                for k, wl in w["lanes"].items():
                    n = labels.get(k, "").rsplit("· ", 1)[-1]
                    if n != str(wl["n"]):
                        bad(at, f"lane {k} count", n, wl["n"])
                    gl = g["lanes"].get(k, {"rows": [], "other": []})
                    if wl["rows"] is not None and gl["rows"] != wl["rows"]:
                        bad(at, f"lane {k} rows", gl["rows"], wl["rows"])
                    if gl.get("skew", 0) > 1:
                        bad(at, f"lane {k} columns off their headers (px)", round(gl["skew"]), 0)
                    if wl["rows"] is None and gl["other"] != wl["other"]:
                        bad(at, f"lane {k} rows", gl["other"], wl["other"])
                hyp = [(t.split(" ")[0], float(t.split(": ")[1].split(" ")[0])) for t in g["trace"]["hyp"]]
                wh = (w["hyp"] or {"points": []})["points"]
                if len(hyp) != len(wh) or any(a != b or abs(x - y) > 0.006 for (a, x), (b, y) in zip(hyp, wh)):
                    bad(at, "Trace: if only data were lost", hyp[:3], wh[:3])
                if sorted(g["details"], key=int) != sorted(w["details"], key=int):
                    bad(at, "groups with a detail", sorted(g["details"]), sorted(w["details"]))
                for gi, wd in w["details"].items():
                    gd = g["details"].get(gi)
                    if not gd:
                        continue
                    if gd["title"] != wd["title"]:
                        bad(at, f"#{gi} detail title", gd["title"], wd["title"])
                    if gd["meta"] != wd["meta"]:
                        bad(at, f"#{gi} detail meta", gd["meta"], wd["meta"])
                    if sorted(gd["notes"]) != sorted(wd["notes"]):  # the same notes; they stand on two tabs (evidence, action)
                        bad(at, f"#{gi} detail notes", gd["notes"], wd["notes"])
                    if gd["action"] != wd["action"]:
                        bad(at, f"#{gi} action line", gd["action"], wd["action"])
                    if gd["explanation"] != wd["explanation"]:
                        bad(at, f"#{gi} detail explanation", gd["explanation"][:60], wd["explanation"][:60])
                    for key in ("llr", "runner_up"):
                        if wd[key] and not any(wd[key] in x for x in gd["caps"]):
                            bad(at, f"#{gi} detail {key}", gd["caps"], wd[key])
            if got["audit"]["rows"] != wp["log"]["n"]:
                bad(f"pages {name}", "decision log entries", got["audit"]["rows"], wp["log"]["n"])
            if got["audit"]["kinds"] != wp["log"]["kinds"]:
                bad(f"pages {name}", "decision log entry kinds", got["audit"]["kinds"], wp["log"]["kinds"])
            if any("chain intact" in x for x in got["audit"]["chips"]) != wp["log"]["ok"]:
                bad(f"pages {name}", "decision log verdict", got["audit"]["chips"][:1], wp["log"]["ok"])
            if not any("the edit is detected" in x for x in got["audit"]["notes"]):
                bad(f"pages {name}", "tamper test", got["audit"]["notes"], "the edit is detected")
            if wp["evaluation"] is None:
                if not any("No simulation outcomes" in x for x in got["evaluation"]["notes"]):
                    bad(f"pages {name}", "evaluation", got["evaluation"], "no outcomes kept")
            elif got["evaluation"]["metrics"] != wp["evaluation"]:
                bad(f"pages {name}", "evaluation", got["evaluation"]["metrics"], wp["evaluation"])
        pj, wpj = page.evaluate(PROJECT), exp["project"]
        tabs = [r[0] for r in pj["rail"]]
        for tab, hash_, hidden, title, paged in pj["rail"]:
            if hash_ != "#" + tab or hidden != (tab == "network") or paged != (tab != "network") or (tab != "network" and not title):
                bad("rail", tab, [hash_, hidden, title, paged], "its page")
        if len(tabs) != 10:
            bad("rail", "buttons", tabs, "eight console views and two story pages")
        if [pj["results"][i:i + 2] for i in (0, 2, 4)] != wpj["results"]:
            bad("Results", "naive rule against SHAHID", pj["results"], wpj["results"])
        for run, w in wpj["collective"].items():
            g = pj["collective"].get(run) or {"nodes": [], "published": None, "narrowed": []}
            if [[n, st == "accepted"] for n, st in g["nodes"]] != w["accepted"] or g["published"] != w["published"] or g["narrowed"] != w["narrowed"]:
                bad("Collective", run, g, w)
        jumps = page.evaluate(JUMP, list(wpj["jump"]))
        for t, w in wpj["jump"].items():
            if jumps[t] != w:
                bad("jump search", repr(t), jumps[t], w)
        print(f"pages: {pages_checked} replay times on the console's pages, {len(tabs)} rail buttons, "
              f"{len(wpj['collective'])} exchanges, {len(wpj['jump'])} jump searches", flush=True)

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
