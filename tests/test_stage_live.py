"""Live injection in the 3D stage (stage/serve.py): the same engine and the same day as the console's, refusals in plain
words, this machine only, and nothing written outside ui/live."""
import http.client
import json
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT / "stage" / "serve.py").exists():  # an export without the stage sources
    pytest.skip("stage/ not present", allow_module_level=True)
sys.path.insert(0, str(ROOT / "stage"))

import serve

CUT = {"type": "outage", "feeder": 3, "hour": 6, "duration_steps": 8}


@pytest.fixture
def ask(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    monkeypatch.setenv("SHAHID_SERIAL", "1")
    from shahid import world
    monkeypatch.setattr(world, "load_grid", world.load_grid)  # the kept grid files go back after the test
    _, export = serve.engine()
    monkeypatch.setattr(export.state, "LIVE", tmp_path)
    page = tmp_path / "page.html"
    page.write_text('<!DOCTYPE html>\n<html lang="en">\n</html>', encoding="utf8")
    monkeypatch.setattr(serve, "PAGE", page)
    srv = serve.serve(0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]

    def send(method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=300)
        h = {"Content-Type": "application/json", "Host": f"127.0.0.1:{port}", **{k.replace("_", "-"): v for k, v in headers.items()}}
        c.request(method, path, body if body is None or isinstance(body, str) else json.dumps(body), h)
        r = c.getresponse()
        data = r.read().decode("utf8")
        c.close()
        return r.status, json.loads(data) if "json" in r.headers["Content-Type"] else data
    yield send
    srv.shutdown()
    srv.server_close()


def test_only_this_machines_own_page(ask):
    good = {"base": "calm", "events": [CUT]}
    assert ask("POST", "/api/inject", good, Host="evil.example")[0] == 403
    assert ask("POST", "/api/inject", good, Origin="http://evil.example")[0] == 403
    assert ask("POST", "/api/inject", good, Content_Type="text/plain")[0] == 403  # a form another site could send
    assert ask("GET", "/", Host="evil.example")[0] == 403
    assert ask("GET", "/../configs/defaults.yaml")[0] == 404


def test_refusals_are_plain_sentences(ask):
    for body in ("not json", "[]", {"base": "calm"}, {"base": 3, "events": []}, {"base": "calm", "events": ["x"]}):
        assert ask("POST", "/api/inject", body) == (400, {"error": "the request cannot be read"})
    for ev, words in (({**CUT, "hour": 23}, "22:30"), ({**CUT, "duration_steps": 1}, "30 minutes"), ({**CUT, "feeder": 99}, "Feeder must be")):
        code, r = ask("POST", "/api/inject", {"base": "calm", "events": [ev]})
        assert code == 422 and words in r["error"] and r["error"].endswith(".")
    assert ask("POST", "/api/inject", {"base": "nowhere", "events": [CUT]})[0] == 422


def test_a_crash_shows_no_traceback(ask, monkeypatch, capsys):
    monkeypatch.setattr(serve, "inject", lambda *a: 1 / 0)
    assert ask("POST", "/api/inject", {"base": "calm", "events": [CUT]}) == (500, {"error": serve.FAILED})
    assert "ZeroDivisionError" in capsys.readouterr().err
    assert not serve.lock.locked()


def test_the_page_gets_the_engines_limits(ask):
    from shahid import live
    code, html = ask("GET", "/")
    k, last, _ = live.detector_limits()
    tag = html.split('data-live="')[1].split('"')[0].replace("&quot;", '"')
    assert code == 200 and json.loads(tag) == {"min_steps": k, "max_steps": live.MAX_DURATION, "last_start": last, "max_events": live.MAX_EVENTS}


def test_the_injected_day_is_the_consoles_day(ask, tmp_path, monkeypatch):
    """The grid kept in memory changes nothing: equal by value to the stored day of the same events, with the plain engine."""
    _, export = serve.engine()
    code, day = ask("POST", "/api/inject", {"base": "calm", "events": [CUT]})
    assert code == 200 and day["injected"] == [CUT] and "SIMULATED" in day["description"]
    got = json.loads((tmp_path / "live.json").read_text(encoding="utf8"))
    want = json.loads((ROOT / "results" / "demo" / "feeder_outage_morning.json").read_text(encoding="utf8"))
    assert [(g["onset"], g["meters"], g["verdict"]) for g in got["groups"]] == [(g["onset"], g["meters"], g["verdict"]) for g in want["groups"]]
    assert [g["explanation"] for g in got["groups"]] == [g["explanation"] for g in want["groups"]]
    big = max(day["groups"], key=lambda g: g["n"])
    assert big["final"] == "OUTAGE" and big["handled_by"] == "HUMAN"  # never a crew sent by itself (I5)
    for c in range(big["onset_i"], big["decided_i"]):  # no verdict before the console shows one
        assert all(x["shown"] == "UNCERTAIN" for x in day["frames"][c]["g"] if x["g"] == big["index"])
    assert day["pages"]["log"]["ok"] and day["pages"]["log"]["file"] == "ui/live/live_log.jsonl"
    # a second event gives a second day, not the one before
    code, other = ask("POST", "/api/inject", {"base": "calm", "events": [{"type": "comms_failure", "concentrator": 2, "hour": 14, "duration_steps": 12}]})
    assert code == 200 and max(other["groups"], key=lambda g: g["n"])["final"] == "COMMS_FAILURE" and other["description"] != day["description"]
    # and it never enters the page built from the stored days
    names = []
    monkeypatch.setattr(export, "export", lambda n: names.append(n) or {})
    monkeypatch.setattr(export, "OUT", ROOT / "stage" / "data" / "test_only.js")
    monkeypatch.setattr(export.pages_export, "project", dict)
    assert "live" in export.state.scenarios()
    try:
        export.main()
    finally:
        export.OUT.unlink(missing_ok=True)
    assert names and "live" not in names
