"""Robust balance of the research paper (protocol 17): with no change switched on it is version 1's evidence."""
import importlib.util
import json
from pathlib import Path

import numpy as np

from shahid import detect

spec = importlib.util.spec_from_file_location("paper_robust_balance", Path("scripts/paper_robust_balance.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def _inputs():
    fp = json.load(open("results/detector_params.json"))
    p = {**detect.DEFAULTS, **fp["fitted"], **fp["thresholds"]["bayes"]}
    return p, R.groups_of(detect.load_inputs("dataset/episodes_semiurb5_seed101"), p)


def test_no_change_equals_version_1_and_changes_do_something():
    p, (_, _, (E, A, T), gs) = _inputs()
    some = gs[:: max(1, len(gs) // 40)]
    moved = 0
    for t0, g in some:
        a = detect.evidence(E, A, T, t0, g, t0 + p["K"] + 2, p)
        b = R.evidence(E, A, T, t0, g, t0 + p["K"] + 2, p, ())
        assert np.allclose([a["R"], a["M"], a["sd_O"], a["sd_C"]], b, rtol=0, atol=1e-12)
        moved += not np.allclose(b, R.evidence(E, A, T, t0, g, t0 + p["K"] + 2, p, R.VARIANTS["robust"]))
    assert moved == len(some)


def test_gap_model_reads_nothing_from_the_silence():
    """Changing the transformer after the onset must not change the predicted gap: R moves by exactly the change."""
    p, (_, _, (E, A, T), gs) = _inputs()
    t0, g = gs[len(gs) // 2]
    tau = t0 + p["K"] + 2
    T2 = T.copy()
    T2[t0 + 1:tau] += 1.0
    r1 = R.evidence(E, A, T, t0, g, tau, p, ("onset", "gap"))
    r2 = R.evidence(E, A, T2, t0, g, tau, p, ("onset", "gap"))
    assert np.isclose(r2[0] - r1[0], tau - t0 - 1) and np.allclose(r1[1:], r2[1:])
