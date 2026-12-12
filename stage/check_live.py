"""Check the live injection of the 3D stage in a real browser: start stage/serve.py, inject events through the panel as a
visitor does, then compare the injected day with the console's own code at every replay time (the same comparison
stage/check_ui.py makes for the stored days). Also: the panel fits its place at every window size, it never shows a
verdict before the replay does, and the page opened from disk says that the engine is not running.

Run it after `node build.mjs`, with Playwright and the simulator's packages (the project environment):

    python stage/check_live.py        exit 0 = no difference
"""
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import check_ui
import serve

CUT = """() => { const box = document.querySelector("#inject"), q = box.getBoundingClientRect(), bad = [];
  if (!box.getClientRects().length) return ["the panel is not shown"];
  const s = document.scrollingElement; if (s.scrollWidth > innerWidth || s.scrollHeight > innerHeight) bad.push("the window scrolls");
  if (box.scrollHeight > box.clientHeight + 1 || box.scrollWidth > box.clientWidth + 1) bad.push(`the panel is cut by ${box.scrollHeight - box.clientHeight}`);
  for (const e of box.querySelectorAll("button,p,label,select,li,.tell,.go,.oops,.you,b")) { if (!e.getClientRects().length) continue; const r = e.getBoundingClientRect();
    if (r.right > q.right + 1 || r.bottom > q.bottom + 1 || r.left < q.left - 1) bad.push(`${e.className || e.tagName} "${e.textContent.slice(0, 24)}" leaves the panel`); }
  const go = box.querySelector(".go"), above = go && go.previousElementSibling;
  if (above && above.getBoundingClientRect().bottom > go.getBoundingClientRect().top + 1) bad.push("the buttons cover what is above them");
  return bad; }"""
REFIT = """() => { const s = getComputedStyle(document.documentElement);
  return Math.abs(s.getPropertyValue("--k") * parseFloat(s.getPropertyValue("--vh")) - innerHeight) < 1; }"""
EARLY = """() => { const P = window.__probe, sc = P.ui.sc, out = []; let shown = 0;  // a verdict in the panel before its group is decided
  for (let c = 0; c <= 96; c++) { P.step(c); for (const t of document.querySelectorAll("#inject .tell")) {
    if (!/ (ok|bad|none)$/.test(t.className)) continue; const b = t.querySelector("[data-open]"); if (!b) continue; shown++;
    const g = sc.groups[+b.dataset.open]; if (c < g.decided_i) out.push([c, g.decided_i, t.textContent]); } }
  return { out, shown }; }"""
problems = []


def bad(*x):
    problems.append(x)
    print("DIFF", *x)


def fits(page, what):
    for w, h in check_ui.FIT_VIEWPORTS:
        page.set_viewport_size({"width": w, "height": h})
        page.wait_for_function(REFIT, timeout=20000)
        for x in page.evaluate(CUT):
            bad(f"{what} at {w}x{h}", x)
    page.set_viewport_size({"width": 1600, "height": 900})
    page.wait_for_function(REFIT, timeout=20000)


def inject(page):
    """Through the panel, as a visitor: an example, a house clicked in the picture, then four events on one day."""
    page.evaluate("() => { const b = document.querySelector('#go'); if (b) b.click(); }")
    page.wait_for_timeout(1800)
    lit = "() => [...document.querySelectorAll('#rail button')].filter((b) => getComputedStyle(b).color === 'rgb(4, 18, 26)').map((b) => b.innerText).join()"
    for press, shown, want in (("#inject-rail", True, "Inject"), ("#inject-rail", False, "Network"), ("#inject-rail", True, "Inject"), ("[data-tab=queues]", False, "Queues"),
                               ("#inject-rail", True, "Inject"), ("[data-tab=network]", False, "Network"), ("#inject-rail", True, "Inject")):
        page.click(f"#rail {press}" if press[0] == "[" else press)
        page.mouse.move(800, 5)
        page.wait_for_timeout(300)
        if page.is_visible("#inject") != shown or page.evaluate(lit) != want:
            bad("the icon bar after", press, page.is_visible("#inject"), page.evaluate(lit), "instead of", shown, want)
    fits(page, "the form")
    page.click("#inject .try button:has-text('Power cut')")
    page.click("#inject [data-do=run]")
    page.wait_for_selector("#inject .told", timeout=120_000)
    told = page.evaluate("() => { window.__probe.step(96); return document.querySelector('#inject .told').innerText; }")
    if "SHAHID: power lost" not in told:
        bad("the morning power cut", told)
    page.click("#inject [data-do=new]")
    page.wait_for_timeout(2200)
    house = page.evaluate("""() => { const S = window.__probe.stage, I = window.__probe.inject;  // a house of another feeder that can be clicked
      for (let i = 0; i < S.houses.length; i++) { const v = S.houses[i].g.position.clone(); v.y += 5; v.project(S.camera);
        const x = (v.x + 1) / 2 * innerWidth, y = (1 - v.y) / 2 * innerHeight, f = S.houses[i].meta.feeder;
        if (x > 480 && x < innerWidth - 80 && y > 120 && y < innerHeight - 140 && f >= 0 && f !== I.state.target && S.pick(x, y) === i) return [x, y, f]; } return null; }""")
    if house:
        page.mouse.click(house[0], house[1])
    if not house or page.evaluate("() => window.__probe.inject.state.target") != house[2]:
        bad("a click on a house", house, "does not choose its feeder")
    for kind, at in (("outage", 8), ("concentrator", 30), ("meter", 50)):  # three kept, the fourth from the form
        page.click(f"#inject [data-kind={kind}]")
        page.evaluate("(v) => { const e = document.querySelector('#inj-at'); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); }", at)
        page.click("#inject [data-do=add]")
    page.evaluate("() => { const e = document.querySelector('#inj-at'); e.value = 70; e.dispatchEvent(new Event('input', { bubbles: true })); }")
    if not page.is_disabled("#inject [data-do=add]"):
        bad("a fifth event", "is offered")
    fits(page, "the form with four events")
    page.evaluate("() => { window.__probe.inject.state.error = 'The detector decides no event that starts after 22:30 on the replayed day (it needs 6 intervals of readings): start the event at 22:30 or earlier.'; window.__probe.inject.show(true); }")
    page.click("#inject [data-drop='2']")  # an error is shown with fewer events, and goes at the next change
    if page.query_selector("#inject .oops"):
        bad("an error", "stays after a change")
    page.click("#inject [data-kind=outage]")
    page.click("#inject [data-do=add]")
    page.click("#inject [data-kind=meter]")
    page.click("#inject [data-do=run]")
    page.wait_for_selector("#inject .told", timeout=120_000)
    page.evaluate("() => { window.__probe.step(96); }")
    if page.locator("#inject .tell").count() != 4:
        bad("four events", page.inner_text("#inject .told"))
    fits(page, "the result of four events")
    e = page.evaluate(EARLY)
    if e["out"] or not e["shown"]:
        bad("a verdict shown before its time", e["out"][:3], e["shown"])
    page.evaluate("() => { window.__probe.inject.show(false); }")


def main():
    import expect
    with tempfile.TemporaryDirectory() as d:
        expect.state.LIVE = Path(d)  # not the console's injected day
        srv = serve.serve(0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_address[1]}/"
        exp, kept = {}, []

        def prepare(page):
            if kept:  # the checker opened the page again: the day comes back, the events are not injected twice
                page.evaluate("(d) => { window.__probe.SCENARIOS.live = d; }", kept[0])
                return
            inject(page)
            kept.append(page.evaluate("() => window.__probe.SCENARIOS.live"))
            live = expect.day("live")
            live["pages"] = expect.pages("live", expect.state.load("live"))
            colours = {k: expect.COLORS[k] for k in ("OUTAGE", "UNCERTAIN", "COMMS_FAILURE", "UNSUPPORTED", "UPSTREAM")}
            exp.update(colors=colours, days={"live": live}, project=expect.project())

        code = check_ui.main(["live"], exp=exp, url=url, prepare=prepare)
        srv.shutdown()
    with check_ui.sync_playwright() as pw:
        page = pw.chromium.launch(channel="msedge").new_page(viewport={"width": 1536, "height": 730})
        page.goto(check_ui.PAGE.as_uri() + "?inject")
        page.wait_for_timeout(2500)
        if "python stage/serve.py" not in page.inner_text("#inject"):
            bad("the page opened from disk", page.inner_text("#inject"))
        fits(page, "the panel without the engine")
    print(f"live injection: {'PASS' if not problems and not code else 'FAIL'}, {len(problems)} problems in the panel")
    return 1 if problems or code else 0


if __name__ == "__main__":
    sys.exit(main())
