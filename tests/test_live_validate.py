"""Live injection limits (LIVE, CR-02): `live.validate` accepts only what the frozen detector can show in the
replayed day, with a plain reason otherwise. No simulation runs here. The limits are read from
results/detector_params.json, as the detector reads them. SIMULATED."""
import json
from pathlib import Path

import pytest

from shahid import detect, live

ROOT = Path(__file__).resolve().parents[1]
FITTED = json.loads((ROOT / "results" / "detector_params.json").read_text(encoding="utf8"))["fitted"]


def _ev(kind, hour, dur):
    base = {"outage": {"type": "outage", "feeder": 3},
            "concentrator": {"type": "comms_failure", "concentrator": 2},
            "meter": {"type": "comms_failure", "meters": [10]}}[kind]
    return {**base, "hour": hour, "duration_steps": dur}


def test_limits_come_from_the_detector_parameters():
    k, last, need = live.detector_limits()
    assert (k, need) == (FITTED["K"], FITTED["K"] + FITTED["L_max"])
    assert last == 96 - need
    # the same bound as the detector's: an onset at t0 is decided only if t0 + K + L_max <= the series length
    assert live.DAY == 96 and "t0 + p[\"K\"] + p[\"L_max\"] > len(T)" in (ROOT / "shahid" / "detect.py").read_text(encoding="utf8")
    assert detect.DEFAULTS["K"] == FITTED["K"]


def test_limits_follow_a_changed_parameter_file(tmp_path, monkeypatch):
    p = tmp_path / "detector_params.json"
    p.write_text(json.dumps({"fitted": {"K": 3, "L_max": 6}}), encoding="utf8")
    monkeypatch.setattr(live, "PARAMS", p)
    assert live.detector_limits() == (3, 87, 9)
    with pytest.raises(ValueError, match="at least 3 intervals"):
        live.validate("calm", [_ev("outage", 10.0, 2)])
    with pytest.raises(ValueError, match="after 21:45"):
        live.validate("calm", [_ev("outage", 22.0, 4)])


@pytest.mark.parametrize("kind", ["outage", "concentrator", "meter"])
@pytest.mark.parametrize("hour, dur", [(22.5, 4), (22.5, 2), (10.0, 2), (0.0, 2), (10.0, 8)])
def test_validate_accepts_what_the_detector_can_show(kind, hour, dur):
    (ev,) = live.validate("calm", [_ev(kind, hour, dur)])
    assert ev["hour"] == hour and ev["duration_steps"] == dur


@pytest.mark.parametrize("kind", ["outage", "concentrator", "meter"])
@pytest.mark.parametrize("hour", [22.75, 23.0])
def test_validate_rejects_a_start_after_the_last_decided_onset(kind, hour):
    with pytest.raises(ValueError, match=r"no event that starts after 22:30.*start the event at 22:30 or earlier"):
        live.validate("calm", [_ev(kind, hour, 2)])


@pytest.mark.parametrize("kind", ["outage", "concentrator", "meter"])
@pytest.mark.parametrize("hour", [0.0, 10.0, 14.0, 22.5])
def test_validate_rejects_every_one_interval_event(kind, hour):
    with pytest.raises(ValueError, match=r"at least 2 intervals \(30 minutes\)"):
        live.validate("calm", [_ev(kind, hour, 1)])


def test_one_bad_event_among_good_ones_is_refused():
    with pytest.raises(ValueError, match="after 22:30"):
        live.validate("calm", [_ev("outage", 10.0, 4), _ev("meter", 23.0, 2)])


def test_the_command_line_spec_is_checked_the_same_way():
    for spec, ok in [("outage:feeder=3@22:30+4", True), ("outage:feeder=3@22:45+4", False),
                     ("outage:feeder=3@23:00+4", False), ("comms:meter=10@10:00+1", False),
                     ("comms:concentrator=2@14:00+2", True)]:
        if ok:
            live.validate("calm", [live.parse(spec)])
        else:
            with pytest.raises(ValueError):
                live.validate("calm", [live.parse(spec)])
