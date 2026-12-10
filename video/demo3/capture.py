"""DEMO3 capture: one scripted walk of the operator console, recorded at 1920x1080 (SIMULATED replays).

Every click and keystroke is a real Playwright action on the running console (ui/app.py). The cursor, the click
ripple, the one-frame press and the focus ring are drawn in the page on those real events (INIT_JS), so they are
in sync with the footage by construction. The walk writes:
  video/build/demo3/console.mp4   the whole take, 30 fps CFR (not tracked: video/build/)
  video/build/demo3/marks.json    every action: time from the take's start (s), kind, label, target box, segment
Run with the video environment (Playwright and its Chromium) from the main checkout:
  <main>/video/.venv/Scripts/python video/demo3/capture.py
The console runs from this checkout, on its own operator log (ui/operator_log.jsonl, untracked; the walk resets
it first, which archives the old one: nothing is deleted). Live injection needs cache/ (the simulated world):
a missing cache/ is copied from the main checkout (shahid/world.py reads the relative path).
"""
import json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")  # the Chromium that video/.venv installed lives inside it
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
MAIN = Path(subprocess.check_output(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                    cwd=REPO, text=True).strip()).parent
PROJECT_PY = Path(os.environ.get("SHAHID_PY") or MAIN / ".venv" / "Scripts" / "python.exe")
OUT = REPO / "video" / "build" / "demo3"
OPLOG = REPO / "ui" / "operator_log.jsonl"
PORT = 8611
GRID_X, GRID_ROW_PX = 467, 35  # as video/build.py: first-column x and row height of a queue grid in Present mode
OVERRIDE_REASON = "Seven meters went silent together at midday: treat as outage"
LOADED_JS = ("() => { const t = document.body.innerText.toLowerCase();"
             " return !t.includes('running load_') && !document.querySelector('[data-testid=\"stSkeleton\"]')"
             " && (t.includes('event feed') || t.includes('verdict') || t.includes('audit') || t.includes('queue')"
             " || t.includes('exchange') || t.includes('balance')); }")
IDLE_JS = "() => !document.querySelector('[data-testid=\"stStatusWidget\"]')"
INIT_JS = r"""
addEventListener('DOMContentLoaded', () => {
  const st = document.createElement('style');
  st.textContent = `
    #hfcur{position:fixed;left:0;top:0;width:30px;height:30px;margin:-3px 0 0 -4px;pointer-events:none;
           z-index:2147483647;transform-origin:4px 3px;transition:transform .07s ease-out}
    .hfrip{position:fixed;width:18px;height:18px;margin:-9px 0 0 -9px;border-radius:50%;pointer-events:none;
           border:2px solid rgba(226,232,240,.95);z-index:2147483646;animation:hfrip .5s cubic-bezier(.2,.7,.3,1) forwards}
    @keyframes hfrip{to{transform:scale(4.4);opacity:0}}
    .hfpress{transform:scale(.965)!important}
    .hfhalo{box-shadow:0 0 0 3px rgba(59,130,246,.55)!important;transition:box-shadow .25s ease-out!important}
    input:focus,textarea:focus{outline:2px solid #3b82f6!important;outline-offset:1px!important}
    [data-testid=stMainBlockContainer],.block-container{padding-bottom:520px!important}`;  // room below the page, so a target at its end can be scrolled above the caption band (layout only)
  document.head.appendChild(st);
  const c = document.createElement('div'); c.id = 'hfcur';
  c.innerHTML = '<svg width="30" height="30" viewBox="0 0 30 30"><path d="M4 3 L4 23 L9.5 18 L13.5 26.5 L17 25 L13.2 16.8 L21 16.8 Z" fill="#f8fafc" stroke="#0b1220" stroke-width="1.7" stroke-linejoin="round"/></svg>';
  document.body.appendChild(c);
  addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  addEventListener('mousedown', e => {
    c.style.transform = 'scale(.84)';
    const r = document.createElement('div'); r.className = 'hfrip';
    r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px';
    document.body.appendChild(r); setTimeout(() => r.remove(), 600);
    const t = e.target.closest('button,[role=tab],[role=option],[role=switch],input,textarea,label,[data-baseweb=select]');
    if (t) { t.classList.add('hfpress'); t.classList.add('hfhalo');
             setTimeout(() => t.classList.remove('hfpress'), 60); setTimeout(() => t.classList.remove('hfhalo'), 700); }
  }, true);
  addEventListener('mouseup', () => c.style.transform = 'scale(1)', true);
});
"""


def wait_http():
    for _ in range(90):
        try:
            urllib.request.urlopen(f"http://localhost:{PORT}", timeout=1)
            return
        except OSError:
            time.sleep(1)
    sys.exit("[capture] the console did not answer on its port")


def main():
    from playwright.sync_api import TimeoutError as PlaywrightTimeout, expect, sync_playwright
    if not (REPO / "cache").exists() and (MAIN / "cache").exists() and MAIN != REPO:
        print("[capture] copying cache/ from the main checkout (the simulated world, for live injection)")
        shutil.copytree(MAIN / "cache", REPO / "cache")
    OUT.mkdir(parents=True, exist_ok=True)
    raw = OUT / "raw"
    shutil.rmtree(raw, ignore_errors=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf8", "SHAHID_WORKERS": "2"}
    srv = subprocess.Popen([str(PROJECT_PY), "-m", "streamlit", "run", "ui/app.py", "--server.headless", "true",
                            "--server.address", "localhost", "--server.port", str(PORT),
                            "--browser.gatherUsageStats", "false"], cwd=REPO, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    marks, segs = [], {}
    try:
        wait_http()
        with sync_playwright() as p:
            b = p.chromium.launch()

            def settle(pg, ms=900):
                pg.wait_for_function(LOADED_JS, timeout=180000)
                try:
                    pg.wait_for_function(IDLE_JS, timeout=60000)
                except PlaywrightTimeout:
                    pass
                pg.wait_for_timeout(ms)

            def present(pg, name):
                pg.get_by_text("Present", exact=True).wait_for(timeout=90000)
                settle(pg, 600)
                sw = pg.get_by_role("switch", name="Present", exact=True)
                sw.wait_for(state="attached", timeout=10000)
                for _ in range(3):
                    if sw.is_checked(timeout=5000):
                        break
                    pg.get_by_text("Present", exact=True).click()
                    try:
                        expect(sw).to_be_checked(timeout=10000)
                    except AssertionError:
                        pass
                if not sw.is_checked(timeout=5000):
                    sys.exit(f"[capture] the Present toggle did not switch on ({name})")
                settle(pg, 600)

            # ---- warm-up, not recorded: a new operator log, the scenarios cached, the simulator loaded ----------
            w = b.new_page(viewport={"width": 1920, "height": 1080})
            w.goto(f"http://localhost:{PORT}/?scenario=showcase")
            w.get_by_role("button", name="Reset session").click()
            w.wait_for_timeout(2500)
            for _ in range(40):
                if not OPLOG.exists() or not OPLOG.read_text(encoding="utf8").strip():
                    break
                w.wait_for_timeout(500)
            else:
                sys.exit("[capture] Reset session did not clear the operator log")
            for name in ("all_paths", "both_at_once", "feeder_outage", "showcase"):
                w.goto(f"http://localhost:{PORT}/?scenario={name}")
                w.get_by_text("Present", exact=True).wait_for(timeout=120000)
                settle(w, 300)
            w.close()
            print("[capture] warm-up done", flush=True)

            # ---- the recorded take ---------------------------------------------------------------------------
            ctx = b.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=str(raw),
                                record_video_size={"width": 1920, "height": 1080})
            ctx.add_init_script(INIT_JS)
            pg = ctx.new_page()
            T0 = time.monotonic()
            pos = [960.0, 540.0]

            def now():
                return round(time.monotonic() - T0, 3)

            def mark(kind, label, box=None, **kw):
                m = {"t": now(), "kind": kind, "label": label, "seg": cur[0], **kw}
                if box:
                    m["box"] = {k: round(v, 1) for k, v in box.items()}
                marks.append(m)
                print(f"[mark] {m['t']:7.2f} {cur[0]:<10} {kind:<6} {label}", flush=True)

            cur = ["start"]

            def seg(name):
                cur[0] = name
                segs[name] = now()
                mark("seg", name)

            def glide(x, y, dur=0.55):
                """Eased move with a slight overshoot (easeOutBack), real mouse events all the way."""
                x0, y0 = pos
                n = max(14, int(dur * 60))
                s = 1.3
                for i in range(1, n + 1):
                    t = i / n
                    e = 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2
                    pg.mouse.move(x0 + (x - x0) * e, y0 + (y - y0) * e)
                    pg.wait_for_timeout(dur * 1000 / n)
                pos[0], pos[1] = x, y

            def box_of(loc):
                loc.scroll_into_view_if_needed()
                bb = loc.bounding_box()
                if bb["y"] + bb["height"] > 740:  # low on the page: bring it to the middle, above the caption band
                    loc.evaluate("e => e.scrollIntoView({block: 'center', behavior: 'smooth'})")
                    for _ in range(12):  # measure once the smooth scroll has stopped
                        pg.wait_for_timeout(200)
                        nb = loc.bounding_box()
                        if abs(nb["y"] - bb["y"]) < 1:
                            break
                        bb = nb
                return bb

            def click(loc, label, after=900, chip=None):
                bb = box_of(loc)
                glide(bb["x"] + min(bb["width"] / 2, 140), bb["y"] + bb["height"] / 2)
                pg.wait_for_timeout(180)
                mark("click", label, bb, chip=chip)
                loc.click()
                pg.wait_for_timeout(250)
                settle(pg, after)

            def hover(loc, label, hold=1500):
                loc = loc.filter(visible=True).first
                try:  # a hover only aims the camera: a missing target is reported, not fatal
                    loc.wait_for(timeout=5000)
                except PlaywrightTimeout:
                    print(f"[miss] hover target not found: {label}", flush=True)
                    pg.wait_for_timeout(hold)
                    return
                bb = box_of(loc)
                glide(bb["x"] + min(bb["width"] / 2, 180), bb["y"] + bb["height"] / 2, 0.7)
                mark("hover", label, bb)
                pg.wait_for_timeout(hold)

            def typed(text, label, delay=55):
                mark("type", label, None, text=text)
                pg.keyboard.type(text, delay=delay)

            def view(icon, label):
                click(pg.get_by_role("button", name=icon), label, 1200, chip=label)

            def tab(pattern, label):
                t = pg.get_by_role("tab", name=re.compile(pattern))
                click(t, label, 900)
                return t

            def row(queue, onset, k=None, tries=7):
                """Select the row of `queue` whose card header reads '· onset'; row k first, else rows 0, 1, ..."""
                grid = pg.locator(f'[data-testid="stDataFrameResizable"][aria-label="{queue} queue"]').filter(visible=True).first
                grid.wait_for(timeout=20000)
                grid.scroll_into_view_if_needed()
                card = pg.locator('[class*="st-key-card_hero_"]').filter(has_text=f"· {onset}").filter(visible=True)
                order = ([k] if k is not None else []) + [i for i in range(tries) if i != k]
                for i in order:
                    gb = grid.bounding_box()
                    y = gb["y"] + GRID_ROW_PX * (i + 1.5)
                    if y > gb["y"] + gb["height"]:
                        break
                    glide(GRID_X, y)
                    pg.wait_for_timeout(150)
                    mark("click", f"row {onset}", {"x": GRID_X - 60, "y": y - 16, "width": 420, "height": 32})
                    pg.mouse.click(GRID_X, y)
                    try:
                        card.first.wait_for(timeout=15000)
                        settle(pg, 700)
                        return
                    except PlaywrightTimeout:
                        continue
                sys.exit(f"[capture] no row of the {queue} queue opened the {onset} card")

            def jump(hhmm):
                box = pg.get_by_placeholder("m042 · 7 · 10:15")
                click(box, "jump search", 300)
                box.press("Control+a")  # the box keeps its last text (key="jump"): replace it
                typed(hhmm, f"jump {hhmm}", 110)
                box.press("Enter")
                mark("key", "Enter")
                settle(pg, 1200)

            def open_at(name, cursor=None, view_name=None, hold=900):
                q = f"?scenario={name}" + (f"&cursor={cursor}" if cursor else "") + (f"&view={view_name}" if view_name else "")
                pg.goto(f"http://localhost:{PORT}/{q}")
                present(pg, name)
                pg.mouse.move(*pos)
                pg.wait_for_timeout(hold)

            def top():
                pg.evaluate("document.querySelectorAll('[data-testid=\"stMain\"], [data-testid=\"stAppViewContainer\"]')"
                            ".forEach(e => e.scrollTo({top: 0, behavior: 'smooth'})); window.scrollTo({top: 0, behavior: 'smooth'})")
                pg.wait_for_timeout(700)

            # Shot 3 (G1): the feeder goes dark on the network, one item reaches a person; a concentrator fails
            open_at("showcase", "06:00", "Network", 1500)
            seg("g1")
            pg.wait_for_timeout(1500)
            click(pg.get_by_role("button", name="Next event"), "Next event", 2200, chip="Next event")
            click(pg.get_by_role("button", name="Step"), "Step", 1600, chip="Step")
            click(pg.get_by_role("button", name="Step"), "Step", 2600, chip="Step")
            view("dashboard", "Situation")
            pg.wait_for_timeout(1800)
            view("inbox", "Queues")
            tab("Outages awaiting approval", "Outages awaiting approval")
            pg.wait_for_timeout(1800)
            jump("10:15")
            tab(r"Provisional \(re-check pending\)", "Provisional")
            pg.wait_for_timeout(2000)

            # Shot 3, last beat (G1): the weekly review names a replaying meter (all_paths, a constructed day)
            seg("mh")
            open_at("all_paths", None, "Queues", 900)
            tab("Meter health", "Meter health")
            hover(pg.get_by_text(re.compile("Weekly meter-health review")), "meter-health review", 3200)

            # Shot 4 (G2): the 06:15 outage, why, in numbers
            seg("g2")
            open_at("showcase", "10:15", "Queues", 900)
            tab("Outages awaiting approval", "Outages awaiting approval")
            row("Outages awaiting approval", "06:15", 0)
            hover(pg.get_by_text(re.compile("Expected if only data lost", re.I)), "expected against visible", 2200)
            hover(pg.get_by_text(re.compile("Evidence strength for a communication failure", re.I)), "evidence strength", 2200)
            hover(pg.get_by_text(re.compile("alternative considered", re.I)), "alternative", 2200)
            hover(pg.get_by_text(re.compile("What would change the call", re.I)), "what would change the call", 2600)
            view("show_chart", "Trace")
            pg.wait_for_timeout(3500)

            # Shot 5 (G3): approve, override with a reason, provisional, audit, tamper test
            # a new page is a new console session: the approval is timed from this opening (app.py select()),
            # not from the G2 opening of the same item
            open_at("showcase", "10:15", "Queues", 900)
            seg("g3")
            tab("Outages awaiting approval", "Outages awaiting approval")
            row("Outages awaiting approval", "06:15", 0)
            click(pg.get_by_role("button", name="Approve"), "Approve", 1500, chip="Approve")
            top()
            jump("14:15")
            t = tab("Uncertain", "Uncertain")
            n = int(re.search(r"(\d+)\s*$", t.inner_text()).group(1))
            row("Uncertain", "12:30", n - 1)
            hover(pg.get_by_text(re.compile("Evidence strength for a communication failure", re.I)), "evidence strength", 1800)
            click(pg.get_by_role("button", name=re.compile(r"Override$")), "Override", 1200, chip="Override: reason required")
            hover(pg.get_by_text("an override needs a reason"), "an override needs a reason", 2200)
            reason = pg.get_by_role("textbox", name="Reason", exact=True)
            click(reason, "Reason", 300)
            typed(OVERRIDE_REASON, "reason", 45)
            reason.press("Enter")
            settle(pg, 600)
            sel = pg.get_by_role("combobox", name="Override: replacement cause", exact=True)
            click(sel, "replacement cause", 900)
            opt = pg.get_by_role("option", name="Outage", exact=True)
            pg.wait_for_timeout(700)
            click(opt, "Outage", 700)
            click(pg.get_by_role("button", name=re.compile(r"Override$")), "Override", 1600, chip="Override")
            top()
            jump("10:15")  # the 09:45 item is provisional until its stored readings arrive (13:00); at 14:15 it is closed
            tab(r"Provisional \(re-check pending\)", "Provisional")
            row("Provisional (re-check pending)", "09:45", 1)
            hover(pg.get_by_text(re.compile("Re-check due at")), "re-check due", 2400)
            view("receipt_long", "Audit")
            pg.wait_for_timeout(2600)
            click(pg.get_by_role("button", name="Verify chain"), "Verify chain", 2400, chip="Verify chain")
            click(pg.get_by_text("Tamper test").first, "Tamper test", 1200, chip="Tamper test")
            ta = pg.locator("textarea").first
            bb = ta.bounding_box()
            glide(bb["x"] + 300, bb["y"] + 30)
            new = ta.evaluate("""t => { const i = t.value.indexOf('"seconds": ') + 11; t.focus();
                                         t.setSelectionRange(i, i + 1); return t.value[i] === '7' ? '8' : '7'; }""")
            typed(new, "one digit changed", 150)
            pg.wait_for_timeout(500)
            click(pg.get_by_role("button", name="Verify edited copy"), "Verify edited copy", 1200, chip="Verify edited copy")
            hover(pg.get_by_text(re.compile("Verification fails")), "verification fails", 2600)

            # Shot 6 (G4): the exchange with a bulletin that carries a meter id
            open_at("showcase", None, "Queues", 900)  # a new session: the exchange does not depend on the G3 state
            seg("g4")
            view("share", "Collective")
            pg.wait_for_timeout(1500)
            cb = pg.get_by_role("combobox", name="Exchange", exact=True)
            click(cb, "Exchange", 900)
            opt = pg.get_by_role("option", name="One bulletin carries a meter id")
            try:
                opt.wait_for(timeout=4000)
            except PlaywrightTimeout:  # a rerun closed the list: open it again, recorded as its own click
                print("[miss] the Exchange list closed; opening it again", flush=True)
                click(cb, "Exchange again", 900)
                opt.wait_for(timeout=10000)
            pg.wait_for_timeout(600)
            click(opt, "One bulletin carries a meter id", 700)
            click(pg.get_by_role("button", name="Run exchange"), "Run exchange", 2500, chip="Run exchange")
            hover(pg.get_by_text(re.compile("meter_id|meter id", re.I)).last, "excluded: meter id", 4500)
            # not the exchange-log line: it prints the log's absolute local path

            # Shot 7a (honesty): the stored feeder_outage replay, the 10:00 outage of feeder 3. (A live injection of the
            # same event was tried in take 6 on 10 Dec: the console recomputed the day but did not open it; not shown.)
            def shot_live():
                seg("live")
                open_at("feeder_outage", "11:30", "Queues", 1200)
                tab("Outages awaiting approval", "Outages awaiting approval")
                row("Outages awaiting approval", "10:00")
                hover(pg.get_by_text(re.compile("Evidence strength for a communication failure", re.I)), "evidence strength", 2000)
                hover(pg.get_by_text(re.compile("fits neither cause", re.I)), "fits neither cause", 3200)

            # Shot 7b (honesty): both events at once, the merged group
            def shot_both():
                seg("both")
                open_at("both_at_once", "12:00", "Queues", 1200)
                tab("Comms unconfirmed", "Comms unconfirmed")
                row("Comms unconfirmed", "11:00")
                hover(pg.get_by_text(re.compile("Evidence strength for a communication failure", re.I)), "evidence strength", 2400)
                hover(pg.get_by_text(re.compile("R4-comms-other|communications ticket", re.I)), "rule R4", 2400)

            for name, shot in (("live", shot_live), ("both", shot_both)):
                try:  # the last two shots fail alone: the take up to them is kept (build_hf then stops on a missing mark)
                    shot()
                except (Exception, SystemExit) as err:
                    print(f"[miss] segment {name} failed: {str(err)[:300]}", flush=True)
                    mark("fail", name)
            seg("end")
            pg.wait_for_timeout(800)
            video = pg.video.path()
            ctx.close()
            b.close()
    finally:
        srv.terminate()
    log = [json.loads(l) for l in OPLOG.read_text(encoding="utf8").splitlines() if l.strip()]
    acts = [(e.get("action"), e.get("fast")) for e in log]
    # the take is written first, then judged: a take that fails a check is kept for inspection
    ff = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run([ff, "-y", "-v", "error", "-i", video, "-vf", "fps=30,scale=1920:1080,format=yuv420p", "-an",
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium", str(OUT / "console.mp4")], check=True)
    (OUT / "marks.json").write_text(json.dumps({"segments": segs, "marks": marks, "oplog_actions": acts,
                                                "note": "t: seconds from the take's first frame (page creation; "
                                                        "about 0.1-0.3 s early). SIMULATED replays."}, indent=1),
                                    encoding="utf8")
    if not any(a == "APPROVED" and f for a, f in acts):
        sys.exit("[capture] the approval was not flagged as fast: the caption says approvals under 5 s are flagged; retake")
    if not any(a == "OVERRIDDEN" for a, _ in acts):
        sys.exit("[capture] the override is not in the operator log; retake")
    print(f"[capture] {OUT / 'console.mp4'} and marks.json; {len(marks)} marks")


if __name__ == "__main__":
    main()
