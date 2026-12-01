"""Deterministic walk of the SHAHID console demo path, and the console figure, from code (SIMULATED replay).

Walk: detect, explain, escalate (feeder_outage 10:45) -> wait and re-check (concentrator_comms 15:00 and 23:45)
-> operator override with a reason -> Audit view: the chain verifies.
  video/.venv/Scripts/python video/console_walk.py --runs 5     one JSON line per run, a verdict per step
  video/.venv/Scripts/python video/console_walk.py --figure     rewrites docs/figures/console_situation.png
Runs on a copy of HEAD (git archive) in a temporary folder: the walk writes ui/operator_log.jsonl and archives.
Exit 0 only if every run has 0 browser errors, 0 exceptions, the expected texts, and every step is identical.
"""
import argparse, hashlib, io, json, os, re, shutil, socket, subprocess, sys, tarfile, tempfile, time, urllib.request
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")  # the Chromium that setup installs lives inside video/.venv
REPO = Path(__file__).resolve().parent.parent
PROJECT_PY = Path(os.environ.get("SHAHID_PY") or REPO / ".venv" / "Scripts" / "python.exe")  # project env (Streamlit)
FIGURE = REPO / "docs" / "figures" / "console_situation.png"
VIEWPORT = {"width": 1920, "height": 1080}
STABLE_CSS = "*, *::before, *::after { text-rendering: geometricPrecision !important; transition: none !important; animation: none !important; }"
# Run-dependent values: the chain chip, hash heads, wall-clock times. Masked; their meaning is asserted instead.
VOLATILE = ['text=/chain (intact|broken)/', 'text=/head [0-9a-f]{6,}/', 'text=/[0-9a-f]{16,}/',
            'text=/took [0-9.]+ ?s/', 'text=/\\d{4}-\\d\\d-\\d\\dT\\d\\d:\\d\\d/']
# software raster and grayscale text: GPU raster and subpixel text gave 1-4 level pixel jitter between runs
CHROMIUM_ARGS = ["--disable-gpu", "--disable-lcd-text", "--font-render-hinting=none",
                 "--disable-font-subpixel-positioning", "--force-color-profile=srgb", "--force-device-scale-factor=1",
                 "--run-all-compositor-stages-before-draw", "--disable-new-content-rendering-timeout",
                 "--disable-threaded-animation", "--disable-threaded-scrolling", "--disable-checker-imaging",
                 "--disable-gpu-compositing", "--disable-partial-raster", "--disable-smooth-scrolling"]
COMMS = re.compile(r"m silent — Comms failure")


def settle(pg, ms=2500):
    pg.wait_for_load_state("networkidle")
    pg.add_style_tag(content=STABLE_CSS)
    pg.evaluate("document.fonts.ready.then(() => true)")
    try:
        pg.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden", timeout=20000)
    except Exception:  # shortcut: a status widget that never shows is fine; a stuck one is caught by the screenshot check
        pass
    # A first load runs load_scenario (witness, review and counterfactual per group) for several seconds: a "Running"
    # spinner or skeleton placeholders are static, so the capture loop alone would take them for a settled page.
    pg.wait_for_function("() => { const t = document.body.innerText.toLowerCase();"
                         " return !t.includes('running load_') && !document.querySelector('[data-testid=\"stSkeleton\"]')"
                         " && (t.includes('event feed') || t.includes('verdict') || t.includes('audit')); }",
                         timeout=120000)
    pg.wait_for_timeout(ms)


def to_card(pg):
    """Scroll the selected item's evidence card to the top of the viewport (it sits below the fold)."""
    pg.get_by_text(re.compile(r"verdict decided|Abstained|abstained")).first.scroll_into_view_if_needed()
    pg.evaluate("window.scrollBy(0, -120)")
    pg.wait_for_timeout(600)


def capture(pg, masks=(), clip=None):
    """Screenshot, retaken until two consecutive captures match (late chart redraws)."""
    kw = dict(full_page=False, animations="disabled", caret="hide", clip=clip,
              mask=[pg.locator(m) for m in masks], mask_color="#808080")
    prev = pg.screenshot(**kw)
    for _ in range(8):
        pg.wait_for_timeout(700)
        cur = pg.screenshot(**kw)
        if cur == prev:
            return cur
        prev = cur
    return cur


def walk(browser, base, repo, log_dir):
    """One walk; returns the run record (steps hold the screenshot sha256)."""
    rec = {"steps": {}, "errors": [], "exceptions": 0}
    pg = browser.new_page(viewport=VIEWPORT)
    pg.on("console", lambda m: rec["errors"].append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: rec["errors"].append(str(e)))

    def shot(name, masks=(), clip=None):
        png = capture(pg, masks, clip)
        (log_dir / f"{name}.png").write_bytes(png)
        txt = pg.locator("body").inner_text()
        rec["steps"][name] = hashlib.sha256(png).hexdigest()
        rec["exceptions"] += ("Traceback" in txt) or ("StreamlitAPIException" in txt)
        return txt

    pg.goto(f"{base}/?scenario=feeder_outage&cursor=10:45"); settle(pg)
    pg.get_by_role("button", name="Reset session").click(); settle(pg)  # clean log: the chain starts at genesis

    # 1. detect, explain, escalate
    pg.get_by_role("button", name="38 m silent").first.click(); settle(pg)
    to_card(pg)
    shot("1_feeder_card", VOLATILE)

    # 2. wait and re-check: the concentrator failure while provisional, then after the re-check
    pg.goto(f"{base}/?scenario=concentrator_comms&cursor=15:00"); settle(pg)
    pg.get_by_role("button", name=COMMS).first.click(); settle(pg)
    to_card(pg)
    # the Uncertain tile subtitle rasterises with a one-pixel jitter: its text is asserted, the line masked
    rec["uncertain_tile"] = pg.get_by_text(re.compile(r"abstained · accumulating \d+")).first.inner_text()
    t = shot("2a_concentrator_provisional", VOLATILE + ['text=/abstained · accumulating/'])
    rec["provisional"] = "rovisional" in t
    pg.goto(f"{base}/?scenario=concentrator_comms&cursor=23:45"); settle(pg)
    pg.get_by_role("button", name=COMMS).first.click(); settle(pg)
    to_card(pg)
    t = shot("2b_concentrator_rechecked", VOLATILE)
    rec["recheck"] = [w for w in ("re-check", "confirmed", "closed", "escalat") if w in t.lower()]

    # 3. operator override with a reason
    pg.goto(f"{base}/?scenario=feeder_outage&cursor=10:45"); settle(pg)
    pg.get_by_role("button", name="38 m silent").first.click(); settle(pg)
    reason = pg.get_by_role("textbox", name="Reason")
    reason.fill("walk: transformer residual fits an outage, send a crew request")
    reason.press("Enter"); settle(pg, 800)
    cb = pg.get_by_role("combobox", name="Override: replacement cause")
    if cb.input_value() != "Outage":
        cb.click(); cb.fill("Outage"); cb.press("Enter"); settle(pg, 800)
    pg.get_by_role("button", name="swap_horiz Override").click(); settle(pg)
    shot("3_after_override", VOLATILE)

    # 4. Audit view: the chain verifies
    pg.get_by_role("button", name="receipt_long").first.click(); settle(pg)
    pg.get_by_role("button", name=re.compile("Verify chain")).first.click(); settle(pg)
    last = json.loads((repo / "ui" / "operator_log.jsonl").read_text(encoding="utf8").strip().splitlines()[-1])
    rec["override_logged"] = last.get("action") == "OVERRIDDEN" and "walk: transformer residual" in str(last.get("reason"))
    # the log table carries a wall-clock time and the entry hash: masked, its content asserted above; the chip row
    # above y=290 carries masked hashes whose width varies with the font: clipped, its verdict asserted below
    t = shot("4_audit", VOLATILE + ['[data-testid="stDataFrame"]', '[data-testid="stTable"]', 'table'],
             clip={"x": 0, "y": 290, "width": 1920, "height": 790})
    rec["chain_verified"] = "count and head match the anchor" in t
    pg.close()
    return rec


def figure(browser, base, log_dir):
    """Situation view of scenario showcase at its default cursor; two captures must be byte-identical."""
    shas = []
    for i in range(2):
        pg = browser.new_page(viewport=VIEWPORT)
        pg.goto(f"{base}/?scenario=showcase"); settle(pg, 3000)
        png = capture(pg)
        txt = pg.locator("body").inner_text()
        pg.close()
        shas.append(hashlib.sha256(png).hexdigest())
        (log_dir / f"figure_{i}.png").write_bytes(png)
    if shas[0] != shas[1]:
        sys.exit(f"[figure] two captures differ: {shas}")
    if "SIMULATED" not in txt:
        sys.exit("[figure] the SIMULATED chip is not visible")
    FIGURE.write_bytes(png)
    print(json.dumps({"figure": str(FIGURE.relative_to(REPO)), "sha256": shas[0], "bytes": len(png)}))


def free_port():
    with socket.socket() as s:
        s.bind(("localhost", 0))
        return s.getsockname()[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--figure", action="store_true")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp(prefix="shahid_walk_"))
    work, out = tmp / "repo", tmp / "out"
    out.mkdir()
    tar = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=REPO, capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(work)
    port = free_port()
    base = f"http://localhost:{port}"
    srv = subprocess.Popen([str(PROJECT_PY), "-m", "streamlit", "run", "ui/app.py", "--server.headless", "true",
                            "--server.address", "localhost", "--server.port", str(port),
                            "--browser.gatherUsageStats", "false"], cwd=work,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ok = True
    try:
        for _ in range(90):
            try:
                urllib.request.urlopen(base, timeout=1)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as p:
            b = p.chromium.launch(args=CHROMIUM_ARGS)
            if a.figure:
                figure(b, base, out)
            else:
                runs = []
                for i in range(a.runs + 1):  # run 0 is the discarded warm-up (no earlier log to archive yet)
                    d = out / f"r{i}"; d.mkdir()
                    r = walk(b, base, work, d)
                    if i == 0:
                        continue
                    runs.append(r)
                    print(json.dumps({"run": i, "errors": len(r["errors"]), "exceptions": r["exceptions"],
                                      "chain_verified": r["chain_verified"], "override_logged": r["override_logged"],
                                      "provisional": r["provisional"], "recheck": r["recheck"],
                                      "uncertain_tile": r["uncertain_tile"]}))
                    ok &= not r["errors"] and not r["exceptions"] and r["chain_verified"] and r["override_logged"] \
                        and r["provisional"] and bool(r["recheck"])
                print(f"runs {len(runs)}")
                for step in runs[0]["steps"]:
                    same = len({r["steps"][step] for r in runs}) == 1
                    ok &= same
                    print(step, "identical" if same else "DIFFER")
            b.close()
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=15)
        except subprocess.TimeoutExpired:
            srv.kill()
        if ok:
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            print(f"[walk] screenshots kept in {out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
