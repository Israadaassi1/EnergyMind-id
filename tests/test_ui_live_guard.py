"""The console boundary of the live injection (LIVE, CR-03, D11): an exception of `live.run` never reaches the page as
a traceback, the stored days stay usable, and the traceback goes to stderr. `live.run` is mocked (no simulation).
SIMULATED."""
import sys
from pathlib import Path

import pytest

from shahid import live

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"
sys.path.insert(0, str(UI))
import state  # noqa: E402


@pytest.fixture
def console(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("SHAHID_OPLOG", str(tmp_path / "operator_log.jsonl"))
    monkeypatch.setattr(state, "LIVE", tmp_path / "live")
    at = AppTest.from_file(str(UI / "app.py"), default_timeout=120)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _inject(at):
    next(b for b in at.button if b.label == "Inject and decide").click().run()


def test_console_survives_a_failure_of_live_run(console, monkeypatch, capsys):
    def boom(base, events, out=None):
        raise RuntimeError("simulated failure inside the simulator")

    monkeypatch.setattr(live, "run", boom)
    before = console.session_state["scenario"]
    _inject(console)
    assert not console.exception, [e.value for e in console.exception]
    texts = [e.value for e in console.error]
    assert any(t.startswith("The live day could not be computed. The stored days are unchanged") for t in texts)
    assert not any("RuntimeError" in t or "Traceback" in t for t in texts)  # no traceback on the page
    assert console.session_state["scenario"] == before != state.LIVE_NAME   # the stored day stays open
    err = capsys.readouterr().err
    assert "Traceback" in err and "RuntimeError: simulated failure inside the simulator" in err  # not lost (D11)
    next(b for b in console.button if b.label == "Clear").click().run()  # and the console keeps working
    assert not console.exception and console.session_state["live_error"] is None


def test_console_shows_the_limit_as_one_sentence_and_does_not_simulate(console, monkeypatch):
    called = []
    monkeypatch.setattr(live, "run", lambda *a, **k: called.append(a))
    console.session_state["live_time"] = 91  # 22:45
    console.run()
    _inject(console)
    assert not console.exception, [e.value for e in console.exception]
    texts = [e.value for e in console.error]
    assert len(texts) == 1 and "22:30" in texts[0] and texts[0].endswith(".") and not called
    console.session_state["live_time"] = 40
    console.session_state["live_dur"] = 1
    console.run()
    _inject(console)
    assert any("at least 2 intervals" in e.value for e in console.error) and not called


def test_console_survives_an_unreadable_parameter_file(console, monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(live, "PARAMS", tmp_path / "missing.json")  # validate raises OSError, outside live.run
    _inject(console)
    assert not console.exception, [e.value for e in console.exception]
    assert any(e.value.startswith("The live day could not be computed") for e in console.error)
    assert "Traceback" in capsys.readouterr().err
