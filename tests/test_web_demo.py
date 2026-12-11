"""The zero-install web demo (web/shahid_demo.html, built by python -m shahid.web_demo build).

What is checked: the committed page is the build of the committed inputs (no stale page); the page's data is
copied from the stored replays (verdicts, evidence, explanations, routes, the arrival table losslessly packed);
the attack library is exactly the events of shahid.web_demo.attacks(), each run by shahid.live; the page is offline
by construction; and, through Node when it is installed, the page's own computations equal Python's: SHA-256 and
the hash-chain verdict of every committed log (shahid.explain), the evidence strength of every stored lead
(shahid.detect.score, method bayes), and the meter lag of the console (ui.state.meter_view). SIMULATED."""
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from shahid import explain, live, web_demo

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "web" / "shahid_demo.html"


def _page_data():
    html = PAGE.read_text(encoding="utf8")
    m = re.search(r'<script id="shahid-data" type="application/json">(.*?)</script>', html, re.S)
    assert m, "data block missing"
    return json.loads(m.group(1).replace("<\\/", "</"))


def test_committed_page_is_the_build_of_the_committed_inputs(tmp_path):
    out = web_demo.build(tmp_path / "page.html")
    assert out.read_bytes() == PAGE.read_bytes(), "web/shahid_demo.html is stale: run python -m shahid.web_demo build"


def test_page_data_is_copied_from_the_stored_replays():
    data = _page_data()
    assert data["order"] == web_demo.DAYS
    for name in web_demo.DAYS:
        doc = json.loads((ROOT / "results" / "demo" / f"{name}.json").read_text(encoding="utf8"))
        day = data["days"][name]
        assert web_demo.unpack_arrival(day["arrival"]) == doc["arrival"], name
        assert len(day["groups"]) == len(doc["groups"]), name
        for g, s in zip(day["groups"], doc["groups"]):
            for k in ("onset", "n_meters", "meters", "verdict", "posterior_comms", "decided_lead", "explanation"):
                assert g[k] == s.get(k), (name, k)
            for k, v in g["escalation"].items():
                assert v == s["escalation"][k], (name, k)
            assert g["record"]["evidence_raw"] == s["record"]["evidence_raw"] if "evidence_raw" in s["record"] else True
        lines = [x for x in (ROOT / "results" / "demo" / f"{name}_log.jsonl").read_text(encoding="utf8").split("\n") if x]
        assert data["logs"][name]["lines"] == lines, name


def test_attack_library_is_the_defined_events_each_run_by_shahid_live():
    data = json.loads(web_demo.ATTACKS.read_text(encoding="utf8"))
    lib = web_demo.attacks()
    assert data["events"] == lib and set(data["days"]) == set(lib)
    assert data["command"] == "python -m shahid.web_demo precompute"
    for aid, ev in lib.items():
        assert live.validate(web_demo.BASE, [ev]) == [ev], aid
        day = data["days"][aid]
        assert day["live"]["injected"] == [ev], aid
        assert day["command"].startswith("python -m shahid.live calm "), aid
        assert all(0 <= i < len(data["pool"]) for i in day["groups"]), aid


def test_the_page_is_offline_by_construction_and_labelled_simulated():
    html = PAGE.read_text(encoding="utf8")
    assert "default-src 'none'" in html
    head, body = html.split('<script id="shahid-data"', 1)
    for bad in ("<script src", "<link ", "@import", "fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "EventSource"):
        assert bad not in html, bad
    assert not re.search(r"https?://", head), "no URL outside the data block"
    assert "SIMULATED" in head


NODE = shutil.which("node")
JS = r"""
const fs = require('fs');
const C = require(process.argv[2]);
const data = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const strings = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const out = {sha: strings.map(C.sha256hex), chains: {}, tamper: {}, posts: [], verdicts: [], lags: {}};
const P = data.params;
const unpack = (rows) => rows.map((row, t) => Array.from(row, (ch) => ch === '-' ? -1 : t + ch.charCodeAt(0) - 65));
for (const name of data.order) {
  const L = data.logs[name];
  out.chains[name] = C.verifyChain(L.lines, L.anchor);
  const edit = L.lines.slice(); const i = edit.findIndex((l) => l.includes('"cause": "OUTAGE"') || l.includes('"cause": "COMMS_FAILURE"'));
  edit[i] = edit[i].replace(/"cause": "(OUTAGE|COMMS_FAILURE)"/, (m, c) => '"cause": "' + (c === 'OUTAGE' ? 'COMMS_FAILURE' : 'OUTAGE') + '"');
  if (edit[i] === L.lines[i]) throw new Error('edit did not change the line');
  const del = L.lines.slice(); del.splice(1, 1);
  out.tamper[name] = [C.verifyChain(edit, L.anchor), C.verifyChain(del, L.anchor), C.verifyChain(L.lines.slice(0, -1), L.anchor)];
  const day = data.days[name]; const arr = unpack(day.arrival);
  out.lags[name] = [0, 24, 41, 60, 95].map((c) => day.meter_id.map((_, m) => C.meterLag(arr, c, m)));
}
const groups = [].concat(...data.order.map((n) => data.days[n].groups), data.attacks.pool);
for (const g of groups) {
  for (const l of g.leads) if (l.posterior_comms !== null) out.posts.push([C.evidenceStrength(l.R, l.M, l.sd_O, l.sd_C, P).post, l.posterior_comms]);
  const l = g.leads[g.decided_lead];
  if (l && l.posterior_comms !== null) out.verdicts.push([C.evidenceStrength(l.R, l.M, l.sd_O, l.sd_C, P).verdict, g.verdict]);
}
process.stdout.write(JSON.stringify(out));
"""


@pytest.mark.skipif(NODE is None, reason="Node.js not installed: the page's JavaScript is not run")
def test_page_computations_equal_python(tmp_path):
    from ui import state
    data = _page_data()
    (tmp_path / "data.json").write_text(json.dumps(data), encoding="utf8")
    strings = ["", "abc", "SHAHID é☃", "x" * 1000] + [ln for n in data["order"] for ln in data["logs"][n]["lines"][:2]]
    (tmp_path / "strings.json").write_text(json.dumps(strings), encoding="utf8")
    (tmp_path / "check.js").write_text(JS, encoding="utf8")
    res = subprocess.run([NODE, str(tmp_path / "check.js"), str(ROOT / "ui" / "web" / "core.js"), str(tmp_path / "data.json"),
                          str(tmp_path / "strings.json")], capture_output=True, text=True, timeout=300)
    assert res.returncode == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["sha"] == [hashlib.sha256(s.encode("utf8")).hexdigest() for s in strings]
    for name in data["order"]:
        ok, reason, _ = explain.verify_log_ex(ROOT / "results" / "demo" / f"{name}_log.jsonl")
        assert ok and out["chains"][name]["ok"] and out["chains"][name]["reason"] == reason, name
        assert not any(t["ok"] for t in out["tamper"][name]), name
        doc = json.loads((ROOT / "results" / "demo" / f"{name}.json").read_text(encoding="utf8"))
        for c, lags in zip([0, 24, 41, 60, 95], out["lags"][name]):
            assert lags == [v["lag"] for v in state.meter_view(doc, c)], (name, c)
    assert len(out["posts"]) > 700 and max(abs(a - b) for a, b in out["posts"]) < 1e-12
    assert out["verdicts"] and all(a == b for a, b in out["verdicts"])
