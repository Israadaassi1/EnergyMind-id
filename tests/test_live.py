"""Live injection (T40): an injected day runs the stored pipeline unchanged, the detector never sees the injection,
the output stays out of results/, and the console injects, opens and labels the day without an exception.
SIMULATED; a live day is a demonstration, never a measurement."""
import json
import math
import os
import sys
from pathlib import Path

import pytest

from shahid import demo_day, live

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"
sys.path.insert(0, str(UI))
import state  # noqa: E402

FEEDER_OUTAGE = {"type": "outage", "feeder": 3, "hour": 10.0, "duration_steps": 8}  # the stored feeder_outage event


def _strip(o):
    """A stored replay without what legitimately differs: the detector version tag carries the commit."""
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if k != "version"}
    if isinstance(o, list):
        return [_strip(v) for v in o]
    return "bayes@*" if isinstance(o, str) and o.startswith("bayes@") else o


@pytest.fixture(scope="module")
def live_day(tmp_path_factory):
    out = tmp_path_factory.mktemp("live")
    seen = {}
    orig = demo_day.replay

    def spy(inputs, *a, **k):  # what the detector is given
        seen["inputs"] = set(inputs)
        return orig(inputs, *a, **k)

    demo_day.replay = spy
    try:
        path = live.run("calm", [FEEDER_OUTAGE], out=out)
    finally:
        demo_day.replay = orig
    return json.loads(Path(path).read_text(encoding="utf8")), out, seen


def _same(a, b, path="", exact=False):
    """Equal structure, keys, strings, ints and booleans; floats equal to the last bits only if `exact`. The AC power
    flow is compiled code whose floats differ in the last bits on another CPU or OS (CIFIX, 2 Dec), so elsewhere a
    float may differ by a relative 1e-9 at most; every verdict, route and text must still match exactly."""
    if isinstance(a, float) or isinstance(b, float):
        assert not isinstance(a, bool) and not isinstance(b, bool), path
        assert (a == b) if exact else math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12), (path, a, b)
    elif isinstance(a, dict):
        assert isinstance(b, dict) and set(a) == set(b), path
        for k in a:
            _same(a[k], b[k], f"{path}.{k}", exact)
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{path}[{i}]", exact)
    else:
        assert type(a) is type(b) and a == b, (path, a, b)


def _compare_with_stored(doc, exact):
    stored = json.loads((ROOT / "results" / "demo" / "feeder_outage.json").read_text(encoding="utf8"))
    skip = {"stamp", "scenario", "description", "live"}
    assert set(doc) - skip == set(stored) - skip
    for k in set(doc) - skip:
        _same(_strip(doc[k]), _strip(stored[k]), k, exact)


def test_injected_day_equals_the_stored_replay_of_the_same_event(live_day):
    _compare_with_stored(live_day[0], exact=False)


@pytest.mark.skipif(os.environ.get("SHAHID_REFERENCE_MACHINE") != "1",
                    reason="bit-identical power-flow floats hold on the reference machine only "
                           "(set SHAHID_REFERENCE_MACHINE=1 there); floats differ in the last bits elsewhere")
def test_injected_day_is_bit_identical_to_the_stored_replay_on_the_reference_machine(live_day):
    _compare_with_stored(live_day[0], exact=True)


def test_detector_sees_observed_and_context_tables_only(live_day):
    doc, _, seen = live_day
    assert seen["inputs"] == {"readings", "trafo", "meters", "zones"}
    assert doc["live"]["injected"] == [FEEDER_OUTAGE]  # stored beside the replay, for the banner only
    assert "injected" not in json.dumps(doc["groups"])


def test_live_day_is_written_outside_results_with_a_valid_chain(live_day):
    from shahid.explain import verify_log
    _, out, _ = live_day
    assert sorted(p.name for p in out.iterdir()) == ["live.json", "live_log.jsonl", "live_log.jsonl.anchor"]
    assert verify_log(out / "live_log.jsonl")[0]
    assert live.LIVE_DIR == ROOT / "ui" / "live" and "ui/live/" in (ROOT / ".gitignore").read_text(encoding="utf8")


def test_no_live_route_dispatches_or_automates_an_outage(live_day):
    doc, _, _ = live_day
    for g in doc["groups"]:
        r = g["escalation"]
        assert not (g["verdict"] == "OUTAGE" and r["handled_by"] == "AUTOMATED")
        assert "dispatch" not in json.dumps(r).lower()


@pytest.mark.parametrize("events, reason", [
    ([], "between 1 and"),
    ([dict(FEEDER_OUTAGE)] * 5, "between 1 and"),
    ([{**FEEDER_OUTAGE, "feeder": 99}], "feeder must be"),
    ([{**FEEDER_OUTAGE, "hour": 10.1}], "15-minute grid"),
    ([{**FEEDER_OUTAGE, "duration_steps": 0}], "duration must be"),
    ([{**FEEDER_OUTAGE, "hour": 22.0, "duration_steps": 16}], "end within"),
    ([{**FEEDER_OUTAGE, "hour": 23.5, "duration_steps": 4}], "no event that starts after 22:30"),
    ([{**FEEDER_OUTAGE, "duration_steps": 1}], "at least 2 intervals"),
    ([{"type": "comms_failure", "concentrator": 1, "meters": [3], "hour": 9.0, "duration_steps": 4}], "one concentrator or one meter"),
    ([{"type": "comms_failure", "meters": [10_000], "hour": 9.0, "duration_steps": 4}], "meter must be"),
    ([{"type": "load_change", "hour": 9.0, "duration_steps": 4}], "outage or comms_failure"),
])
def test_validate_rejects_with_a_plain_reason(events, reason):
    with pytest.raises(ValueError, match=reason):
        live.validate("calm", events)
    with pytest.raises(ValueError, match="unknown base day"):
        live.validate("no_such_day", [FEEDER_OUTAGE])


def test_cli_spec_round_trip():
    for s in ("outage:feeder=3@10:00+8", "comms:concentrator=2@14:00+12", "comms:meter=10@17:15+8"):
        assert live.spec_of(live.parse(s)) == s
    with pytest.raises(ValueError):
        live.parse("outage:meter=3@10:00+8")


def test_console_injects_opens_and_labels_the_live_day(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("SHAHID_OPLOG", str(tmp_path / "operator_log.jsonl"))
    monkeypatch.setattr(state, "LIVE", tmp_path / "live")
    at = AppTest.from_file(str(UI / "app.py"), default_timeout=300)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    at.session_state["live_kind"] = "Data concentrator fails"
    at.run()
    at.session_state["live_target_concentrator"] = 2
    at.session_state["live_time"] = 56  # 14:00
    at.session_state["live_dur"] = 12
    at.run()
    next(b for b in at.button if b.label == "Inject and decide").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["scenario"] == state.LIVE_NAME
    assert any("LIVE INJECTION" in w.value for w in at.warning)
    assert (tmp_path / "live" / "live.json").exists()
    spec = state.spec(state.LIVE_NAME)
    assert spec["injected"] == [{"type": "comms_failure", "concentrator": 2, "hour": 14.0, "duration_steps": 12}]
    assert at.session_state["cursor"] == spec["default_cursor"] == 56 + live.LEAD


def test_console_refuses_a_fifth_event_with_a_message(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("SHAHID_OPLOG", str(tmp_path / "operator_log.jsonl"))
    monkeypatch.setattr(state, "LIVE", tmp_path / "live")
    at = AppTest.from_file(str(UI / "app.py"), default_timeout=120)
    at.run()
    for _ in range(5):
        next(b for b in at.button if b.label == "Add").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.session_state["live_events"]) == 4
    assert any("At most 4" in e.value for e in at.error)
