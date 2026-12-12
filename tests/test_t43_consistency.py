"""T43 (audit D-VIII-corr, RM-K24): value-consistency flags and the planned-work mask, through the real runtime path
(demo_day.write_day on a demo scenario into tmp_path, then the console's ui/state.load on that folder). SIMULATED.
Two simulations, each once per module: the small_group world (an outage of a two-meter line at 09:00) and the same
world with meter-side offsets (shahid.inject class "offset") that make impossible readings. Built and tested; no rate."""
import copy
import inspect
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from shahid import demo_day, explain, runtime_hooks as RH, scenario
from shahid.hooks import t43_consistency as C

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ui"))
import state  # noqa: E402

NAME = "small_group"
PLANNED_MEMBERS = ["m033", "m080"]  # the stored 09:00 outage group of small_group (interval 36)
ONSET = 36
SOURCE = "Operator notice 12/2026 (SIMULATED)"
ANNOUNCE = {"meters": PLANNED_MEMBERS, "from_interval": 34, "to_interval": 44, "source": SOURCE}
NEG, POS, PV_NEG = 40, 60, 69  # meter indices: two without PV, one with PV (stored pv_kw of the demo world)
INJECT = [{"class": "offset", "meter": NEG, "value": -2.0, "hour": 2, "duration_steps": 8},
          {"class": "offset", "meter": PV_NEG, "value": -0.5, "hour": 2, "duration_steps": 8},
          {"class": "offset", "meter": POS, "value": 1.0, "hour": 14, "duration_steps": 16}]
_SIMS, _ORIG_SIM = {}, scenario.simulate


def _cached_sim(cfg):
    key = json.dumps({k: v for k, v in cfg.items() if k != "runtime"}, sort_keys=True, default=str)
    if key not in _SIMS:
        _SIMS[key] = _ORIG_SIM(cfg)
    return copy.deepcopy(_SIMS[key])


def _strip(o):
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if k != "version"}
    if isinstance(o, list):
        return [_strip(v) for v in o]
    return "bayes@*" if isinstance(o, str) and o.startswith("bayes@") else o


def _same(a, b, path=""):
    if isinstance(a, float) or isinstance(b, float):
        assert math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12), (path, a, b)
    elif isinstance(a, dict):
        assert isinstance(b, dict) and set(a) == set(b), (path, set(a) ^ set(b))
        for k in a:
            _same(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{path}[{i}]")
    else:
        assert type(a) is type(b) and a == b, (path, a, b)


def _entries(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf8").splitlines() if x]


def _write(name, out, path=demo_day.CFG, **kw):
    cfg, desc, day0 = demo_day.scenario_cfg(name, path=path)
    return Path(demo_day.write_day(name, cfg, desc, day0, out, f"python -m shahid.demo_day {name}", **kw))


def _doc(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


@pytest.fixture(scope="module")
def days(tmp_path_factory):
    """A tmp copy of configs/demo_scenarios.yaml with two scenarios that carry a runtime key, and the written days."""
    root = tmp_path_factory.mktemp("t43")
    d = yaml.safe_load(open(ROOT / demo_day.CFG, encoding="utf8"))
    base = d["scenarios"][NAME]
    d["scenarios"]["t43_planned"] = {**copy.deepcopy(base), "runtime": {"planned_work": dict(ANNOUNCE)}}
    d["scenarios"]["t43_values"] = {**copy.deepcopy(base), "inject": copy.deepcopy(INJECT),
                                    "runtime": {"consistency": True, "planned_work": dict(ANNOUNCE)}}
    cfgp = root / "demo_scenarios.yaml"
    cfgp.write_text(yaml.safe_dump(d, sort_keys=False), encoding="utf8")
    with pytest.MonkeyPatch.context() as mp:
        mp.delenv("SHAHID_OUTBOX", raising=False)
        mp.setattr(scenario, "simulate", _cached_sim)
        out = {"plain": _write(NAME, root / "plain"),
               "planned": _write("t43_planned", root / "planned", path=cfgp),
               "values": _write("t43_values", root / "values", path=cfgp)}
    return root, cfgp, out


@pytest.fixture
def cached(monkeypatch):
    monkeypatch.delenv("SHAHID_OUTBOX", raising=False)
    monkeypatch.setattr(scenario, "simulate", _cached_sim)


def _console(monkeypatch, p, name):
    monkeypatch.setattr(state, "DEMO", Path(p).parent)
    return state.load(name)


def _check_console(scn, lp):
    """Console route and explanation equal the logged ones, group by group; the chain verifies."""
    assert scn["log_check"][0], scn["log_check"]
    assert explain.verify_log(lp) == (True, None)
    verdicts = [e for e in _entries(lp) if "kind" not in e]
    assert len(verdicts) == len(scn["groups"])
    for g, e in zip(scn["groups"], verdicts):
        assert g["route"] == g["v1_escalation"] == e["escalation"], g["index"]
        assert state.explanation(g) == g["explanation"] == e["explanation"], g["index"]


# --- the hook is registered and declares only its own kind -------------------------------------------------------
def test_hook_is_registered():
    names = [n for n, _ in RH.hooks()]
    assert "shahid.hooks.t43_consistency" in names
    assert "consistency" in RH.entry_kinds()
    assert set(C.HOOK) <= RH.KEYS and C.HOOK["lanes"] == ("PLANNED", "FLAGS")


# --- no trigger: nothing changes ----------------------------------------------------------------------------------
def test_day_without_runtime_equals_the_stored_day(days):
    _, _, out = days
    doc, stored = _doc(out["plain"]), _doc(ROOT / "results" / "demo" / f"{NAME}.json")
    assert "runtime_flags" not in doc and set(doc) == set(stored)
    for k in set(doc) - {"stamp"}:
        _same(_strip(doc[k]), _strip(stored[k]), k)
    assert all("planned_work" not in g["record"] for g in doc["groups"])


def test_day_without_runtime_is_byte_identical_to_a_day_without_the_registry(days, tmp_path, monkeypatch, cached):
    _, _, out = days
    monkeypatch.setattr(RH, "HOOK_MODULES", ())
    p = _write(NAME, tmp_path)
    a, b = _doc(out["plain"]), _doc(p)
    a["stamp"].pop("date"), b["stamp"].pop("date")
    assert a == b
    log = f"{NAME}_log.jsonl"
    assert (tmp_path / log).read_bytes() == out["plain"].with_name(log).read_bytes()


# --- B. planned-work mask -> H2 -------------------------------------------------------------------------------------
def test_planned_group_goes_to_the_planned_lane(days, monkeypatch):
    _, _, out = days
    doc, plain = _doc(out["planned"]), _doc(out["plain"])
    assert "runtime_flags" not in doc  # consistency not asked for: the value rules do not run
    planned = [i for i, g in enumerate(doc["groups"]) if g["escalation"]["rule"] == C.RULE]
    assert len(planned) == 1
    g, g0 = doc["groups"][planned[0]], plain["groups"][planned[0]]
    assert sorted(g["meters"]) == PLANNED_MEMBERS and g["t0"] - (g["t0"] // 96) * 96 == ONSET
    assert g["record"]["planned_work"] == {"source": SOURCE, "from_interval": 34, "to_interval": 44}
    r = g["escalation"]
    assert r["handled_by"] == "HUMAN" and r["queue"] == "planned" and r["recheck"] is None
    assert r["replaces"] == g0["escalation"]["rule"] == "W-outage-watch"
    assert g["verdict"] == g0["verdict"] and {k: v for k, v in g["record"].items() if k != "planned_work"} == g0["record"]
    action = RH.load_runtime_route(C.RULE)["action"]
    assert g["explanation"].startswith(explain.explain_policy(g["record"], r)) and SOURCE in g["explanation"]
    assert g["explanation"].endswith(action) and "dispatch" not in g["explanation"].lower()
    for i, (a, b) in enumerate(zip(doc["groups"], plain["groups"])):  # every other group keeps its route and text
        if i != planned[0]:
            assert a == b, i

    lp = out["planned"].with_name("t43_planned_log.jsonl")
    scn = _console(monkeypatch, out["planned"], "t43_planned")
    _check_console(scn, lp)
    q = state.queues(scn, state.INTERVALS - 1, [])
    assert [x["index"] for x in q["PLANNED"]] == planned and not q["FLAGS"]
    from panels import queues as qp
    assert len(qp.rows(q["PLANNED"], state.INTERVALS - 1, scn)) == 1
    assert "- PLANNED:" in state.shift_report("t43_planned", scn, state.INTERVALS - 1, [])


@pytest.mark.parametrize("announce, planned", [
    ({**ANNOUNCE, "meters": ["m033"]}, False),                              # only part of the group announced
    ({**ANNOUNCE, "meters": ["m080", "m001"]}, False),                      # another part of it
    ({**ANNOUNCE, "from_interval": 40, "to_interval": 60}, False),          # window opens after the onset
    ({**ANNOUNCE, "from_interval": 0, "to_interval": ONSET - 1}, False),    # window closes before the onset
    ({**ANNOUNCE, "from_interval": ONSET, "to_interval": ONSET}, True),     # both ends included
    ({**ANNOUNCE, "meters": ["m033", "m080", "m081"]}, True),               # a larger announced set
])
def test_partial_or_outside_announcement_keeps_the_normal_route(days, tmp_path, cached, announce, planned):
    _, _, out = days
    plain = _doc(out["plain"])
    doc = _doc(_write(NAME, tmp_path, runtime={"planned_work": announce}))
    rules = [g["escalation"]["rule"] for g in doc["groups"]]
    if planned:
        assert rules.count(C.RULE) == 1
    else:
        assert C.RULE not in rules and all("planned_work" not in g["record"] for g in doc["groups"])
        assert doc["groups"] == plain["groups"]


# --- A. value rules -------------------------------------------------------------------------------------------------
def test_value_flags_flow_into_the_log_and_the_console(days, monkeypatch):
    _, _, out = days
    doc = _doc(out["values"])
    flags = doc["runtime_flags"]
    ids, arr = doc["meter_id"], doc["arrival"]
    v1 = [f for f in flags if f["text"].startswith("Consistency rule V1")]
    v2 = [f for f in flags if f["text"].startswith("Consistency rule V2")]
    assert v1 and v2 and len(v1) + len(v2) == len(flags)
    assert doc["pv_kw"][NEG] == 0 and doc["pv_kw"][POS] == 0 and doc["pv_kw"][PV_NEG] > 0
    assert {m for f in v1 for m in f["meters"]} == {ids[NEG]}  # the PV meter's negative readings are legal export
    for f in flags:
        assert f["kind"] == "consistency" and not set(f) & {"cause", "verdict", "route"}
        assert isinstance(f["at_interval"], int) and 0 <= f["at_interval"] <= state.INTERVALS - 1
    for f in v1:  # inside the injected window, visible from the reading's arrival
        i = int(f["text"].split("(interval ")[1].split(")")[0])
        assert 8 <= i < 16 and f["at_interval"] == arr[i][NEG] and doc["energy"][i][NEG] < 0
    def reported(i):
        return [j for j, a in enumerate(arr[i]) if a is not None and 0 <= a <= state.INTERVALS - 1]

    for f in v2:  # the meters that reported, every missing one without PV (SURGEDAY); visible once the last arrived
        i = int(f["text"].split("(interval ")[1].split(")")[0])
        rep = reported(i)
        assert 56 <= i < 72 and f["meters"] == [ids[j] for j in rep]
        assert all(doc["pv_kw"][j] == 0 for j in range(len(ids)) if j not in rep)
        assert f["at_interval"] == max(arr[i][j] for j in rep)
    exporting_missing = [i for i in range(56, 72) if any(doc["pv_kw"][j] != 0 for j in range(len(ids))
                                                         if j not in reported(i))]
    flagged = {int(f["text"].split("(interval ")[1].split(")")[0]) for f in v2}
    assert not flagged & set(exporting_missing)  # a missing meter that could export makes the interval abstain

    lp = out["values"].with_name("t43_values_log.jsonl")
    entries = _entries(lp)
    logged = [{k: v for k, v in e.items() if k not in ("hash", "prev", "log_id", "seq")} for e in entries
              if e.get("kind") == "consistency"]
    assert logged == flags
    scn = _console(monkeypatch, out["values"], "t43_values")
    _check_console(scn, lp)
    assert [e["text"] for e in scn["hook_log"]["consistency"]] == [f["text"] for f in flags]
    for c in (0, 30, 60, state.INTERVALS - 1):  # a flag shows from its at_interval, never earlier
        q = state.queues(scn, c, [])
        assert [(f["kind"], f["meters"], f["text"]) for f in q["FLAGS"]] == \
            [(f["kind"], f["meters"], f["text"]) for f in flags if f["at_interval"] <= c]
    q = state.queues(scn, state.INTERVALS - 1, [])
    assert [g["index"] for g in q["PLANNED"]] == [i for i, g in enumerate(doc["groups"])
                                                 if g["escalation"]["rule"] == C.RULE] != []
    report = state.shift_report("t43_values", scn, state.INTERVALS - 1, [])
    assert "- PLANNED:" in report and "- FLAGS:" in report


def test_clean_day_with_consistency_on_emits_no_flag(days, tmp_path, cached):
    """The stored world without meter faults: every value rule abstains or passes; the day keeps its groups."""
    _, _, out = days
    doc = _doc(_write(NAME, tmp_path, runtime={"consistency": True}))
    assert "runtime_flags" not in doc and doc["groups"] == _doc(out["plain"])["groups"]


# --- unit checks of the rules (no simulation) ----------------------------------------------------------------------
M, TM = C.model()
DAY0 = 2


def _arr(E, A=None):
    E = np.array(E, float)
    return E, (np.tile(np.arange(len(E))[:, None] + 1.0, (1, E.shape[1])) if A is None else np.array(A, float))


def test_tolerances_come_from_the_declared_model_only():
    d = yaml.safe_load(open(ROOT / "configs" / "defaults.yaml", encoding="utf8"))
    assert (M, TM) == (d["meter"], d["tmeter"])
    assert C.tol_negative(M) == d["meter"]["noise_abs_kwh"] + d["meter"]["quant_kwh"]
    row, t = np.array([0.2, -0.1]), 0.5
    want = (2 * (M["noise_abs_kwh"] + M["quant_kwh"]) + (M["noise_rel_sd"] + M["gain_sd"]) * 0.3
            + (TM["noise_rel_sd"] + TM["gain_sd"]) * 0.5 + TM["quant_kwh"] + TM.get("noise_abs_kwh", 0))
    assert math.isclose(C.tol_balance(row, t, M, TM), want)


def test_negative_rule_flags_only_a_meter_known_to_have_no_pv():
    tol = C.tol_negative(M)
    bad = -(tol + M["quant_kwh"])
    E, A = _arr([[0.1] * 4, [0.1] * 4, [bad] * 4, [bad] * 4, [-tol] * 4, [bad] * 4, [bad] * 4])
    meters = ["a", "b", "c", "d"]
    pv = {"a": 0.0, "b": 5.0, "c": None, "d": float("nan")}
    f = C.rule_negative(E, A, meters, pv, DAY0, M)
    # meter a: two runs (rows 2-3, row 5; row 6 arrives after the last cursor); -tol is inside the tolerance;
    # b has PV; c and d abstain
    assert [(x["meters"], x["at_interval"]) for x in f] == [(["a"], 1), (["a"], 4)]
    assert "interval 0)" in f[0]["text"] and "meter.noise_abs_kwh + meter.quant_kwh" in f[0]["text"]
    A[2, 0] = np.inf  # never arrived: no reading, no flag
    A[3, 0] = len(E)  # arrives after the console's last cursor
    assert [x["at_interval"] for x in C.rule_negative(E, A, meters, pv, DAY0, M)] == [4]
    assert C.rule_negative(E, A, meters, pv, len(E), M) == []  # history rows are never checked


def test_balance_rule_abstains_unless_every_meter_reported():
    E, A = _arr([[1.0, 1.0]] * 6)
    T = np.array([2.1, 2.1, 1.0, 1.0, 2.0, 1.0])  # row 4 balances; row 5 arrives after the last cursor
    f = C.rule_balance(E, A, T, ["a", "b"], DAY0, M, TM)
    assert [x["at_interval"] for x in f] == [1, 2] and all(x["meters"] == ["a", "b"] for x in f)
    assert "interval 0)" in f[0]["text"] and "add up to 2.000 kWh" in f[0]["text"]
    A[3, 1] = np.inf  # one meter never reported: abstain
    T[2] = np.nan  # transformer reading missing (a stopped transformer meter): abstain
    assert [x["at_interval"] for x in C.rule_balance(E, A, T, ["a", "b"], DAY0, M, TM)] == []
    T2 = np.full(6, 2.0 - 0.5 * C.tol_balance(E[0], 2.0, M, TM))  # inside the tolerance
    assert C.rule_balance(E, _arr(E)[1], T2, ["a", "b"], DAY0, M, TM) == []


def test_balance_rule_checks_an_interval_whose_missing_meters_cannot_export():
    """SURGEDAY: a meter without PV cannot export, so when only such meters are missing the reported readings alone
    must still fit under the transformer reading; a missing meter with PV, or with no PV information, abstains."""
    E, A = _arr([[1.0, 1.0, 0.3]] * 6)
    A[:, 2] = np.inf  # meter c never reports
    tol = C.tol_balance(E[0, :2], 1.0, M, TM)
    T = np.array([2.5, 2.5, 2.0 - 2 * tol, 2.5, 2.0, 2.0])  # row 2 over-reports; row 5 arrives after the last cursor
    meters = ["a", "b", "c"]
    f = C.rule_balance(E, A, T, meters, DAY0, M, TM, {"a": 0.0, "b": 0.0, "c": 0.0})
    assert [(x["meters"], x["at_interval"]) for x in f] == [(["a", "b"], 1)]
    assert ("2 of the 3 meters under the transformer reported and the 1 that did not have no PV" in f[0]["text"]
            and "add up to 2.000 kWh" in f[0]["text"])
    for pv in ({"a": 0.0, "b": 0.0, "c": 5.0}, {"a": 0.0, "b": 0.0, "c": None}, None):  # c could be exporting
        assert C.rule_balance(E, A, T, meters, DAY0, M, TM, pv) == []
    full = C.rule_balance(E, _arr(E)[1], T + 0.3, meters, DAY0, M, TM, {"a": 0.0, "b": 0.0, "c": 0.0})
    assert [x["meters"] for x in full] == [meters] and "every one of the 3 meters" in full[0]["text"]


def test_rating_and_register_rules_are_not_checkable_on_this_data(days):
    root, _, _ = days
    assert C.rule_rating() == [] and C.rule_register() == []
    doc = C.__doc__
    assert "V3 energy above a physical bound per interval: not checkable on this data" in doc
    assert "V4 register going backwards: not checkable on this data" in doc
    assert set(C.NOT_CHECKABLE) == {"V3", "V4"}
    # pinned inputs: a rating column or a register field would make the rule checkable; then build it
    cfg, _, _ = demo_day.scenario_cfg(NAME)
    key = json.dumps({k: v for k, v in cfg.items() if k != "runtime"}, sort_keys=True, default=str)
    inputs = demo_day.inputs_of(_SIMS[key])  # the simulation of the module fixture
    assert list(inputs["meters"].columns) == ["meter_id", "concentrator_id", "pv_kw"]
    schema = json.loads((ROOT / "schemas" / "reading.schema.json").read_text(encoding="utf8"))
    assert set(schema["properties"]) == {"meter_id", "interval_start", "energy_kwh", "arrival_ts", "voltage_v"}


def test_each_trigger_needs_its_own_key():
    E, A = _arr([[-1.0]] * 4)
    inputs = {"meters": pd.DataFrame({"meter_id": ["a"], "concentrator_id": [0], "pv_kw": [0.0]})}
    for rt in ({"planned_work": ANNOUNCE}, {"drift": {"x": 1}}, {"consistency": "yes"}, {"outbox": True}):
        ctx = {"runtime": rt, "day0": 0}
        assert C.day(E, A, np.zeros(4), ["a"], inputs, 0, ctx) is None
    assert C.day(E, A, np.zeros(4), ["a"], inputs, 0, {"runtime": {"consistency": True}})
    g = {"t0": ONSET, "meters": PLANNED_MEMBERS}
    for rt in ({"consistency": True}, {"drift": {"x": 1}}):
        assert C.record({"cause": "OUTAGE"}, g, {"runtime": rt, "day0": 0}) is None
    assert C.record({"cause": "OUTAGE"}, g, {"runtime": {"planned_work": ANNOUNCE}, "day0": 0})["planned_work"]


@pytest.mark.parametrize("bad", [
    {"meters": ["m033"]}, {**ANNOUNCE, "meters": []}, {**ANNOUNCE, "meters": [33]},
    {**ANNOUNCE, "from_interval": 9, "to_interval": 8}, {**ANNOUNCE, "from_interval": 1.5},
    {**ANNOUNCE, "source": " "}, ["m033"],
])
def test_malformed_announcement_is_refused(bad):
    with pytest.raises(ValueError):
        C.record({}, {"t0": ONSET, "meters": ["m033"]}, {"runtime": {"planned_work": bad}, "day0": 0})


def test_route_and_explain_are_no_ops_without_the_marker_or_the_rule():
    route = {"rule": "W-watch", "action": "x", "handled_by": "AUTOMATED"}
    assert C.route({"cause": "OUTAGE"}, route) is None and C.explain({"cause": "OUTAGE"}, route, "t") is None
    marked = {"planned_work": {"source": SOURCE, "from_interval": 1, "to_interval": 2}}
    assert C.route(marked, route)["rule"] == C.RULE
    for rid in ("A1-integrity", "U-upstream", "W-watch"):  # the seam keeps these routes: no planned-work sentence
        assert C.explain(marked, {**route, "rule": rid}, "t") is None
    assert RH.reroute(marked, {"rule": "A1-integrity", "handled_by": "HUMAN"})["rule"] == "A1-integrity"
    text = C.explain(marked, RH.load_runtime_route(C.RULE), "t")
    assert text.startswith("t ") and SOURCE in text and text.endswith(RH.load_runtime_route(C.RULE)["action"])


def test_announced_communication_failure_keeps_its_route_and_recheck():
    """Power on contradicts the announcement: the verdict stays provisional with its re-check and escalation (I5)."""
    marked = {"cause": "COMMS_FAILURE", "planned_work": {"source": SOURCE, "from_interval": 1, "to_interval": 2}}
    r3 = {"rule": "R3-confident-comms-provisional", "action": "x", "handled_by": "AUTOMATED", "queue": "provisional",
          "urgency": "provisional", "recheck": {"kind": "backlog"}}
    assert C.route(marked, r3) is None and C.route(marked, {**r3, "recheck": None, "rule": "R4-comms-other"}) is None
    assert RH.reroute(marked, r3) == r3 and C.explain(marked, r3, "t") is None
    assert C.route({**marked, "cause": "OUTAGE"}, r3)["rule"] == C.RULE  # the hook proposes; the seam keeps R3
    assert RH.reroute({**marked, "cause": "OUTAGE"}, r3) == r3


def test_rules_read_only_what_the_detector_sees():
    src = inspect.getsource(C).lower()
    for word in ("truth", "label", "inject", "events", "witness_fault", "ctx[\"cfg\"]", "ctx['cfg']"):
        assert word not in src, word
