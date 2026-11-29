"""Escalation policy v1.2 (protocol 11). SIMULATED data only. Fast: fixtures, stored records, one 4-day slice."""
import inspect
import json
import re

import numpy as np
import pandas as pd
import pytest
import yaml

from shahid import detect, explain, p11_policy as Q, policy as P

PARAMS = json.load(open("results/detector_params.json"))
DET = {**detect.DEFAULTS, **PARAMS["fitted"], **PARAMS["thresholds"]["bayes"]}
STEP = pd.Timedelta(minutes=15)
ONSET = pd.Timestamp("2016-06-09 10:00:00")
EQ_FAMS = ["feeder_semiurb5", "cp7_heldout_urban6", "cp6_unmetered_profile_10.0kw", "cp5"]


@pytest.fixture(scope="module")
def cfg():
    return P.load_config(profile="v1_2")  # the registered primary; v1_2m has its own tests


@pytest.fixture(scope="module")
def table():
    return P.load_table()


@pytest.fixture(scope="module")
def stored(cfg, table):
    out = {}
    for f in EQ_FAMS:
        e, g = Q.stored(f)
        out[f] = (e, g, Q.run_profiles(g, cfg, table))
    return out


def scored(R, M, sO, sC, n=36, lat=2):
    v, p, _ = detect.score({"R": R, "M": M, "sd_O": sO, "sd_C": sC}, "bayes", DET)
    rec = P.record_from_values(v, p, n, lat, R, M, sO, sC, onset=ONSET, meters=[f"m{i:03d}" for i in range(n)])
    return v, p, rec


# ------------------------------------------------------------------ F30 and the motivating cases
def test_f30_probe_goes_to_a_human_as_fits_neither(cfg, table):
    v, p, rec = scored(-5.0, 4.65, 0.131, 1.219)
    assert v == "COMMS_FAILURE" and p > 0.99  # the frozen detector's F30 verdict, unchanged
    r = P.route(rec, table, cfg)
    assert r["handled_by"] == "HUMAN" and r["rule"] == "G1-fits-neither"
    assert r["reason"] == "evidence fits neither cause" and r["v1_rule"] == "R3-confident-comms-provisional"


def test_feeder_outage_group_7_goes_to_a_human(cfg, table):
    g = json.load(open("results/demo/feeder_outage.json"))["groups"][7]
    rec = dict(g["record"], evidence_raw={k: g["leads"][g["decided_lead"]][k] for k in ("R", "M", "sd_O", "sd_C")})
    assert explain.escalate(rec, table)["handled_by"] == "AUTOMATED"  # what version 1 shipped
    r = P.route(rec, table, cfg)
    assert r["handled_by"] == "HUMAN" and r["rule"] == "G1-fits-neither"
    rounded = {k: v for k, v in g["record"].items() if k != "evidence_raw"}  # stored records carry raw evidence too
    r2 = P.route(rounded, table, cfg)  # rounded evidence only: same decision
    assert r2["rule"] == "G1-fits-neither" and r2["evidence_precision"] == "rounded"


def test_heldout_episode_175_goes_to_a_human(cfg, table):
    e = pd.read_parquet("results/records/cp7_heldout_urban6__episodes.parquet")
    x = e[(e.method == "bayes") & (e.episode_id == 175) & (e.cause == "OUTAGE")].iloc[0]
    assert x.verdict == "COMMS_FAILURE"
    rec = P.record_from_values(x.verdict, x.p_comms, 3, x.latency_intervals, x.R, x.M, x.sd_O, x.sd_C)
    assert P.route(rec, table, cfg)["rule"] == "G1-fits-neither"


def test_guard_is_mirrored_for_net_export():
    assert P.fits_neither(3.39, -2.10, 0.165, 2.81, 4)       # beyond 0, away from M < 0
    assert not P.fits_neither(-3.0, -2.10, 0.165, 2.81, 4)   # inside the comms range
    assert P.fits_neither(-2.10 - 4.1 * 2.81, -2.10, 0.165, 2.81, 4)


def test_analytic_bound_every_grid_k_leaves_no_confident_comms_unguarded():
    sups = [Q.boundary_sup(k) for k in Q.K_GRID]
    assert all(s < 0.97 for s in sups) and sups == sorted(sups)
    assert Q.boundary_sup(6.2) >= 0.97


def test_no_stored_row_has_an_unguarded_confident_comms(stored, cfg):
    for f, (e, g, _) in stored.items():
        r = Q.f30_rows(g, cfg["guard"]["k"])
        assert r["confident_comms_u_below_0_unflagged"] == 0, f
        assert r["rows_with_unguarded_confident_region"] == 0, f


# ------------------------------------------------------------------ re-check
def readings(arrivals, energy=1.0, onset=ONSET, intervals=1):
    """Readings of the onset interval (and the next ones) arriving `a` intervals after the onset."""
    rows = []
    for m, a in arrivals.items():
        if a is None:
            continue
        for i in range(intervals):
            e = energy[m][i] if isinstance(energy, dict) else energy
            rows.append({"meter_id": m, "interval_start": onset + STEP * i, "energy_kwh": e,
                         "arrival_ts": onset + STEP * max(a, i + 1)})
    return pd.DataFrame(rows, columns=["meter_id", "interval_start", "energy_kwh", "arrival_ts"])


def r3_route(cfg, table, n=4):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=n)
    r = P.route(rec, table, cfg)
    assert r["rule"] == "R3-confident-comms-provisional" and r["recheck"]["due_rel"] == 32
    return r, rec


def at(rel):
    return ONSET + STEP * rel


def test_recheck_escalates_under_half_and_closes_over_half(cfg, table):
    r, rec = r3_route(cfg, table)
    ms = rec["evidence"]["meters"]
    few = readings({ms[0]: 10})
    assert P.recheck(r, P.backlog(few, ms, ONSET, at(20), cfg), at(20), cfg)["state"] == "pending"
    out = P.recheck(r, P.backlog(few, ms, ONSET, at(32), cfg), at(32), cfg)
    assert out["state"] == "escalated" and out["rule"] == "E1-backlog-missing" and out["handled_by"] == "HUMAN"
    tie = readings({ms[0]: 10, ms[1]: 12})
    assert P.recheck(r, P.backlog(tie, ms, ONSET, at(32), cfg), at(32), cfg)["state"] == "escalated"
    many = readings({ms[0]: 10, ms[1]: 12, ms[2]: 14})
    out = P.recheck(r, P.backlog(many, ms, ONSET, at(32), cfg), at(32), cfg)
    assert out["state"] == "closed" and out["rule"] == "E-closed" and out["at"] == str(at(14))
    late = readings({ms[0]: 10, ms[1]: 12, ms[2]: 40})  # arrives after onset + 32: does not count
    assert P.recheck(r, P.backlog(late, ms, ONSET, at(48), cfg), at(48), cfg)["state"] == "escalated"


def test_recheck_counts_from_the_onset_not_the_decision(cfg, table):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=4, lat=6)
    r = P.route(rec, table, cfg)
    assert r["recheck"]["anchor"] == "onset" and r["recheck"]["due_at"] == str(at(32))


def test_e2_escalates_at_once_when_a_backlog_shows_no_power(cfg, table):
    r, rec = r3_route(cfg, table)
    ms = rec["evidence"]["meters"]
    zero = {m: [0.0] * 4 if m == ms[0] else [0.3] * 4 for m in ms}
    rd = readings({m: 6 for m in ms}, energy=zero, intervals=4)
    out = P.recheck(r, P.backlog(rd, ms, ONSET, at(8), cfg), at(8), cfg)
    assert out["state"] == "escalated" and out["rule"] == "E2-backlog-shows-no-power" and out["at"] == str(at(6))
    export = {m: [-0.2] * 4 for m in ms}  # net export is evidence of power, not of an outage
    rd = readings({m: 6 for m in ms}, energy=export, intervals=4)
    assert P.recheck(r, P.backlog(rd, ms, ONSET, at(8), cfg), at(8), cfg)["state"] == "closed"


def test_e2_on_a_backfill_on_simulator_slice(cfg):
    from shahid import scenario
    c = scenario.merge(scenario.load_cfg("configs/smoke.yaml"), {
        "world": {"grid": "1-LV-semiurb4--0-sw", "start_day": 100, "days": 4},
        "events": [{"type": "outage", "feeder": 0, "start_step": 300, "duration_steps": 4}],
        "comms": {"outage_backfill": True}})
    sim = scenario.simulate(c)
    ep = sim["labels"]["episodes"]  # test side: where the outage is
    ep = ep[ep.cause == "OUTAGE"].iloc[0]
    ms = [f"m{m:03d}" for m in json.loads(ep.meters)]
    b = P.backlog(sim["observed"]["meter_readings"], ms, ep.start, ep.start + STEP * 32, cfg)
    assert b["delivered"] == len(ms) and np.isfinite(b["t_e2"]) and b["t_e2"] <= 32
    assert not np.isfinite(b["t_all_power"])  # zero readings are never evidence of power
    assert np.isfinite(b["t_e2m"])  # every outage meter shows no power: the majority rule fires too


# ------------------------------------------------------------------ authority (I5)
@pytest.mark.parametrize("profile", ["v1", "cp11_v1_1", "v1_2", "v1_2_strict"])
@pytest.mark.parametrize("n", [1, 2, 3, 19, 20, 41])
def test_outage_is_never_automated_at_decision(cfg, table, profile, n):
    _, _, rec = scored(0.0, 4.0, 0.2, 1.0, n=n)
    assert rec["cause"] == "OUTAGE"
    r = P.route(rec, table, P.with_profile(cfg, profile))
    assert r["handled_by"] != "AUTOMATED"
    if profile in ("v1", "v1_2_strict") or n >= 3:
        assert r["handled_by"] == "HUMAN"


def test_gated_outage_closes_only_on_evidence_of_power_from_every_meter(cfg, table):
    _, _, rec = scored(0.0, 4.0, 0.2, 1.0, n=2)
    r = P.route(rec, table, cfg)
    assert r["handled_by"] == "WATCH" and r["recheck"]["kind"] == "watch_outage"
    ms, due = rec["evidence"]["meters"], r["recheck"]["due_rel"]
    cases = [({ms[0]: 3, ms[1]: None}, 0.4, "escalated"),            # one meter missing
             ({ms[0]: 3, ms[1]: 3}, {ms[0]: [0.4], ms[1]: [0.004]}, "escalated"),  # near zero is no proof
             ({ms[0]: 3, ms[1]: 3}, 0.4, "closed")]
    for arr, en, state in cases:
        b = P.backlog(readings(arr, energy=en), ms, ONSET, at(due), cfg)
        out = P.recheck(r, b, at(due), cfg)
        assert out["state"] == state, (arr, en)
        if state == "escalated":
            assert out["handled_by"] == "HUMAN" and out["urgency"] == "immediate"
    b = P.backlog(readings({ms[0]: 3, ms[1]: 3}, energy=0.4), ms, ONSET, at(due - 1), cfg)
    assert P.recheck(r, b, at(due - 1), cfg)["state"] == "pending"  # decided only at the end of the watch
    strict = P.route(rec, table, P.with_profile(cfg, "v1_2_strict"))
    assert strict["handled_by"] == "HUMAN" and strict["recheck"] is None


def test_h5_unknown_and_incomplete_go_to_a_human(cfg, table):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=5)
    assert P.route({**rec, "integrity_violation": True}, table, cfg)["rule"] == "A1-integrity"
    r = P.route({**rec, "cause": "METER_FAULT"}, table, cfg)
    assert r["handled_by"] == "HUMAN" and r["rule"] == "default"
    assert P.route({"cause": "COMMS_FAILURE"}, table, cfg)["handled_by"] == "HUMAN"
    no_ev = {**rec, "evidence_raw": {}, "evidence": {"n_meters": 5}}
    assert P.route(no_ev, table, cfg)["handled_by"] == "HUMAN"


def test_no_route_dispatches_or_contacts_anyone(cfg, table):
    crew = re.compile(r"crew|dispatch|disconnect|contact|call the customer", re.I)
    for rid, r in cfg["rules"].items():
        if r["handled_by"] != "HUMAN":
            assert not crew.search(r["action"]), rid
    for r in table["rules"]:
        if r["handled_by"] != "HUMAN":
            assert not crew.search(r["action"]), r["id"]
    src = inspect.getsource(P)
    assert not re.search(r"\b(?:dispatch|send)_crew|disconnect_|contact_customer", src)


def test_policy_module_never_reads_labels_or_results():
    src = inspect.getsource(P).lower()
    assert "label" not in src and "truth" not in src and "results/" not in src and "evaluate" not in src


# ------------------------------------------------------------------ configs and table
def test_unknown_keys_are_rejected(tmp_path):
    good = yaml.safe_load(open("configs/policy_v1_2.yaml"))
    bad = {**good, "surprise": 1}
    p = tmp_path / "p.yaml"
    p.write_text(yaml.safe_dump(bad))
    with pytest.raises(ValueError):
        P.load_config(p)
    bad = {**good, "profiles": {**good["profiles"], "v1_2": {**good["profiles"]["v1_2"], "fast": True}}}
    p.write_text(yaml.safe_dump(bad))
    with pytest.raises(ValueError):
        P.load_config(p)
    with pytest.raises(ValueError):
        P.load_config("configs/policy_v1_2.yaml", profile="nope")
    t = yaml.safe_load(open("configs/escalation.yaml"))
    t["rules"][0]["when"]["max_probability"] = 0.5
    p.write_text(yaml.safe_dump(t))
    with pytest.raises(ValueError):
        P.load_table(p)


def test_recheck_length_equals_the_escalation_table(cfg, table):
    r3 = next(r for r in table["rules"] if r["id"] == P.R3)
    assert r3["recheck_after_intervals"] == cfg["recheck"]["after_intervals"]


def test_every_table_rule_is_reachable_and_min_probability_is_dead(table):
    seen = set()
    for (R, M, sO, sC), n in [((0.0, 4.0, 0.2, 1.0), 25), ((0.0, 4.0, 0.2, 1.0), 5), ((3.0, 3.1, 0.2, 0.9), 5),
                              ((3.0, 3.1, 0.2, 0.9), 45), ((1.5, 3.1, 1.5, 1.8), 5)]:
        _, _, rec = scored(R, M, sO, sC, n=n)
        seen.add(explain.escalate(rec, table)["rule"])
    seen.add(explain.escalate({"cause": "OTHER", "evidence": {"n_meters": 1}}, table)["rule"])
    assert seen == {r["id"] for r in table["rules"]} | {"default"}
    rng = np.random.default_rng(0)
    for _ in range(300):  # a decided verdict always has probability >= 1 - band = 0.97 > 0.95
        R, M = rng.normal(0, 3), abs(rng.normal(2, 2))
        v, p, rec = scored(R, M, abs(rng.normal(0.3, 0.2)) + 0.01, abs(rng.normal(1.5, 1)) + 0.5)
        if v != "UNCERTAIN":
            assert rec["probability"] >= 0.97


# ------------------------------------------------------------------ equivalence and equality (stored records)
def test_cp11_profile_reproduces_the_cp12_study_code(stored):
    for f, (e, g, res) in stored.items():
        eq = Q.equivalence(e, g, res)
        for name in ("cp11_v1_1", "v1"):
            assert eq[name]["n"] > 0, f
            assert eq[name]["outcome_mismatches"] == 0 and eq[name]["human_time_mismatches"] == 0, (f, name, eq)


def test_v12_equals_v1_where_neither_guard_nor_gate_fires(stored, cfg, table):
    for f, (e, g, _) in stored.items():
        m = Q.equality_v1(g, cfg, table)
        assert m["n_compared"] > 0 and m["mismatches"] == 0, f


def test_no_real_outage_closed_automatically_under_v12(stored):
    for f, (e, g, res) in stored.items():
        em = Q.episode_metrics(e, res, g)
        for name in ("v1_2", "v1_2_strict"):
            assert em[name]["real_outages_closed_automatically"] == 0, (f, name)


# ------------------------------------------------------------------ properties (F30 stays visible)
def _rows():
    return [(4.65, 0.131, 1.219), (1.69, 0.132, 1.608), (2.0, 0.1, 1.5), (8.0, 0.3, 2.5)]


def _auto(R, M, sO, sC, cfg, table, profile):
    _, _, rec = scored(R, M, sO, sC, n=10)
    return P.route(rec, table, P.with_profile(cfg, profile))["handled_by"] == "AUTOMATED"


@pytest.mark.xfail(strict=True, reason="F30: the frozen v1 posterior is not monotone in R below the outage mean")
def test_v1_posterior_is_monotone_in_R_up_to_M():
    for M, sO, sC in _rows():
        Rs = np.linspace(-10 * M, M, 400)
        post = [detect.score({"R": R, "M": M, "sd_O": sO, "sd_C": sC}, "lr_band", DET)[1] for R in Rs]
        assert np.all(np.diff(post) >= -1e-12)


@pytest.mark.xfail(strict=True, reason="F30: version 1 closes some far-tail residuals automatically")
def test_v1_automatic_closure_is_monotone_in_R_up_to_M(cfg, table):
    for M, sO, sC in _rows():
        auto = [_auto(R, M, sO, sC, cfg, table, "v1") for R in np.linspace(-10 * M, M, 300)]
        assert np.all(np.diff(np.array(auto, int)) >= 0)


def test_v12_automatic_closure_is_monotone_in_R_up_to_M(cfg, table):
    for M, sO, sC in _rows():
        auto = [_auto(R, M, sO, sC, cfg, table, "v1_2") for R in np.linspace(-10 * M, M, 300)]
        assert np.all(np.diff(np.array(auto, int)) >= 0), (M, sO, sC)


# ------------------------------------------------------------------ templates (I6)
def test_new_explanations_take_every_number_from_the_record(cfg, table):
    _, _, rec = scored(-5.0, 4.65, 0.131, 1.219)
    rec["evidence"].update(visible_kwh=-5.0, expected_kwh=4.65, sd_if_outage_kwh=0.13, sd_if_comms_kwh=1.22)
    text = explain.explain_route(rec, P.route(rec, table, cfg))
    src = json.dumps(rec)
    for tok in re.findall(r"-?\d+\.\d+", text):
        assert tok in src, tok
    r, rec4 = r3_route(cfg, table)
    out = P.recheck(r, P.backlog(readings({rec4["evidence"]["meters"][0]: 10}), rec4["evidence"]["meters"],
                                 ONSET, at(32), cfg), at(32), cfg)
    t = explain.explain_recheck(rec4, out)
    assert "1 of 4" in t and out["at"] in t


# ------------------------------------------------------------------ stage B/C table path (synthetic table)
def test_table_metrics_on_a_synthetic_regenerated_table(tmp_path, monkeypatch, cfg, table):
    inf = np.inf
    base = dict(seed=1, p_comms=0.5, latency=6, R=0.1, M=0.3, sd_O=0.2, sd_C=0.3, t_all_power=inf, t_e2=inf,
                t_resume=5.0, t0=2000, t_fill_study=2003.0, t_resume_study=2005.0, truth="COMMS_FAILURE",
                outage_cells=0, week=0)
    g = pd.DataFrame([{**base, "verdict": "UNCERTAIN", "n_meters": 1, "t_major": 3.0, "matched_episode": -1},
                      {**base, "verdict": "UNCERTAIN", "n_meters": 1, "t_major": inf, "matched_episode": -1},
                      {**base, "verdict": "OUTAGE", "p_comms": 0.001, "n_meters": 5, "t_major": inf,
                       "truth": "OUTAGE", "outage_cells": 5, "matched_episode": 0}])
    eps = pd.DataFrame({"seed": [1, 1], "episode_id": [0, 1], "cause": ["OUTAGE", "COMMS_FAILURE"],
                        "n_meters": [5, 2], "start": pd.to_datetime(["2016-02-01", "2016-02-02"]), "week": [0, 0]})
    g.to_parquet(tmp_path / "groups__fake.parquet")
    eps.to_parquet(tmp_path / "episodes__fake.parquet")
    (tmp_path / "groups_manifest.json").write_text(json.dumps({"families": {"fake": {"transformer_days": 2.0}}}))
    monkeypatch.setattr(Q, "OUT", tmp_path)
    days, load, em, xc, _ = Q.table_metrics("fake", cfg, table)
    v = load["v1_2"]
    assert days == 2.0 and v["human_items"]["k"] == 2 and v["human_items"]["per_day"] == 1.0
    assert v["immediate_alarms"]["k"] == 1 and v["deferred_reviews"]["k"] == 1
    assert load["v1"]["human_items"]["k"] == 3  # version 1: every UNCERTAIN and OUTAGE goes to a person
    assert em["v1_2"]["real_outages_closed_automatically"] == 0 and em["v1_2"]["never_detected_outages"] == 0
    assert em["v1_2"]["false_outage_rate"]["n"] == 1 and xc == {}


# ------------------------------------------------------------------ addendum B: horizon curve, small-outage timing
@pytest.mark.parametrize("profile,due", [("v1_2_recheck_1h", 6), ("v1_2_recheck_2h", 8), ("v1_2_recheck_4h", 16),
                                         ("v1_2", 32)])
def test_recheck_horizon_counts_from_onset_and_never_before_the_decision(cfg, table, profile, due):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=4, lat=6)
    r = P.route(rec, table, P.with_profile(cfg, profile))
    base = P.route(rec, table, cfg)
    assert r["recheck"]["anchor"] == "onset" and r["recheck"]["due_rel"] == due
    assert all(r[k] == base[k] for k in ("rule", "action", "handled_by", "urgency", "queue"))


def test_horizon_profiles_change_only_r3_rechecks(stored):
    for f, (e, g, res) in stored.items():
        b = res["v1_2"]
        r3 = (b.rule == "R3-confident-comms-provisional").to_numpy()
        for p in Q.HORIZONS_H:
            x = res[p]
            assert (x.outcome.to_numpy()[~r3] == b.outcome.to_numpy()[~r3]).all(), (f, p)
            hb, hx = b.human_rel.to_numpy()[r3], x.human_rel.to_numpy()[r3]
            both = np.isfinite(hb) & np.isfinite(hx)
            assert (hx[both] <= hb[both]).all(), (f, p)  # a shorter horizon never reaches a person later


def test_curve_and_small_outage_timing_are_reported(stored):
    e, g, res = stored["feeder_semiurb5"]
    em = Q.episode_metrics(e, res, g)
    curve = Q.recheck_curve(em)
    assert [c["horizon_h"] for c in curve] == [1, 2, 4, 8] and not any(c["selected"] for c in curve)
    for p in ("v1_2", "v1_2_strict"):
        s = em[p]["small_outages_1_2_meters"]
        assert {"within_1h", "within_2h", "never_reach_person"} <= set(s)
        assert {"p50_h", "p90_h"} <= set(s["time_to_person"])
        assert s["within_2h"]["k"] >= s["within_1h"]["k"]
    t = Q.hours([4, 8, 12, 16, 40])
    assert t["p50_h"] == 3.0 and t["max_h"] == 10.0 and 4.0 < t["p90_h"] < 10.0


def test_table_metrics_on_a_fault_free_table_without_episodes(tmp_path, monkeypatch, cfg, table):
    g = pd.DataFrame([dict(seed=1, verdict="UNCERTAIN", p_comms=0.5, n_meters=1, latency=6, R=0.1, M=0.3, sd_O=0.2,
                           sd_C=0.3, t_major=np.inf, t_all_power=np.inf, t_e2=np.inf, t_resume=5.0, t0=2000,
                           t_fill_study=np.inf, t_resume_study=2005.0, truth="COMMS_FAILURE", outage_cells=0,
                           matched_episode=-1, week=0)])
    g.to_parquet(tmp_path / "groups__ff.parquet")
    pd.DataFrame(columns=["seed", "episode_id", "cause", "n_meters", "start", "week"]).to_parquet(
        tmp_path / "episodes__ff.parquet")
    (tmp_path / "groups_manifest.json").write_text(json.dumps({"families": {"ff": {"transformer_days": 1.0}}}))
    monkeypatch.setattr(Q, "OUT", tmp_path)
    days, load, em, xc, _ = Q.table_metrics("ff", cfg, table)
    assert em == {} and load["v1_2"]["human_items"]["k"] == 1 and load["v1"]["human_items"]["k"] == 1


# ------------------------------------------------------------------ addendum D: v1_2m (majority E2) and the watch curve
def test_console_default_profile_is_v1_2m():
    assert P.load_config()["profile_name"] == "v1_2m"


def test_majority_e2_needs_half_of_the_tested_meters(cfg, table):
    m = P.with_profile(cfg, "v1_2m")
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=4)
    r = P.route(rec, table, m)
    assert r["recheck"]["content_rule"] == "majority"
    ms = rec["evidence"]["meters"]
    for zeros, state in [(1, "closed"), (2, "escalated"), (3, "escalated")]:  # 2 of 4 is a tie: a person
        en = {mm: [0.0] * 4 if i < zeros else [0.3] * 4 for i, mm in enumerate(ms)}
        b = P.backlog(readings({mm: 6 for mm in ms}, energy=en, intervals=4), ms, ONSET, at(8), m)
        out = P.recheck(r, b, at(8), m)
        assert out["state"] == state, zeros
        if state == "escalated":
            assert out["rule"] == "E2-backlog-shows-no-power"
    assert P.recheck(P.route(rec, table, cfg), b, at(8), cfg)["state"] == "escalated"  # v1_2: any meter


def test_majority_equals_any_meter_for_one_or_two_meters(cfg):
    rng = np.random.default_rng(3)
    for _ in range(200):
        n = int(rng.integers(1, 3))
        arr = np.where(rng.random((8, n)) < 0.7, rng.integers(1, 12, (8, n)).astype(float), np.inf)
        en = np.where(rng.random((8, n)) < 0.5, 0.0, 0.2)
        t = P.backlog_times(arr, en, cfg)
        assert t["t_e2m"] == t["t_e2"]


@pytest.mark.parametrize("profile,watch", [("v1_2m", 4), ("v1_2m_watch_2h", 8), ("v1_2m_watch_4h", 16)])
def test_watch_curve_profiles(cfg, table, profile, watch):
    _, _, rec = scored(0.5, 0.6, 0.3, 0.5, n=2, lat=6)
    r = P.route(rec, table, P.with_profile(cfg, profile))
    assert r["handled_by"] == "WATCH" and r["recheck"]["due_rel"] == 6 + watch


def test_v1_2m_bounds_until_refill(tmp_path, monkeypatch, cfg, table):
    base = dict(seed=1, p_comms=0.999, latency=2, R=3.0, M=3.1, sd_O=0.2, sd_C=0.9, t_major=3.0,
                t_all_power=np.inf, t_e2=2.0, t_resume=5.0, t0=2000, t_fill_study=np.inf, t_resume_study=2005.0,
                truth="COMMS_FAILURE", outage_cells=0, matched_episode=-1, week=0, verdict="COMMS_FAILURE")
    g = pd.DataFrame([{**base, "n_meters": 5}, {**base, "n_meters": 1, "verdict": "UNCERTAIN", "p_comms": 0.5}])
    g.to_parquet(tmp_path / "groups__x.parquet")
    pd.DataFrame(columns=["seed", "episode_id", "cause", "n_meters", "start", "week"]).to_parquet(
        tmp_path / "episodes__x.parquet")
    (tmp_path / "groups_manifest.json").write_text(json.dumps({"families": {"x": {"transformer_days": 1.0}}}))
    monkeypatch.setattr(Q, "OUT", tmp_path)
    _, load, _, _, b = Q.table_metrics("x", cfg, table)
    assert b["n_groups_bounded"] == 1
    assert load["v1_2m"]["human_items"]["k"] == 2 and b["lower"]["v1_2m"]["human_items_per_transformer_day"] == 1.0
    g.assign(t_e2m=[np.inf, 2.0]).to_parquet(tmp_path / "groups__x.parquet")
    _, load, _, _, b = Q.table_metrics("x", cfg, table)
    assert b == {"t_e2m": "exact"} and load["v1_2m"]["human_items"]["k"] == 1


def test_refill_skips_complete_tables_and_refreshes_manifest_stamp(tmp_path, monkeypatch):
    g = pd.DataFrame({"t_e2": [np.inf], "n_meters": [1], "t_e2m": [np.inf], "t_clear": [0.0]})
    g.to_parquet(tmp_path / "groups__x.parquet")
    (tmp_path / "groups_manifest.json").write_text(json.dumps({"families": {"x": {}}, "stamp": {"date": "old"}}))
    monkeypatch.setattr(Q, "OUT", tmp_path)
    Q.refill(False)
    man = json.load(open(tmp_path / "groups_manifest.json"))
    assert man["stamp"]["date"] != "old" and man["stamp"]["command"].endswith("refill")
    pd.testing.assert_frame_equal(pd.read_parquet(tmp_path / "groups__x.parquet"), g)
