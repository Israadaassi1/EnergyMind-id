"""The console's link to SHAHID Stage (stage/README.md): shown only when the built page exists, and it opens the stage
at the console's own day and replay time. Streamlit serves ui/static/ (server.enableStaticServing)."""
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ui"))
import state  # noqa: E402


@pytest.fixture(autouse=True)
def session_log(tmp_path, monkeypatch):
    monkeypatch.setenv("SHAHID_OPLOG", str(tmp_path / "operator_log.jsonl"))


def run(monkeypatch, page, **params):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("SHAHID_STAGE_PAGE", str(page))
    at = AppTest.from_file(str(ROOT / "ui" / "app.py"), default_timeout=240)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def stage_links(at):
    return [b for b in at.get("link_button") if "3D stage" in b.proto.label]


def test_link_opens_the_stage_at_the_consoles_day_and_time(tmp_path, monkeypatch):
    page = tmp_path / "shahid-stage.html"
    page.write_text("<!DOCTYPE html>", encoding="utf8")
    at = run(monkeypatch, page, scenario="feeder_outage", cursor="10:15")  # the console's URL carries the clock
    assert at.session_state["cursor"] == 41  # 10:15, the time the stage shows at t=41 (stage/check_ui.py)
    (b,) = stage_links(at)
    assert b.proto.url == "app/static/shahid-stage.html?s=feeder_outage&t=41"
    at.session_state["cursor"] = 50
    at.run()
    assert [x.proto.url for x in stage_links(at)] == ["app/static/shahid-stage.html?s=feeder_outage&t=50"]


def test_no_link_without_the_built_page(tmp_path, monkeypatch):
    assert stage_links(run(monkeypatch, tmp_path / "missing.html", scenario="showcase")) == []


def test_no_link_for_a_live_injection(tmp_path, monkeypatch):
    page = tmp_path / "shahid-stage.html"
    page.write_text("<!DOCTYPE html>", encoding="utf8")
    if state.LIVE_NAME not in state.scenarios():
        pytest.skip("no live injection on disk")
    assert stage_links(run(monkeypatch, page, scenario=state.LIVE_NAME)) == []


def test_static_serving_is_on():
    cfg = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf8"))
    assert cfg["server"]["enableStaticServing"] is True
