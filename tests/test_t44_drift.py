"""T44 (audit RM-A16): protocol 12's drift rules M1/M2 on the runtime path as a FLAG, never a verdict. SIMULATED.

Real path: a temporary scenario file read by demo_day.scenario_cfg (the demo grid, a world of the minimum 7 full weeks
of history plus the replayed day, one large meter under-reporting by half from the start of the scored week through the
existing injector class "scale"), demo_day.write_day into tmp_path with and without runtime={"drift_monitor": True} on one shared
simulation, then ui/state.load on that folder. The demo world (15 days) stays a no-op. The injection is a test input
chosen so that a rule names the faulty meter, not a measured rate. It is under-reporting, the fault protocol 12
detects in development (ledger P12-02), not drift: protocol 12 measured drift as not detectable (P12-03, P12-05),
and on this world a drifting meter, small or large, is not the one M1/M2 name (the D2 regression spreads a slow drift
over the other meters). A small meter halved is not named either, so the test uses a large one. No number of this
file is a claim."""
import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

from shahid import demo_day, detect, explain, p12_meter_health as P12, runtime_hooks as RH, scenario
from shahid.cp5_compare import inputs_of
from shahid.hooks import t44_drift as T44

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ui"))
import state  # noqa: E402

NAME = "t44_drift_week"
DAYS = 50  # 7 full weeks of history (the monitor's minimum with the current configs) plus the replayed day
DRIFT_METER = 34  # column index of the faulty meter (injector spec): one of the largest consumers of this world
DRIFT = {"class": "scale", "meter": DRIFT_METER, "value": 0.5, "hour": -168}  # half from 00:00 of the scored week
_SIMS, _ORIG_SIM = {}, scenario.simulate


def _cached_sim(cfg):
    """scenario.simulate once per world and observation (the runtime key is not a simulator input)."""
    key = json.dumps({k: v for k, v in cfg.items() if k != "runtime"}, sort_keys=True, default=str)
    if key not in _SIMS:
        _SIMS[key] = _ORIG_SIM(cfg)
    return copy.deepcopy(_SIMS[key])


def _scenario_file(path, days=DAYS, inject=(DRIFT,)):
    demo = yaml.safe_load(open(ROOT / "configs" / "demo_scenarios.yaml", encoding="utf8"))
    s = {"description": "T44 test day (SIMULATED): one large meter under-reports by half during the week before the replayed day",
         "events": []}
    if inject:
        s["inject"] = [dict(x) for x in inject]
    doc = {"world": {**demo["world"], "days": days}, "seed": demo["seed"], "scenarios": {NAME: s}}
    path.write_text(yaml.safe_dump(doc), encoding="utf8")
    return path


def _entries(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf8").splitlines() if x]


@pytest.fixture(scope="module")
def days(tmp_path_factory):
    """One simulation, written twice: with the trigger (on) and without it (off)."""
    root = tmp_path_factory.mktemp("t44")
    cfg, desc, day0 = demo_day.scenario_cfg(NAME, path=str(_scenario_file(root / "scn.yaml")))
    assert "runtime" not in cfg
    with pytest.MonkeyPatch.context() as mp:
        mp.delenv("SHAHID_OUTBOX", raising=False)
        mp.setattr(scenario, "simulate", _cached_sim)
        on = demo_day.write_day(NAME, cfg, desc, day0, root / "on", "test", runtime={"drift_monitor": True})
        off = demo_day.write_day(NAME, cfg, desc, day0, root / "off", "test")
        sim = _cached_sim(cfg)
    return {"cfg": cfg, "day0": day0, "sim": sim,
            "on": json.loads(Path(on).read_text(encoding="utf8")), "off": json.loads(Path(off).read_text(encoding="utf8")),
            "on_dir": root / "on", "off_dir": root / "off"}


# --------------------------------------------------------------------------------------------- the hook's contract
def test_hook_declares_a_flag_only():
    assert set(T44.HOOK) == {"day", "kinds", "lanes"}  # no record, route, explain or sink: nothing is rerouted
    assert T44.HOOK["kinds"] == ("drift_flag",) and T44.HOOK["lanes"] == ("FLAGS",)
    assert "shahid.hooks.t44_drift" in RH.HOOK_MODULES and "drift_flag" in RH.entry_kinds()


def test_minimum_history_follows_the_configs():
    mcfg, scfg = T44._yaml(T44.MONITOR), T44._yaml(T44.STUDY)
    W = T44.min_weeks(mcfg, scfg)
    start, train = mcfg["rules"]["start_week"], scfg["week_roles"]["train"]
    assert P12.week_role_mask(W - 1, start, train).sum() == 2 > P12.week_role_mask(W - 2, start, train).sum()
    assert W == 7 and (DAYS - 1) == 7 * W  # the test world holds exactly the minimum


def test_thresholds_are_the_frozen_ones():
    stored = json.loads((ROOT / "results" / "p12" / "dev.json").read_text(encoding="utf8"))["thresholds"]
    assert T44.thresholds() == {"theta1": stored["theta1"], "theta2": stored["theta2"]}


def test_no_trigger_or_too_little_history_adds_nothing():
    E, T = np.ones((7 * P12.WEEK, 3)), np.ones(7 * P12.WEEK)
    for ctx in (None, {}, {"runtime": None}, {"runtime": {"other": 1}}, {"runtime": {"drift_monitor": False}},
                {"runtime": "drift_monitor"}):
        assert T44.day(E, None, T, ["a", "b", "c"], None, len(T), ctx) is None
    on = {"runtime": {"drift_monitor": True}}
    demo = yaml.safe_load(open(ROOT / "configs" / "demo_scenarios.yaml", encoding="utf8"))["world"]
    d0 = (demo["days"] - 1) * 96  # the demo world's replayed day: two weeks of history
    assert T44.day(E[:d0], None, T[:d0], ["a", "b", "c"], None, d0, on) is None
    assert RH.day_flags(E[:d0], None, T[:d0], ["a", "b", "c"], None, d0, on) == []


def test_demo_world_stays_a_no_op(tmp_path, monkeypatch):
    """The 15-day demo world on the real path with the trigger: no runtime_flags key, no flag in the log."""
    monkeypatch.delenv("SHAHID_OUTBOX", raising=False)
    monkeypatch.setattr(scenario, "simulate", _cached_sim)
    cfg, desc, day0 = demo_day.scenario_cfg("calm")
    p = demo_day.write_day("calm", cfg, desc, day0, tmp_path, "test", runtime={"drift_monitor": True})
    doc = json.loads(Path(p).read_text(encoding="utf8"))
    assert "runtime_flags" not in doc
    assert not [e for e in _entries(tmp_path / "calm_log.jsonl") if e.get("kind") == "drift_flag"]


# ------------------------------------------------------------------------------------------------ the real path
def test_flags_are_well_formed_and_disclose_the_negative_result(days):
    flags = days["on"]["runtime_flags"]
    assert flags, "the injected under-reporting should make M1 or M2 fire for that meter"
    ids = days["on"]["meter_id"]
    assert ids[DRIFT_METER] in {m for f in flags for m in f["meters"]}
    for f in flags:
        RH._check_flag("shahid.hooks.t44_drift", T44.HOOK, f)  # the seam's own guard
        assert set(f) == {"kind", "meters", "rule", "text", "at_interval"} and f["kind"] == "drift_flag"
        assert f["rule"] in ("M1", "M2") and f["at_interval"] == 0 and len(f["meters"]) == 1 and f["meters"][0] in ids
        assert json.loads(json.dumps(f, allow_nan=False)) == f
        t = f["text"]
        assert "P12-03" in t and "P12-05" in t and "not evidence of drift" in t and "SIMULATED" in t
        assert f"rule {f['rule']}" in t and "protocol 12" in t
        assert "ticket" not in t.lower() and "dispatch" not in t.lower() and "%" not in t
    assert len({(f["meters"][0], f["rule"]) for f in flags}) == len(flags)


def test_routes_and_explanations_equal_the_run_without_the_hook(days):
    on, off = days["on"], days["off"]
    assert "runtime_flags" not in off
    assert set(on) - set(off) == {"runtime_flags"}
    assert on["stamp"]["config"]["runtime"] == {"drift_monitor": True} and "runtime" not in off["stamp"]["config"]
    assert len(on["groups"]) == len(off["groups"])
    for a, b in zip(on["groups"], off["groups"]):
        assert a["escalation"] == b["escalation"] and a["record"] == b["record"] and a["explanation"] == b["explanation"]
    assert on["meter_health"] == off["meter_health"]


def test_flags_are_chained_in_the_log(days):
    lp_on, lp_off = days["on_dir"] / f"{NAME}_log.jsonl", days["off_dir"] / f"{NAME}_log.jsonl"
    assert explain.verify_log(lp_on) == (True, None) and explain.verify_log(lp_off) == (True, None)
    on, off = _entries(lp_on), _entries(lp_off)
    logged = [e for e in on if e.get("kind") == "drift_flag"]
    assert [{k: v for k, v in e.items() if k not in ("hash", "prev", "seq", "log_id")} for e in logged] == days["on"]["runtime_flags"]
    assert not [e for e in off if e.get("kind") == "drift_flag"]
    strip = lambda es: [{k: v for k, v in e.items() if k not in ("hash", "prev", "seq", "log_id")}  # noqa: E731
                        for e in es if e.get("kind") != "drift_flag"]
    a, b = strip(on), strip(off)
    assert len(a) == len(b)
    for x, y in zip(a, b):
        assert x.get("escalation", x.get("route")) == y.get("escalation", y.get("route"))
        assert x.get("explanation") == y.get("explanation")


def test_console_shows_the_flags_in_the_flags_lane_and_routes_are_unchanged(days, monkeypatch):
    lanes = {}
    for k in ("on", "off"):
        monkeypatch.setattr(state, "DEMO", days[f"{k}_dir"])
        scn = state.load(NAME)
        assert scn["log_check"][0], scn["log_check"]
        q = state.queues(scn, state.INTERVALS - 1, [])
        for g in scn["groups"]:
            assert g["route"] == g["v1_escalation"]
        lanes[k] = (scn, q)
    scn, q = lanes["on"]
    flags = days["on"]["runtime_flags"]
    assert [(f["kind"], f["meters"], f["text"]) for f in q["FLAGS"]] == [(f["kind"], f["meters"], f["text"]) for f in flags]
    assert [f["hash"] for f in q["FLAGS"]] == [e["hash"] for e in scn["hook_log"]["drift_flag"]]
    assert not lanes["off"][1]["FLAGS"] and lanes["off"][0]["hook_log"] == {}
    chain = ("hash", "prev", "seq", "log_id")  # the flags are chained before the verdicts, so chain fields differ
    same = lambda g: {x: v for x, v in g.items() if x not in chain} if isinstance(g, dict) else g  # noqa: E731
    for k in q:  # every other lane holds the same items with and without the hook
        if k != "FLAGS":
            assert [same(g) for g in q[k]] == [same(g) for g in lanes["off"][1][k]], k
    report = state.shift_report(NAME, scn, state.INTERVALS - 1, [])
    assert "- FLAGS:" in report


# --------------------------------------------------------------------- protocol 12 equality (fast, same arrays)
def _history(days):
    """The history the hook reads: readings arrived by 00:00 of the replayed day (T44.known_by)."""
    _, ids, E, A, T = detect.arrays(inputs_of(days["sim"]))
    d0 = days["day0"]
    a = d0 - (d0 // P12.WEEK) * P12.WEEK
    return ids, T44.known_by(E, A, a, d0), T[a:d0]


def test_findings_equal_protocol_12_fault_free_state(days):
    """M1/M2 of the last week equal p12_meter_health.fault_free_state (the study's own pass) on the same history and
    the frozen thresholds: same functions, same calibration rule, no refit."""
    ids, Eh, Th = _history(days)
    mcfg, scfg = T44._yaml(T44.MONITOR), T44._yaml(T44.STUDY)
    th = T44.thresholds()
    ff = P12.fault_free_state(Eh, Th, ids, mcfg, scfg, "variant", th)
    want = set()
    for n, mid in enumerate(ids):
        if ff["m1"][-1, n]:
            want.add((mid, "M1", "M_LOW" if ff["Z"][-1, n] > 0 else "M_HIGH"))
        if ff["m2"][-1, n]:
            want.add((mid, "M2", "M_LOW" if ff["m2dr"][-1, n] > 0 else "M_HIGH"))
    got = T44.findings(Eh, Th, ids, mcfg, scfg, th)
    assert set(got) == want and len(got) == len(want)
    assert {(m, r) for m, r, _ in got} == {(f["meters"][0], f["rule"]) for f in days["on"]["runtime_flags"]}


def test_monitor_abstains_on_a_broken_transformer_series(days):
    ids, Eh, Th = _history(days)
    Tb = Th.copy()
    Tb[100] = np.nan
    on = {"runtime": {"drift_monitor": True}}
    E = np.vstack([Eh, np.ones((96, Eh.shape[1]))])
    A = np.zeros(E.shape)  # every reading arrived before the replayed day
    assert T44.day(E, A, np.concatenate([Tb, np.ones(96)]), ids, None, len(Th), on) is None
    assert T44.day(E, A, np.concatenate([Th, np.ones(96)]), ids, None, len(Th), on) is not None


def test_a_reading_delivered_after_midnight_is_not_read(days):
    """Review minor (look-ahead): the flag is known at 00:00 (at_interval 0), so a history reading that arrives after
    00:00 of the replayed day counts as missing, and changing its value changes nothing."""
    _, ids, E, A, T = detect.arrays(inputs_of(days["sim"]))
    d0 = days["day0"]
    a = d0 - (d0 // P12.WEEK) * P12.WEEK
    on = {"runtime": {"drift_monitor": True}}
    A2, E2 = A.copy(), E.copy()
    late = (slice(d0 - 7 * 96, d0), DRIFT_METER)  # the scored week of the halved meter, delivered at 06:00
    A2[late] = d0 + 24
    assert np.isnan(T44.known_by(E2, A2, a, d0)[-7 * 96:, DRIFT_METER]).all()
    assert (~np.isnan(T44.known_by(E, A, a, d0)[-7 * 96:, DRIFT_METER])).any()
    base = T44.day(E2, A2, T, ids, None, d0, on)
    E2[late] = 1000.0  # a value no one could know at 00:00
    assert T44.day(E2, A2, T, ids, None, d0, on) == base
    assert T44.findings(T44.known_by(E2, A2, a, d0), T[a:d0], list(ids), T44._yaml(T44.MONITOR),
                        T44._yaml(T44.STUDY), T44.thresholds()) == [(f["meters"][0], f["rule"],
                        "M_LOW" if "lower" in f["text"] else "M_HIGH") for f in base or []]


def test_drift_is_not_named_and_fault_free_meters_are(tmp_path, monkeypatch):
    """The negative result behind LIMITATIONS item 17 (P12-03, P12-05): a large meter drifting over the scored week is
    not among the meters M1/M2 name, while meters with no fault are; the halved meter of the main fixture is named,
    and so are others. A property of this test world, not a rate."""
    monkeypatch.setattr(scenario, "simulate", _cached_sim)
    drift = {"class": "drift", "meter": DRIFT_METER, "value": -0.8, "hour": -168}
    cfg, _, day0 = demo_day.scenario_cfg(NAME, path=str(_scenario_file(tmp_path / "drift.yaml", inject=(drift,))))
    _, ids, E, A, T = detect.arrays(inputs_of(_cached_sim(cfg)))
    a = day0 - (day0 // P12.WEEK) * P12.WEEK
    got = T44.findings(T44.known_by(E, A, a, day0), T[a:day0], list(ids),
                       T44._yaml(T44.MONITOR), T44._yaml(T44.STUDY), T44.thresholds())
    named = {m for m, _, _ in got}
    assert named and ids[DRIFT_METER] not in named


def test_the_halved_meter_is_named_with_fault_free_ones(days):
    named = {f["meters"][0] for f in days["on"]["runtime_flags"]}
    assert days["on"]["meter_id"][DRIFT_METER] in named and len(named) > 1
