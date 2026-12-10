"""Protocol 14: tables from stored files, the A3 evidence variant, intervals, labels (fast; small slices only)."""
import inspect
import json

import numpy as np
import pandas as pd
import pytest

from shahid import detect, evaluate, p14_tables as p14, scenario
from shahid.cp5_compare import inputs_of

FROZEN = json.load(open("results/detector_params.json"))
P = {**detect.DEFAULTS, **FROZEN["fitted"], **FROZEN["thresholds"]["bayes"]}


@pytest.fixture(scope="module")
def inputs():
    cfg = scenario.merge(scenario.load_cfg("configs/cp5_episodes.yaml"),
                         {"world": {"start_day": 120, "days": 30}, "seed": 101,
                          "generator": {"n": 12, "first_day": 15}})
    return inputs_of(scenario.simulate(cfg))


def test_evidence_with_history_equals_frozen_evidence(inputs):
    index, meters, E, A, T = detect.arrays(inputs)
    groups = detect.silent_groups(A, P["K"])
    n = 0
    for t0, g in groups.items():
        if t0 < 96 * P["history_days"] or t0 + P["K"] + P["L_max"] > len(T):
            continue
        for L in (0, P["L_max"]):
            a = detect.evidence(E, A, T, t0, g, t0 + P["K"] + L, P)
            b = p14.evidence_gen(E, A, T, t0, g, t0 + P["K"] + L, P)
            assert a == b
        n += 1
        if n >= 8:
            break
    assert n > 0


def test_nohist_variant_is_finite_and_uses_fixed_multipliers(inputs):
    pn = p14.nohist_params(P)
    assert set(pn["rho_by_lead"]) == {0.0} and set(pn["sigma_mult_by_lead"]) == {1.0}
    assert pn["gap_sd"] == P["gap_sd"] and pn["abstain_band"] == P["abstain_band"]
    mu, sd = p14.training_stats(inputs)
    table = p14.evidence_table_gen(inputs, pn, (mu, sd))
    assert len(table) > 0
    d = detect.decide_table(table, "bayes", pn)
    assert d.verdict.isin(["OUTAGE", "COMMS_FAILURE", "UNCERTAIN"]).all()
    assert np.isfinite(d.R).all() and np.isfinite(d.M).all()


def test_exact_poisson_interval_two_events_in_five_years():
    lo, hi = p14.poisson_ci(2, 5.0102669404517455)
    assert lo == pytest.approx(0.0483, abs=1e-3) and hi == pytest.approx(1.4420, abs=1e-3)
    lo0, hi0 = p14.poisson_ci(0, 1.0)
    assert lo0 == 0.0 and hi0 == pytest.approx(3.689, abs=1e-3)
    lo, hi = p14.clopper(0, 100)
    assert lo == 0.0 and 0.03 < hi < 0.04


def test_metrics_match_evaluate_rates():
    t = pd.DataFrame({"cause": ["OUTAGE"] * 6 + ["COMMS_FAILURE"] * 6,
                      "verdict": ["OUTAGE", "OUTAGE", "UNCERTAIN", "MISSED", "COMMS_FAILURE", "OUTAGE",
                                  "COMMS_FAILURE", "COMMS_FAILURE", "UNCERTAIN", "OUTAGE", "COMMS_FAILURE", "MISSED"],
                      "latency_intervals": 2.0})
    m, r = p14.metrics(t), evaluate.rates(t)
    assert m["outage_recall"]["rate"] == r["outage_recall"] and m["comms_recall"]["rate"] == r["comms_recall"]
    assert m["false_outage_rate"]["rate"] == r["false_outage_rate"]
    assert m["missed_outage_rate"]["rate"] == r["missed_outage_rate"]
    assert m["accuracy_when_deciding"]["rate"] == r["accuracy_when_decided"]
    assert m["precision_outage"]["rate"] == r["precision_outage"]
    assert m["coverage"]["rate"] == pytest.approx(1 - r["abstention_rate"] - 2 / 12)  # MISSED is not covered


def test_precision_curve_is_monotone_with_ordered_bands():
    r = p14.wil(40, 100)
    f = p14.rate_ty(2, 5.0)
    c = p14.precision_curve(r, f, 0.9)["curve"]
    pr = [x["precision"] for x in c]
    assert all(a < b for a, b in zip(pr, pr[1:]))
    for x in c:
        lo, hi = x["band_f_poisson"]
        assert lo <= x["precision"] <= hi
        assert x["band_f_and_r"][0] <= lo and hi <= x["band_f_and_r"][1]


def test_reliability_ece_and_safety_cell():
    p = np.array([0.02, 0.05, 0.5, 0.95])
    y = np.array([1, 0, 1, 1])
    rel = p14.reliability(p, y)
    assert rel["n"] == 4 and rel["ece"] == pytest.approx((2 * abs(0.035 - 0.5) + abs(0.5 - 1) + abs(0.95 - 1)) / 4)
    s = p14.safety_cell(p, y)
    assert s["groups_scored_below_0.1"] == 2 and s["of_which_comms"] == 1


def test_display_calibration_is_monotone():
    rng = np.random.default_rng(0)
    p = rng.uniform(0.01, 0.99, 400)
    y = (rng.uniform(size=400) < 0.5 * p + 0.25).astype(float)
    w = p14.fit_display(p, y)
    q = p14.apply_display(w, np.array([0.1, 0.5, 0.9]))
    assert w[1] > 0 and q[0] < q[1] < q[2]


def test_results_table_reads_stored_files_and_agrees_with_cp12():
    rt = p14.results_table()
    assert rt["label"] == "SIMULATED"
    c = json.load(open("results/cp12.json"))["task5_headline"]
    for short, key in [("semiurb5", "dev_test_weeks"), ("urban6", "heldout_urban6"), ("rural3", "untouched_rural3")]:
        row = rt["rows"][short]
        assert row["label"] == "SIMULATED"
        for k in ("outage_recall", "comms_recall", "false_outage_rate", "missed_outage_rate"):
            assert row["pooled"][k]["rate"] == pytest.approx(c[key][k]["rate"])
        assert row["pooled"]["coverage_cp12_convention_verdict_not_uncertain"]["rate"] == pytest.approx(
            c[key]["coverage"]["rate"])
    assert set(rt["rows"]["urban6"]["per_seed"]) == {301, 302, 303}
    assert set(rt["rows"]["rural3"]["per_seed"]) == {501, 502}
    assert "rural2" in rt["rows"] and "semiurb4" in rt["rows"]
    assert any(k.endswith("/v1.1") for k in rt["precision_curve"]["curves"])


def test_detector_side_never_names_labels_and_outputs_are_labelled():
    src = inspect.getsource(p14.evidence_gen).lower()
    assert "label" not in src and "truth" not in src
    full = inspect.getsource(p14)
    import matplotlib.pyplot as plt
    fig = plt.figure()
    p14.label_fig(fig)
    assert any("SIMULATED" in t.get_text() for t in fig.texts)
    plt.close(fig)
    assert p14.A3_LABEL.startswith("rough ablation") and "bias unknown" in p14.A3_LABEL and "A3_LABEL" in full
    assert p14.LABEL == "SIMULATED"


def test_pooled_safety_counts_match_per_grid_and_bootstrap_is_deterministic():
    a, b = p14.pooled_safety(), p14.pooled_safety()
    assert a == b and a["label"] == "SIMULATED"
    for q, nk in (("missed_outage", "n_outage"), ("false_outage", "n_comms")):
        assert a["pooled"][q]["k"] == sum(g[q]["k"] for g in a["per_grid"].values())
        assert a["pooled"][q]["n"] == sum(g[q]["n"] for g in a["per_grid"].values())
        lo, hi = a["pooled"][q]["ci95_exact"]
        assert 0 <= lo <= a["pooled"][q]["rate"] <= hi <= 1
    rt = p14.results_table()["rows"]
    assert a["per_grid"]["urban6"]["missed_outage"]["k"] == rt["urban6"]["pooled"]["missed_outage_rate"]["k"]
    assert set(a["per_grid"]) == {"urban6", "rural3", "rural2", "semiurb4"}
    assert a["cluster_bootstrap"]["B"] == 2000
