"""The look-ahead of the replay's weekly meter-health review (LIMITATIONS 17, A-MH-REVIEW). SIMULATED.
demo_day.meter_health reads every reading of the week before the replayed day, including readings delivered after
00:00, and its findings are shown from 00:00. The stored days keep that until a restamp (I7). These tests rerun every
committed scenario once (module fixture) and check that every reviewed week holds readings delivered after 00:00,
and that the full findings (every field) are the same when only the readings arrived by 00:00 are read, and equal
the stored ones: on these days the look-ahead changes nothing. A property of these days only."""
import json
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

from shahid import demo_day, detect, p12_meter_health, scenario
from shahid.cp5_compare import inputs_of

ROOT = Path(__file__).resolve().parents[1]
NAMES = list(yaml.safe_load(open(demo_day.CFG, encoding="utf8"))["scenarios"])
MCFG = yaml.safe_load(open(demo_day.MONITOR, encoding="utf8"))


def _plain(x):
    """JSON-plain findings as the stored day holds them: numpy to Python, NaN to None (demo_day.meter_health)."""
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if hasattr(x, "item"):
        x = x.item()
    return None if isinstance(x, float) and math.isnan(x) else x


def _sorted(fs):
    return sorted((_plain(f) for f in fs), key=lambda f: json.dumps(f, sort_keys=True, default=str))


@pytest.fixture(scope="module")
def days():
    out = {}
    for name in NAMES:
        cfg, _, day0 = demo_day.scenario_cfg(name)
        _, ids, E, A, _ = detect.arrays(inputs_of(scenario.simulate(cfg)))
        week = day0 // 96 // 7 - 1
        known = E[:day0].copy()
        known[~(A[:day0] <= day0)] = np.nan
        wk = A[day0 - 7 * 96:day0]
        out[name] = {"week": week, "late": bool((np.isfinite(wk) & (wk > day0)).any()),
                     "full": _sorted(p12_meter_health.replay_findings(E[:day0], ids, MCFG, week)),
                     "known": _sorted(p12_meter_health.replay_findings(known, ids, MCFG, week))}
    return out


@pytest.mark.parametrize("name", NAMES)
def test_meter_health_findings_do_not_rest_on_readings_delivered_after_midnight(days, name):
    d = days[name]
    assert d["known"] == d["full"]
    stored = json.loads((ROOT / "results" / "demo" / f"{name}.json").read_text(encoding="utf8"))["meter_health"]
    assert _sorted(stored["findings"]) == d["full"] and stored["week"] == d["week"]


def test_every_reviewed_week_holds_a_reading_delivered_after_midnight(days):
    """Else the test above would check nothing on that day."""
    assert all(d["late"] for d in days.values())
