"""The look-ahead of the replay's weekly meter-health review (LIMITATIONS 17, A-MH-REVIEW). SIMULATED.
demo_day.meter_health reads every reading of the week before the replayed day, including readings delivered after
00:00, and its findings are shown from 00:00. The stored days keep that until a restamp (I7). This test reruns every
committed scenario and checks that the findings are the same when only the readings arrived by 00:00 are read, and
that they equal the stored findings: on these days the look-ahead changes nothing. A property of these days only."""
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from shahid import demo_day, detect, p12_meter_health, scenario
from shahid.cp5_compare import inputs_of

ROOT = Path(__file__).resolve().parents[1]
NAMES = list(yaml.safe_load(open(demo_day.CFG, encoding="utf8"))["scenarios"])
MCFG = yaml.safe_load(open(demo_day.MONITOR, encoding="utf8"))
_LATE = {}


def _key(fs):
    return sorted((f["meter"], f["rule"], f["kind"]) for f in fs)


@pytest.mark.parametrize("name", NAMES)
def test_meter_health_findings_do_not_rest_on_readings_delivered_after_midnight(name):
    cfg, _, day0 = demo_day.scenario_cfg(name)
    _, ids, E, A, _ = detect.arrays(inputs_of(scenario.simulate(cfg)))
    week = day0 // 96 // 7 - 1
    known = E[:day0].copy()
    known[~(A[:day0] <= day0)] = np.nan
    _LATE[name] = bool((np.isfinite(A[day0 - 7 * 96:day0]) & (A[day0 - 7 * 96:day0] > day0)).any())
    full = _key(p12_meter_health.replay_findings(E[:day0], ids, MCFG, week))
    assert _key(p12_meter_health.replay_findings(known, ids, MCFG, week)) == full
    stored = json.loads((ROOT / "results" / "demo" / f"{name}.json").read_text(encoding="utf8"))["meter_health"]
    assert _key(stored["findings"]) == full and stored["week"] == week


def test_the_check_is_not_empty():
    """At least one committed day has a reading of its reviewed week delivered after 00:00 (else the test above checks
    nothing). Runs after the parametrised test in file order."""
    if len(_LATE) < len(NAMES):
        pytest.skip("run with the whole file")
    assert any(_LATE.values())
