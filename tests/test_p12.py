"""Protocol 12 monitor: fast paths equal the reference code, rules behave, authority holds, no leak."""
import builtins
import copy
import inspect
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from shahid import p12_meter_health as p12
from shahid.cp8_single_meter import impute
from shahid.p3_single_meter import d2_stat

MCFG = p12.load_yaml("configs/p12_monitor.yaml")
SCFG = p12.load_yaml("configs/p12_study.yaml")


def synthetic(W=16, N=10, seed=0, p_missing=0.01):
    """A small fake year: daily-shaped consumption above 0.1 kWh, 1 Wh register, no clipping (no repeats)."""
    rng = np.random.default_rng(seed)
    n = W * p12.WEEK
    shape = 0.35 + 0.2 * np.sin(np.arange(n) * 2 * np.pi / p12.DAY)[:, None]
    X = np.round(0.1 + np.abs(shape * rng.uniform(0.6, 1.4, N) + rng.normal(0, 0.03, (n, N))), 3)
    T = X.sum(1) * 1.002 + rng.normal(0, 0.02, n)
    E = X.copy()
    E[rng.random(E.shape) < p_missing] = np.nan
    return E, T, X, [f"m{i:03d}" for i in range(N)]


def test_fast_d2_equals_d2_stat():
    E, T, X, _ = synthetic(W=3, N=15)
    a, b = p12.WEEK, 2 * p12.WEEK
    win = p12.D2Window(T, X, a, b)
    ref = d2_stat(T, X, a, b)
    assert np.max(np.abs(win.beta - ref)) <= 1e-9 * np.max(np.abs(ref))
    for m, f in [(3, 0.5), (7, 1.3), (0, 0.0)]:
        x = X[a:b, m] * f
        X2 = X.copy()
        X2[a:b, m] = x
        ref = d2_stat(T, X2, a, b)
        assert np.max(np.abs(win.replace(m, x) - ref)) <= 1e-9 * np.max(np.abs(ref))


def test_impute_col_equals_cp8_impute():
    E, _, _, _ = synthetic(W=6, N=6, p_missing=0.08)
    m, a, b = 2, 20 * p12.DAY, 35 * p12.DAY
    E2 = E.copy()
    seg = E2[a:, m]
    E2[a:, m] = np.where(np.isnan(seg), np.nan, seg * 0.5)
    full = impute(E2)
    col = p12.impute_col(E2[:, m], impute(E)[:, m], a, b)
    assert np.array_equal(col[a:b], full[a:b, m])


def test_cusum_resets_and_gives_direction():
    Z = np.zeros((6, 2))
    Z[:, 0] = 2.0
    Z[:, 1] = -2.0
    al, st, dr, _ = p12.cusum(Z, 0.5, 4.0)
    assert al[:, 0].tolist() == [False, False, True, False, False, True]  # 1.5, 3.0, 4.5 > 4 -> reset
    assert al[:, 1].tolist() == al[:, 0].tolist()
    assert dr[2, 0] == 1 and dr[2, 1] == -1


def test_replay_and_frozen_rules():
    E, _, _, _ = synthetic(W=5, N=4, p_missing=0.0)
    D = p12.DAY
    assert not p12.r1_days(E, MCFG["rules"]["r1"]).any() and not p12.r2_days(E, MCFG["rules"]["r2"]).any()
    E[20 * D:21 * D, 1] = E[19 * D:20 * D, 1]                 # day 20 replays day 19
    E[22 * D + 40:22 * D + 50, 2] = 0.3                       # 10 equal readings on day 22
    E[:, 3] = 0.0                                             # an empty house: repeated zeros
    r1, r2 = p12.r1_days(E, MCFG["rules"]["r1"]), p12.r2_days(E, MCFG["rules"]["r2"])
    assert r1[20, 1] and r1[:, 1].sum() == 1 and not r1[:, 3].any()
    assert r2[22, 2] and r2[:, 2].sum() == 1 and not r2[:, 3].any()
    E[22 * D + 45, 2] = np.nan                                # a missing reading breaks the run
    assert not p12.r2_days(E, MCFG["rules"]["r2"])[22, 2]


def test_routing_never_acts_on_a_customer():
    allowed = set(MCFG["allowed_automatic"])
    assert allowed == {"annotate_low_trust", "open_maintenance_ticket"}
    banned = ("dispatch", "disconnect", "crew", "bill", "customer", "cut")
    assert not any(b in a for a in allowed for b in banned)
    for kind, r in MCFG["routing"].items():
        assert set(r["automatic"]) <= allowed, kind
        if r["class"] in ("H5", "H4_OR_H5"):
            assert r["automatic"] == [], kind
    assert MCFG["routing"]["R1_REPLAY"]["class"] == "H5"
    assert MCFG["routing"]["M_LOW"]["class"] == "H4_OR_H5"
    assert "tampering" in MCFG["routing"]["M_LOW"]["reason"]
    assert MCFG["weekly_review"] is True


def test_week_findings_route_by_direction_and_explain_from_templates():
    ids = ["m000", "m001", "m002", "m003"]
    z = np.array([5.0, -5.0, 0.0, 0.0])
    th = {"theta1": 3.0, "theta2": 6.0}
    no = np.zeros(4, bool)
    f = p12.week_findings(9, ids, z, np.abs(z) > 3, no, np.ones(4, int), np.zeros(4),
                          np.array([0, 0, 1, 0], bool), np.array([0, 0, 0, 1], bool), th, MCFG)
    by = {(x["meter"], x["rule"]): x for x in f}
    low, high = by[("m000", "M1")], by[("m001", "M1")]
    assert low["kind"] == "M_LOW" and low["route"]["automatic"] == [] and "cannot tell" in low["explanation"]
    assert high["kind"] == "M_HIGH" and high["route"]["class"] == "H4" and high["route"]["automatic"]
    assert by[("m002", "R1")]["route"]["class"] == "H5" and by[("m002", "R1")]["route"]["automatic"] == []
    assert by[("m003", "R2")]["route"]["class"] == "H4"
    assert all(x["route"]["weekly_review"] for x in f)


def test_one_alarm_per_meter_week_credited_to_most_human_authority():
    assert p12.meter_week_class({"H4", "H5"}) == "H5"
    assert p12.meter_week_class({"H4", "H4_OR_H5"}) == "H4_OR_H5"
    assert p12.meter_week_class({"H4"}) == "H4" and p12.meter_week_class(set()) is None
    W, N = 4, 3
    f = np.zeros((W, N), bool)
    ff = {"scored": np.ones(N, bool), "Z": np.zeros((W, N)), "m1": f.copy(), "m2": f.copy(),
          "m2dr": np.ones((W, N), int), "m2st": np.zeros((W, N)), "r1": f.copy(), "r2": f.copy(),
          "th": {"theta1": 3.0, "theta2": 6.0}}
    ff["r1"][1, 0] = ff["r2"][1, 0] = True                        # frozen: replay and frozen -> one H5
    ff["Z"][2, 1], ff["m1"][2, 1], ff["r2"][2, 1] = -5.0, True, True  # over-reporting and frozen -> one H4
    ff["Z"][3, 2] = 5.0
    ff["m1"][3, 2] = ff["m2"][3, 2] = ff["r2"][3, 2] = True       # under-reporting and frozen -> H4_OR_H5
    out = p12.false_alarms(ff, np.ones(W, bool), ["a", "b", "c"], MCFG)
    assert out["meter_week_alarms_by_route_class"] == {"H5": 1, "H4": 1, "H4_OR_H5": 1}
    assert out["meter_weeks_R1_and_R2"] == 1 and out["union"]["k"] == 3


def test_monitor_source_never_names_truth_or_labels():
    for fn in p12.MONITOR_FUNCTIONS:
        src = inspect.getsource(fn).lower()
        assert "truth" not in src and "label" not in src, fn.__name__


def test_monitor_reads_only_observed_and_context(tmp_path, monkeypatch):
    from shahid import scenario
    cfg = scenario.merge(scenario.load_cfg("configs/smoke.yaml"),
                         {"world": {"grid": "1-LV-semiurb4--0-sw", "start_day": 100, "days": 4}, "events": []})
    d = scenario.write(scenario.simulate(cfg), tmp_path / "scen", cfg, "test")
    seen = []

    def guard(fn):
        def wrapped(path, *a, **k):
            p = Path(str(path)).as_posix()
            seen.append(p)
            assert "/truth/" not in p and "/labels/" not in p, f"leak: {p}"
            return fn(path, *a, **k)
        return wrapped

    monkeypatch.setattr(pd, "read_parquet", guard(pd.read_parquet))
    monkeypatch.setattr(np, "load", guard(np.load))
    monkeypatch.setattr(builtins, "open", guard(builtins.open))
    ids, E, T = p12.monitor_arrays(p12.load_monitor_inputs(d))
    assert seen and all(("/observed/" in p or "/context/" in p) for p in seen)
    assert E.shape == (len(T), len(ids))


def test_selection_meets_its_target_on_selection_data():
    rng = np.random.default_rng(1)
    Z = rng.standard_normal((52, 100))
    scored = np.ones(100, bool)
    val = p12.week_role_mask(52, 2, [2])
    t1 = p12.select_theta1(Z, val, scored, 0.01)
    assert (np.abs(Z[val]) > t1).mean() <= 0.01
    m2 = MCFG["rules"]["m2"]
    t2, ok = p12.select_theta2(Z, val, scored, 2, m2)
    assert ok and p12.m2_alarms(Z, 2, m2["k"], t2)[val].mean() <= 0.01
    assert p12.m2_alarms(Z, 2, m2["k"], round(t2 - 0.1, 1))[val].mean() > 0.01


def small_study():
    s = copy.deepcopy(SCFG)
    s["settings"] = {"scale": [0.5], "drift": [0.02, -0.02], "gain": [1.0], "replay": [0], "frozen": [0]}
    s["bootstrap_resamples"] = 50
    return s


def test_evaluate_end_to_end_on_synthetic_data_is_deterministic():
    E, T, X, ids = synthetic()
    s = small_study()
    res, rows = p12.evaluate(E, T, X, ids, MCFG, s, "dev", 922, episodes=4)
    res2, rows2 = p12.evaluate(E, T, X, ids, MCFG, s, "dev", 922, episodes=4)
    assert rows.equals(rows2) and res["thresholds"] == res2["thresholds"]
    by = res["E2_E5_by_setting"]
    assert by["replay_0"]["R1"]["detected"]["rate"] == 1.0   # exact repetition: simulator property
    assert by["frozen_0"]["R2"]["detected"]["rate"] == 1.0
    fz = by["frozen_0"]                                        # addendum B: co-firing counted once, as H5
    assert fz["meter_weeks_R1_and_R2"] > 0 and fz["meter_week_alarms_by_route_class"]["H5"] >= fz["meter_weeks_R1_and_R2"]
    for v in by.values():
        assert sum(v["meter_week_alarms_by_route_class"].values()) <= v["corrupted_meter_weeks"]
    e1 = res["E1_on_selection_weeks"]
    assert sum(e1["meter_week_alarms_by_route_class"].values()) == e1["union"]["k"]
    g = rows[rows["class"] == "gain"]                          # gain 1.0 changes nothing: equals the null
    norm = lambda c: [None if pd.isna(v) else int(v) for v in c]  # noqa: E731
    for r in ["M1", "M2", "R1", "R2"]:
        assert norm(g[f"days_{r}"]) == norm(g[f"null_days_{r}"]), r
    assert set(res["hypotheses"]) == {"H12a", "H12b_drift_0.02", "H12b_drift_-0.02"}
    fa = res["E1_false_alarms"]
    assert 0 <= fa["union"]["rate"] <= 1 and set(fa["fa_condition"]) == {"M1", "M2"}
    resv, _ = p12.evaluate(E, T, X, ids, MCFG, s, "variant", 924, th=res["thresholds"], episodes=2)
    assert resv["thresholds"] == res["thresholds"] and "H12c" in resv["hypotheses"]


def test_heavy_subcommands_refuse_without_their_inputs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "configs").mkdir()
    for f in ["p12_monitor.yaml", "p12_study.yaml"]:
        (tmp_path / "configs" / f).write_text(Path(__file__).parents[1].joinpath("configs", f).read_text())
    with pytest.raises(SystemExit, match="dev.json is missing"):
        p12.run_role("variant")
