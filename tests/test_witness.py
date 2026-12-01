"""Witness check and its two routes (protocol 11 addendum F, T27). SIMULATED. Fast: synthetic series, stored demo files."""
import glob
import itertools
import json
import re

import numpy as np
import pandas as pd
import pytest
import yaml

from shahid import detect, explain, policy as P, witness as W

PARAMS = json.load(open("results/detector_params.json"))
DET = {**detect.DEFAULTS, **PARAMS["fitted"], **PARAMS["thresholds"]["bayes"]}
SD = PARAMS["fitted"]["gap_sd"]
ONSET = pd.Timestamp("2016-06-09 10:00:00")
PROFILES = ["v1", "cp11_v1_1", "v1_2", "v1_2_strict", "v1_2m"]
DEMOS = sorted(f for f in glob.glob("results/demo/*.json") if not f.endswith("_eval.json"))  # replays only, no outcomes


@pytest.fixture(scope="module")
def cfg():
    return P.load_config(profile="v1_2m")


@pytest.fixture(scope="module")
def table():
    return P.load_table()


def scored(R, M, sO, sC, n=36, lat=2):
    v, p, _ = detect.score({"R": R, "M": M, "sd_O": sO, "sd_C": sC}, "bayes", DET)
    return P.record_from_values(v, p, n, lat, R, M, sO, sC, onset=ONSET, meters=[f"m{i:03d}" for i in range(n)])


def healthy(n=40, t0=20):
    """A witness that tracks its meters: S moves every interval, T = S + a small positive gap."""
    rng = np.random.default_rng(0)
    S = 5 + np.sin(np.arange(n) / 3) + rng.normal(0, 0.2, n)
    return np.round(S + 0.02 + rng.normal(0, SD / 3, n), 2), S, 0.02, t0


def status(T, S, gap0, t0, cfg, lat=4):
    return W.check(T, S, gap0, SD, t0, lat, cfg["witness"])


# ------------------------------------------------------------------ the check itself
def test_each_status_on_synthetic_series(cfg):
    T, S, g0, t0 = healthy()
    assert status(T, S, g0, t0, cfg)["status"] == "ok"
    Tm = T.copy(); Tm[t0 + 1] = np.nan
    assert status(Tm, S, g0, t0, cfg)["status"] == "missing"
    assert status(T, S, float("nan"), t0, cfg)["status"] == "missing"
    assert W.check(T, S, g0, SD, len(T) - 2, 4, cfg["witness"])["status"] == "missing"  # window beyond the series
    Tf = T.copy(); Tf[t0 - 4:] = Tf[t0 - 4]
    assert status(Tf, S, g0, t0, cfg)["status"] == "frozen"
    Ts = T.copy(); Ts[t0:] = np.nan
    assert status(Ts, S, g0, t0, cfg)["status"] == "silent_with_meters"
    Tp = T.copy(); Tp[t0 + 2:] = np.nan  # stopped later than the group: not the same onset
    assert status(Tp, S, g0, t0, cfg)["status"] == "missing"
    assert status(T, S, -0.5, t0, cfg)["status"] == "implausible"


def test_frozen_needs_the_meters_to_move_and_a_full_run(cfg):
    T, S, g0, t0 = healthy()
    Tf, Sf = T.copy(), S.copy()
    Tf[t0 - 4:], Sf[t0 - 4:] = Tf[t0 - 4], Sf[t0 - 4]  # nothing moved: a quiet night, not a stuck register
    assert status(Tf, Sf, g0, t0, cfg)["status"] == "ok"
    N = cfg["witness"]["frozen_intervals"]
    Tf = T.copy(); Tf[t0:t0 + N - 1] = Tf[t0]  # one interval short of N
    assert status(Tf, S, g0, t0, cfg, lat=N)["status"] == "ok"


def test_gain_error_above_one_passes_the_check(cfg):
    """The documented limit (shortcut comment, addendum F item 6): a witness reading high is not seen."""
    T, S, g0, t0 = healthy()
    assert status(np.round(T * 1.05, 2), S, g0 + 0.25, t0, cfg)["status"] == "ok"


def test_bad_inputs_raise(cfg):
    T, S, g0, t0 = healthy()
    for bad in [dict(gap_sd=0.0), dict(gap_sd=float("nan")), dict(latency=0), dict(reporting=S[:-1])]:
        kw = dict(transformer=T, reporting=S, gap0=g0, gap_sd=SD, onset=t0, latency=4, cfg=cfg["witness"]) | bad
        with pytest.raises(ValueError):
            W.check(**kw)


# ------------------------------------------------------------------ routes (brief item 5)
def _bad_witnesses(cfg):
    T, S, g0, t0 = healthy()
    Tm = T.copy(); Tm[t0 + 1] = np.nan
    Tf = T.copy(); Tf[t0 - 4:] = Tf[t0 - 4]
    out = [status(Tm, S, g0, t0, cfg), status(Tf, S, g0, t0, cfg), status(T, S, -0.5, t0, cfg)]
    assert [w["status"] for w in out] == ["missing", "frozen", "implausible"]
    return out + [{"status": "garbled"}, "not a mapping"]


def _records():
    return [scored(3.0, 3.1, 0.2, 0.9, n=36), scored(3.0, 3.1, 0.2, 0.9, n=2), scored(0.0, 4.0, 0.2, 1.0, n=25),
            scored(0.0, 4.0, 0.2, 1.0, n=1), scored(1.5, 3.1, 1.5, 1.8, n=5), scored(-5.0, 4.65, 0.131, 1.219)]


def test_bad_witness_is_unsupported_never_a_verdict(cfg, table):
    for w, rec, prof in itertools.product(_bad_witnesses(cfg), _records(), PROFILES):
        r = P.route({**rec, "witness": w}, table, P.with_profile(cfg, prof))
        assert r["rule"] == "U-witness-unsupported" and r["handled_by"] == "HUMAN", (w, prof)
        assert r["queue"] == "uncertain" and r["urgency"] == "immediate" and r["recheck"] is None
        assert r["verdict_withheld"] is True and "{reason}" not in r["action"] and r["reason"] in r["action"]
        assert "no verdict is given" in r["action"]
        rec_w = {**rec, "witness": w, "decided_at": str(ONSET + pd.Timedelta(minutes=30))}
        text = explain.explain_policy(rec_w, r)
        assert "No verdict is given" in text and "most likely" not in text and "Confidence" not in text
        src = json.dumps(rec_w)
        for tok in re.findall(r"-?\d+(?:\.\d+)?", text):
            assert tok in src or tok in json.dumps(r), tok


def test_upstream_silence_is_one_item(cfg, table):
    T, S, g0, t0 = healthy()
    T[t0:] = np.nan
    w = status(T, S, g0, t0, cfg)
    assert w["status"] == "silent_with_meters"
    for rec, prof in itertools.product(_records(), PROFILES):
        r = P.route({**rec, "witness": w}, table, P.with_profile(cfg, prof))
        assert r["rule"] == "U-upstream" and r["handled_by"] == "HUMAN" and r["queue"] == "outage"
        assert r["urgency"] == "immediate" and r["recheck"] is None and r["verdict_withheld"] is True
        assert P.outcome(r, {}, 2) == ("upstream", 2.0)  # one human item at the decision, no follow-up case
        text = explain.explain_policy({**rec, "witness": w}, r)
        assert "one item" in text and "No verdict is given" in text and "most likely" not in text


def _replays():
    for f in DEMOS:
        d = json.load(open(f, encoding="utf8"))
        times = [x["interval_start"] for x in d["trace"]]
        T = [x["transformer_kwh"] for x in d["trace"]]
        S = [x["reporting_meters_kwh"] for x in d["trace"]]
        for g in d["groups"]:
            yield f, d, T, S, times.index(g["onset"]), g


def test_witness_check_never_fires_on_committed_replays(cfg):
    n = 0
    for f, d, T, S, t0, g in _replays():
        w = W.check(T, S, d["gap_baseline_kwh"], d["gap_sd_kwh"], t0, g["record"]["latency_intervals"], cfg["witness"])
        assert w["status"] == "ok", (f, g["onset"], w)
        n += 1
    assert n >= 100


def test_route_unchanged_without_a_witness_key(cfg, table):
    ok = {"status": "ok", "reason": None}
    n = 0
    for f, d, T, S, t0, g in _replays():
        rec = g["record"]
        assert P.route(rec, table, cfg) == g["escalation"], (f, g["onset"])  # the stored route, unchanged
        assert P.route({**rec, "witness": ok}, table, cfg) == g["escalation"]
        n += 1
    for R, M, sO, sC, nm, lat, prof in itertools.product([-5.0, 0.0, 1.5, 3.0], [-2.0, 3.1, 4.65], [0.131, 0.2, 1.5],
                                                         [0.9, 1.8], [1, 2, 5, 36], [2, 6], PROFILES):
        rec, c = scored(R, M, sO, sC, n=nm, lat=lat), P.with_profile(cfg, prof)
        r = P.route(rec, table, c)
        assert r == P.route({**rec, "witness": ok}, table, c) and "verdict_withheld" not in r
        n += 1
    assert n >= 1000


def test_witness_block_is_strict(tmp_path):
    good = yaml.safe_load(open("configs/policy_v1_2.yaml"))
    p = tmp_path / "p.yaml"
    for bad in [{k: v for k, v in good.items() if k != "witness"},
                {**good, "witness": {**good["witness"], "extra": 1}},
                {**good, "witness": {**good["witness"], "frozen_intervals": 0}},
                {**good, "witness": {k: v for k, v in good["witness"].items() if k != "k"}}]:
        p.write_text(yaml.safe_dump(bad))
        with pytest.raises(ValueError):
            P.load_config(p)
