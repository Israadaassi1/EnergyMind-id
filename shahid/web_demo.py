"""Zero-install web demo: one offline HTML file that replays SHAHID's committed simulated days in any browser.

Run: python -m shahid.web_demo precompute   # the attack library through shahid.live (minutes; cached in ui/web/cache/)
     python -m shahid.web_demo build        # web/shahid_demo.html from committed files only (seconds, deterministic)
     python -m shahid.web_demo screenshot   # docs/figures/web_demo.png, the README figure (needs Chrome or Edge)

Origin: ORIGINAL. Status: IMPLEMENTED; SIMULATED; a demonstration, not a measurement: it reports no rate and adds
no ledger row (I4). Every verdict, evidence figure, explanation and route in the page is copied from a replay that
the pipeline wrote (results/demo/*.json for the committed days; shahid.live for the attack library). The page
computes two things itself, each checked against Python by tests/test_web_demo.py: the evidence strength of its
"what if" slider (shahid/detect.py `score`, method bayes, the frozen parameters of results/detector_params.json)
and the SHA-256 hash chain of the decision log (shahid/explain.py `_verify`). No LLM text (I6); the page's
Content-Security-Policy forbids every network request, so it runs offline by construction.

The attack library: every event a visitor can pick was injected into the `calm` day by shahid.live.run, exactly
the console's live injection (simulate -> observe -> frozen detector -> policy v1.2 -> template explanation ->
hash-chained log), and stored losslessly packed in ui/web/attacks.json with its command and commit.
Packing (lossless): arrival delays as one character per meter and interval; identical silent groups stored once.
Trace energies are rounded to 4 decimals for display (the page computes nothing from them).
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB_SRC = ROOT / "ui" / "web"                 # page source: template.html, style.css, core.js, app.js; attacks.json
CACHE = WEB_SRC / "cache"                     # full shahid.live outputs (git-ignored by the "cache/" rule)
ATTACKS = WEB_SRC / "attacks.json"
OUT = ROOT / "web" / "shahid_demo.html"
DEMO = ROOT / "results" / "demo"
PARAMS = ROOT / "results" / "detector_params.json"
README = ROOT / "README.md"
BASE = "calm"
# the committed days the page offers, in the order a judge should open them (configs/demo_scenarios.yaml)
DAYS = ["feeder_outage_morning", "concentrator_comms", "calm", "feeder_outage", "both_at_once",
        "midday_pv", "small_group", "showcase", "all_paths"]
# DESIGN CHOICE (A-WEB-LIB): six times of day (night, dawn, morning, rooftop-PV noon, afternoon, evening peak),
# one hour each, on every feeder (power cut) and every concentrator (data link down), plus two single-meter losses
HOURS = [3.0, 6.0, 10.0, 13.0, 17.0, 20.0]
DURATION = 4
N_FEEDERS = 6
SINGLE = [(10, 10.0), (50, 20.0)]
DELAY0 = 65                                   # arrival delay d (intervals) is stored as chr(DELAY0 + d); "-" = never
TOPOLOGY = ("meter_id", "feeder", "concentrator_id", "pv_kw")


def attacks():
    """The attack library: id -> one shahid.live event (the scenario form shahid.live.validate returns)."""
    out = {}
    for h in HOURS:
        for f in range(N_FEEDERS):
            out[f"cut-f{f}-{int(h):02d}"] = {"type": "outage", "feeder": f, "hour": h, "duration_steps": DURATION}
        for c in range(N_FEEDERS):
            out[f"data-c{c}-{int(h):02d}"] = {"type": "comms_failure", "concentrator": c, "hour": h,
                                             "duration_steps": DURATION}
    for m, h in SINGLE:
        out[f"data-m{m}-{int(h):02d}"] = {"type": "comms_failure", "meters": [m], "hour": h, "duration_steps": DURATION}
    return out


def _one(item):
    """Run one injected day (in a worker process); cached. Returns (id, path of its live.json)."""
    from shahid import live
    aid, ev = item
    out = CACHE / aid
    if not (out / "live.json").exists():
        live.run(BASE, [ev], out=out)
    return aid, out / "live.json"


def pack_arrival(arrival):
    """96 rows x n meters of arrival intervals (-1 never) -> one string per row: chr(DELAY0 + delay) or '-'."""
    rows = []
    for t, row in enumerate(arrival):
        s = []
        for a in row:
            if a < 0:
                s.append("-")
            else:
                d = a - t
                if not 0 <= d <= 57:
                    raise ValueError(f"arrival delay {d} out of the packed range")
                s.append(chr(DELAY0 + d))
        rows.append("".join(s))
    return rows


def unpack_arrival(rows):
    return [[-1 if ch == "-" else t + ord(ch) - DELAY0 for ch in row] for t, row in enumerate(rows)]


def compact_group(g):
    rec = g.get("record") or {}
    keep_rec = ("onset", "decided_at", "latency_intervals", "cause", "probability", "runner_up", "abstain_reason",
                "evidence", "evidence_raw", "witness")
    esc = g.get("escalation") or {}
    return {
        "onset": g["onset"], "n_meters": g["n_meters"], "meters": g["meters"],
        "verdict": g.get("verdict"), "posterior_comms": g.get("posterior_comms"), "decided_lead": g.get("decided_lead"),
        "leads": [{k: ld.get(k) for k in ("lead", "R", "M", "sd_O", "sd_C", "posterior_comms")}
                  for ld in g.get("leads", [])],
        "record": {k: rec[k] for k in keep_rec if k in rec},
        "explanation": g.get("explanation"),
        "escalation": {k: esc[k] for k in ("rule", "action", "handled_by", "urgency", "queue", "reason",
                                           "fits_neither", "verdict_withheld") if k in esc},
    }


def _r4(v):
    """Display rounding; a missing reading (the witness-fault paths of the all_paths day) stays missing."""
    return None if v is None else round(v, 4)


def compact(doc):
    """The part of a stored replay the page reads (copied; arrival packed; trace rounded for display)."""
    health = [{"meter": f.get("meter"), "kind": f.get("kind"), "explanation": f.get("explanation"),
               "human": (f.get("route") or {}).get("human")}
              for f in (doc.get("meter_health") or {}).get("findings", [])]
    out = {"scenario": doc["scenario"], "description": doc["description"], "grid": doc["grid"], "note": doc["note"],
           "command": doc["stamp"]["command"], "commit": doc["stamp"]["commit"],
           **{k: doc[k] for k in TOPOLOGY},
           "trace": [[r["interval_start"], _r4(r["transformer_kwh"]), _r4(r["reporting_meters_kwh"]),
                      _r4(r["gap_kwh"]), r["n_reporting"]] for r in doc["trace"]],
           "arrival": pack_arrival(doc["arrival"]),
           "groups": [compact_group(g) for g in doc["groups"]], "meter_health": health}
    if "live" in doc:
        out["live"] = doc["live"]
    return out


def precompute(workers=2):
    """Run every attack of the library through shahid.live (cached) and write ui/web/attacks.json (packed)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    lib = attacks()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for aid, _ in ex.map(_one, lib.items()):
            print("done", aid, flush=True)
    pool, index, days, topo, commits = [], {}, {}, None, set()
    for aid in lib:
        doc = compact(json.loads((CACHE / aid / "live.json").read_text(encoding="utf8")))
        t = {k: doc.pop(k) for k in TOPOLOGY}
        if topo is None:
            topo = t
        elif t != topo:
            raise ValueError(f"{aid}: topology differs from the other attack days")
        refs = []
        for g in doc.pop("groups"):
            key = json.dumps(g, sort_keys=True)
            if key not in index:
                index[key] = len(pool)
                pool.append(g)
            refs.append(index[key])
        commits.add(doc["commit"])
        days[aid] = {**doc, "groups": refs}
    data = {"note": "SIMULATED; each day is the calm day with one injected event, computed by shahid.live "
                    "(the console's live injection); a demonstration, not a measurement",
            "command": "python -m shahid.web_demo precompute", "commits": sorted(commits),
            "base": BASE, "events": lib, "topology": topo, "pool": pool, "days": days}
    ATTACKS.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")), encoding="utf8", newline="\n")
    print("wrote", ATTACKS.relative_to(ROOT).as_posix(), len(days), "days,", len(pool), "distinct groups")


def readme_results():
    """The results table of README.md (section '## Results'): every number in it is ledger-checked (check_numbers)."""
    text = README.read_text(encoding="utf8")
    sec = text.split("\n## Results", 1)[1].split("\n## ", 1)[0]
    rows = [ln for ln in sec.splitlines() if ln.startswith("|")]
    cells = [[c.strip() for c in ln.strip("|").split("|")] for ln in rows]
    cells = [c for c in cells if not all(re.fullmatch(r":?-+:?", x) for x in c)]
    return {"header": cells[0], "rows": cells[1:]}


def page_data():
    fp = json.loads(PARAMS.read_text(encoding="utf8"))
    p = {**fp["fitted"], **fp["thresholds"]["bayes"]}   # shahid.demo_day.frozen_params
    params = {k: p[k] for k in ("K", "L_max", "t_df", "prior_comms", "abstain_band", "min_expected_kwh")}
    days, logs = {}, {}
    for name in DAYS:
        days[name] = compact(json.loads((DEMO / f"{name}.json").read_text(encoding="utf8")))
        lines = [x for x in (DEMO / f"{name}_log.jsonl").read_text(encoding="utf8").split("\n") if x]
        logs[name] = {"lines": lines,
                      "anchor": json.loads((DEMO / f"{name}_log.jsonl.anchor").read_text(encoding="utf8"))}
    return {"params": params, "order": DAYS, "days": days, "logs": logs,
            "attacks": json.loads(ATTACKS.read_text(encoding="utf8")), "results": readme_results()}


def build(out=OUT):
    """Write the single-file page: template + style + core + app + data. Deterministic (no date, no HEAD commit)."""
    tpl = (WEB_SRC / "template.html").read_text(encoding="utf8")
    data = json.dumps(page_data(), sort_keys=True, separators=(",", ":"), ensure_ascii=True).replace("</", "<\\/")
    html = (tpl.replace("/*@STYLE@*/", (WEB_SRC / "style.css").read_text(encoding="utf8"))
               .replace("/*@CORE@*/", (WEB_SRC / "core.js").read_text(encoding="utf8"))
               .replace("/*@APP@*/", (WEB_SRC / "app.js").read_text(encoding="utf8"))
               .replace("@DATA@", data))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf8", newline="\n")
    print("wrote", out.as_posix() if not out.is_relative_to(ROOT) else out.relative_to(ROOT).as_posix(),
          f"{len(html.encode('utf8')) / 1e6:.2f} MB")
    return out


FIGURE = ROOT / "docs" / "figures" / "web_demo.png"
FIGURE_VIEW = "#day=feeder_outage_morning&t=27&g=5"   # the page's deep link: day, replay interval, silent group
BROWSERS = [r"C:/Program Files/Google/Chrome/Application/chrome.exe",
            r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
            r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
            "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]


def screenshot(out=FIGURE, browser=None):
    """The README figure: the SIMULATED page at the 06:00 feeder outage's decision, 1440x1120, headless browser.
    The page is a local file whose policy forbids every network request; the browser profile is a temporary folder."""
    import os
    import subprocess
    import tempfile
    exe = browser or os.environ.get("SHAHID_BROWSER") or next((b for b in BROWSERS if Path(b).exists()), None)
    if not exe:
        raise SystemExit("no Chrome or Edge found: set SHAHID_BROWSER to the browser executable")
    out = Path(out)
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                        f"--user-data-dir={prof}", "--virtual-time-budget=3000", "--window-size=1440,1120",
                        f"--screenshot={out}", OUT.as_uri() + FIGURE_VIEW], check=True, capture_output=True)
    print(f"wrote {out.relative_to(ROOT).as_posix()} (SIMULATED page, {FIGURE_VIEW})")


def main(argv):
    if argv[:1] == ["precompute"]:
        precompute(int(argv[1]) if len(argv) > 1 else 2)
    elif argv[:1] == ["build"]:
        build(argv[1] if len(argv) > 1 else OUT)
    elif argv[:1] == ["screenshot"]:
        screenshot(argv[1] if len(argv) > 1 else FIGURE)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
