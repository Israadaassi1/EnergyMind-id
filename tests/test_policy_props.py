"""Property tests for policy v1.2 (T16). SIMULATED data only: synthetic records and stored demo files, no simulation."""
import json

import numpy as np
import pandas as pd
import pytest

from shahid import detect, p11_policy as Q, policy as P
from ui import state

PARAMS = json.load(open("results/detector_params.json"))
DET = {**detect.DEFAULTS, **PARAMS["fitted"], **PARAMS["thresholds"]["bayes"]}
STEP = pd.Timedelta(minutes=15)
ONSET = pd.Timestamp("2016-06-09 10:00:00")


@pytest.fixture(scope="module")
def cfg():
    return P.load_config(profile="v1_2m")


@pytest.fixture(scope="module")
def table():
    return P.load_table()


def scored(R, M, sO, sC, n=36, lat=2):
    v, p, _ = detect.score({"R": R, "M": M, "sd_O": sO, "sd_C": sC}, "bayes", DET)
    return v, p, P.record_from_values(v, p, n, lat, R, M, sO, sC, onset=ONSET, meters=[f"m{i:03d}" for i in range(n)])


def at(rel):
    return ONSET + STEP * rel


def readings(arrivals, energy=1.0, intervals=1):
    """Readings of the onset interval (and next ones); meter m's interval i arrives max(a, i + 1) intervals after onset."""
    rows = []
    for m, a in arrivals.items():
        if a is None:
            continue
        for i in range(intervals):
            e = energy[m][i] if isinstance(energy, dict) else energy
            rows.append({"meter_id": m, "interval_start": ONSET + STEP * i, "energy_kwh": e,
                         "arrival_ts": ONSET + STEP * max(a, i + 1)})
    return pd.DataFrame(rows, columns=["meter_id", "interval_start", "energy_kwh", "arrival_ts"])


def final(rec, table, cfg, arrivals, energy=1.0, intervals=1, profile=None):
    c = P.with_profile(cfg, profile) if profile else cfg
    r = P.route(rec, table, c)
    due = r["recheck"]["due_rel"]
    b = P.backlog(readings(arrivals, energy, intervals), rec["evidence"]["meters"], ONSET, at(due), c)
    return r, P.recheck(r, b, at(due), c)


# ------------------------------------------------------------------ 1. every rule id is reached
def test_every_rule_id_is_reached_by_a_synthetic_record(cfg, table):
    seen = set()
    OUT = scored(0.0, 4.0, 0.2, 1.0, n=25)[2]
    COMMS = scored(3.0, 3.1, 0.2, 0.9, n=4)[2]
    small_c, small_o = scored(3.0, 3.1, 0.2, 0.9, n=2)[2], scored(0.0, 4.0, 0.2, 1.0, n=2)[2]
    ms4, ms2 = COMMS["evidence"]["meters"], small_c["evidence"]["meters"]
    # decision-time routes
    for rec in [{**COMMS, "integrity_violation": True}, {"cause": "COMMS_FAILURE"}, scored(-5.0, 4.65, 0.131, 1.219)[2],
                small_c, small_o, OUT, scored(0.0, 4.0, 0.2, 1.0, n=5)[2], scored(3.0, 3.1, 0.2, 0.9, n=45)[2], COMMS,
                scored(1.5, 3.1, 1.5, 1.8, n=5)[2], {"cause": "OTHER", "evidence": {"n_meters": 3}},
                {**COMMS, "witness": {"status": "frozen", "reason": "stuck"}},          # U-witness-unsupported (addendum F)
                {**OUT, "witness": {"status": "silent_with_meters", "reason": "silent"}}]:  # U-upstream
        seen.add(P.route(rec, table, cfg)["rule"])
    # outcomes of open cases (profile v1_2m)
    zero = {m: [0.0] * 4 for m in ms4}
    cases = [(small_c, {ms2[0]: 3, ms2[1]: 3}, 1.0, 1),   # W-closed
             (small_c, {}, 1.0, 1),                       # W-escalated
             (small_o, {ms2[0]: 3, ms2[1]: 3}, 0.4, 1),   # W-outage-closed
             (small_o, {ms2[0]: 3}, 0.4, 1),              # W-outage-escalated
             (COMMS, {m: 6 for m in ms4}, 1.0, 1),        # E-closed
             (COMMS, {ms4[0]: 6}, 1.0, 1),                # E1-backlog-missing
             (COMMS, {m: 6 for m in ms4}, zero, 4)]       # E2-backlog-shows-no-power
    for rec, arr, en, k in cases:
        _, out = final(rec, table, cfg, arr, en, k)
        assert out["state"] != "pending"
        seen.add(out["rule"])
    # W-timeout and W-closed-no-verdict exist only in the CP11 profile (a watch with no content rule)
    c = P.with_profile(cfg, "cp11_v1_1")
    r = P.route(small_c, table, c)
    assert r["rule"] == "W-watch" and r["recheck"]["mode"] == "close"
    due = r["recheck"]["due_rel"]
    b = P.backlog(readings({}), ms2, ONSET, at(due), c)
    seen.add(P.recheck(r, b, at(due), c)["rule"])         # nothing arrived
    late = readings({ms2[0]: 2, ms2[1]: 2}).assign(interval_start=ONSET + STEP * 3)  # resumed, onset reading missing
    seen.add(P.recheck(r, P.backlog(late, ms2, ONSET, at(due), c), at(due), c)["rule"])
    expected = set(cfg["rules"]) | {x["id"] for x in table["rules"]} | {"default"}
    assert expected <= seen, sorted(expected - seen)


# ------------------------------------------------------------------ 2. OUTAGE is never AUTOMATED (v1_2m too)
@pytest.mark.parametrize("profile", ["v1", "cp11_v1_1", "v1_2", "v1_2_strict", "v1_2m", "v1_2m_watch_2h", "v1_2m_watch_4h"])
@pytest.mark.parametrize("n", [1, 2, 3, 19, 20, 41])
def test_outage_is_never_automated_for_every_profile(cfg, table, profile, n):
    v, _, rec = scored(0.0, 4.0, 0.2, 1.0, n=n)
    assert v == "OUTAGE"
    assert P.route(rec, table, P.with_profile(cfg, profile))["handled_by"] != "AUTOMATED"


def test_v1_2m_gated_outage_with_zero_readings_goes_to_a_human(cfg, table):
    _, _, rec = scored(0.0, 4.0, 0.2, 1.0, n=2)
    r, out = final(rec, table, cfg, {m: 3 for m in rec["evidence"]["meters"]}, energy=0.0)
    assert r["rule"] == "W-outage-watch" and out["handled_by"] == "HUMAN"


# ------------------------------------------------------------------ 3. scale invariance of the v1 posterior
@pytest.mark.parametrize("c", [1e-3, 0.1, 0.5, 2.0, 37.0, 1e3])
def test_v1_posterior_is_invariant_when_all_four_are_scaled(c):
    rng = np.random.default_rng(7)
    p = {**DET, "min_expected_kwh": 0.0}
    for _ in range(50):
        R, M = rng.normal(0, 3), abs(rng.normal(2, 2)) + 1.0
        sO, sC = abs(rng.normal(0.3, 0.2)) + 0.05, abs(rng.normal(1.5, 1)) + 0.5
        a = detect.score({"R": R, "M": M, "sd_O": sO, "sd_C": sC}, "bayes", p)
        b = detect.score({"R": c * R, "M": c * M, "sd_O": c * sO, "sd_C": c * sC}, "bayes", p)
        assert a[0] == b[0]
        assert b[1] == pytest.approx(a[1], rel=1e-9, abs=1e-12)


# ------------------------------------------------------------------ 4. a zero backlog never confirms a comms failure
@pytest.mark.parametrize("profile", ["v1_2", "v1_2m"])
@pytest.mark.parametrize("n,k,e", [(4, 4, 0.0), (4, 2, 0.0), (3, 6, 0.004), (5, 3, -0.003), (4, 4, 0.005)])
def test_zero_backlog_never_closes_a_comms_item_as_confirmed(cfg, table, profile, n, k, e):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=n)
    ms = rec["evidence"]["meters"]
    r, out = final(rec, table, cfg, {m: 6 for m in ms}, {m: [e] * k for m in ms}, k, profile)
    assert r["recheck"]["kind"] == "backlog"
    assert out["state"] == "escalated" and out["rule"] == "E2-backlog-shows-no-power", (n, k, e, out)


@pytest.mark.parametrize("profile", ["v1_2", "v1_2m"])
def test_one_zero_reading_per_meter_never_closes_as_confirmed(cfg, table, profile):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=4)
    _, out = final(rec, table, cfg, {m: 6 for m in rec["evidence"]["meters"]}, 0.0, 1, profile)
    assert out["rule"] != "E-closed"


# ------------------------------------------------------------------ 5. a backlog delivered one reading at a time
def _stream(rec, energy):
    return pd.DataFrame([{"meter_id": m, "interval_start": ONSET + STEP * i, "energy_kwh": energy,
                          "arrival_ts": ONSET + STEP * (i + 2)} for m in rec["evidence"]["meters"] for i in range(4)])


def test_one_reading_at_a_time_does_not_close_before_e2_can_fire(cfg, table):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=4)
    ms, r, rd = rec["evidence"]["meters"], P.route(rec, table, cfg), _stream(rec, 0.0)
    outs = [P.recheck(r, P.backlog(rd, ms, ONSET, at(now), cfg), at(now), cfg) for now in range(2, 7)]
    assert not any(o.get("rule") == "E-closed" for o in outs), [o["state"] for o in outs]
    assert outs[-1]["rule"] == "E2-backlog-shows-no-power"


def test_one_reading_at_a_time_with_power_still_closes(cfg, table):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=4)
    r = P.route(rec, table, cfg)
    out = P.recheck(r, P.backlog(_stream(rec, 0.3), rec["evidence"]["meters"], ONSET, at(8), cfg), at(8), cfg)
    assert out["rule"] == "E-closed"


# ------------------------------------------------------------------ 6. console route equals the P11 route (v1_2m)
def test_console_route_equals_p11_route_for_stored_demo_records(table):
    cfg = state.policy_cfg()
    assert cfg["profile_name"] == "v1_2m"
    names = sorted(state.scenarios())
    assert names
    n = 0
    for name in names:
        scn = state.load(name)
        rows = []
        for g in scn["groups"]:
            ev, rec = g["leads"][g["decided_lead"]], g["record"]
            rows.append(dict(verdict=rec["cause"], p_comms=ev["posterior_comms"], n_meters=rec["evidence"]["n_meters"],
                             latency=rec["latency_intervals"], R=ev["R"], M=ev["M"], sd_O=ev["sd_O"], sd_C=ev["sd_C"],
                             t_major=np.inf, t_all_power=np.inf, t_e2=np.inf, t_e2m=np.inf, t_resume=np.inf))
        res = Q.run_profiles(pd.DataFrame(rows), cfg, table, profiles=["v1_2m"])["v1_2m"]
        for g, rule in zip(scn["groups"], res["rule"]):
            # The integrity mark (T28) and the witness check (T27, T29) come before every evaluated step, and the
            # P11 tables carry neither field: such groups must get their pre-empting rule instead (all_paths only).
            pr = g["policy_rec"]
            ws = (pr.get("witness") or {}).get("status", "ok")
            if pr.get("integrity_violation"):
                assert g["route"]["rule"] == "A1-integrity", (name, g["index"])
                continue
            if ws != "ok":
                want = "U-upstream" if ws == "silent_with_meters" else "U-witness-unsupported"
                assert g["route"]["rule"] == want, (name, g["index"], ws)
                continue
            assert g["route"]["rule"] == rule, (name, g["index"], g["route"]["rule"], rule)
            n += 1
    assert n >= 20


def test_addendum_e_one_late_reading_with_power_per_meter_still_closes(cfg, table):
    _, _, rec = scored(3.0, 3.1, 0.2, 0.9, n=4)
    _, out = final(rec, table, cfg, {m: 6 for m in rec["evidence"]["meters"]}, 0.3, 1)
    assert out["rule"] == "E-closed"
