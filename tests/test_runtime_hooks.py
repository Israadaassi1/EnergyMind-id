"""Runtime-hook seam (SEAM): with no hook module present, or without a trigger, every stored demo output is
unchanged; the registry imports only what exists; every guard rejects its case (a hook route goes to a person and
never dispatches, protected routes stay, a flag is never a verdict, the outbox stays out of results/); and a fake
hook flows from the replay through the hash-chained log into the console with the console route equal to the logged
route. SIMULATED. Days regenerated (each simulation once per module, then cached): calm, concentrator_comms,
feeder_outage and all_paths (the only stored day with meter-health findings, injected meter faults and
transformer-meter faults). Regenerating every stored day took over five minutes on the reference laptop; the
other stored days run the same code path."""
import copy
import itertools
import json
import math
import sys
import types
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from shahid import demo_day, explain, runtime_hooks as RH, scenario

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"
sys.path.insert(0, str(UI))
import state  # noqa: E402

import yaml  # noqa: E402

STORED = tuple(n for n in yaml.safe_load(open(ROOT / "configs" / "demo_scenarios.yaml", encoding="utf8"))["scenarios"]
               if (ROOT / "results" / "demo" / f"{n}.json").exists())
DAYS = ("calm", "concentrator_comms", "feeder_outage", "all_paths")
_SIMS, _ORIG_SIM, _N = {}, scenario.simulate, itertools.count()


def _cached_sim(cfg):
    """scenario.simulate, once per world (the runtime key is not a simulator input); a deep copy per call."""
    key = json.dumps({k: v for k, v in cfg.items() if k != "runtime"}, sort_keys=True, default=str)
    if key not in _SIMS:
        _SIMS[key] = _ORIG_SIM(cfg)
    return copy.deepcopy(_SIMS[key])


def _strip(o):
    """Without what legitimately differs from the stored day: the detector version tag carries the commit."""
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if k != "version"}
    if isinstance(o, list):
        return [_strip(v) for v in o]
    return "bayes@*" if isinstance(o, str) and o.startswith("bayes@") else o


def _same(a, b, path=""):
    """Equal structure, keys, strings, ints and booleans; floats within a relative 1e-9 (the AC power flow differs in
    the last bits across machines, CIFIX); every verdict, route and text must match exactly."""
    if isinstance(a, float) or isinstance(b, float):
        assert not isinstance(a, bool) and not isinstance(b, bool), path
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


def _unchained(entries):
    return [_strip({k: v for k, v in e.items() if k not in ("hash", "prev", "log_id")}) for e in entries]


def _write(name, out, **kw):
    cfg, desc, day0 = demo_day.scenario_cfg(name)
    return Path(demo_day.write_day(name, cfg, desc, day0, out, f"python -m shahid.demo_day {name}", **kw))


@pytest.fixture(autouse=True)
def _no_outbox_env(monkeypatch):
    monkeypatch.delenv("SHAHID_OUTBOX", raising=False)


@pytest.fixture(scope="module")
def written(tmp_path_factory):
    with pytest.MonkeyPatch.context() as mp:
        mp.delenv("SHAHID_OUTBOX", raising=False)
        mp.setattr(scenario, "simulate", _cached_sim)
        root = tmp_path_factory.mktemp("days")
        return root, {n: _write(n, root / n) for n in DAYS}


@pytest.fixture
def cached(monkeypatch):
    monkeypatch.setattr(scenario, "simulate", _cached_sim)


def install(monkeypatch, hook):
    """A fake hook module under a fresh name (the registry caches per tuple of names)."""
    name = f"shahid.hooks._seam_test_{next(_N)}"
    m = types.ModuleType(name)
    m.HOOK = hook
    monkeypatch.setitem(sys.modules, name, m)
    monkeypatch.setattr(RH, "HOOK_MODULES", (name,))
    return name


# (a) no behaviour change -------------------------------------------------------------------------------------------
def test_registry_loads_exactly_the_listed_hook_files_and_is_the_identity_without_them(monkeypatch):
    # Track modules (T42-T44) may exist; each file under shahid/hooks/ must be listed, and only listed files load.
    files = {f"shahid.hooks.{f.stem}" for f in (ROOT / "shahid" / "hooks").glob("*.py") if f.stem != "__init__"}
    assert files <= set(RH.HOOK_MODULES) and {n for n, _ in RH.hooks()} == files
    monkeypatch.setattr(RH, "HOOK_MODULES", ())
    assert RH.hooks() == () and RH.entry_kinds() == set()
    assert RH.reroute({}, {"rule": "R1"}) == {"rule": "R1"} and RH.explain({}, {}, "t") == "t"


def test_regenerated_days_are_stored_console_days():
    assert set(DAYS) <= set(STORED)


@pytest.mark.parametrize("name", DAYS)
def test_regenerated_day_equals_the_stored_day(written, name):
    _, paths = written
    doc = json.loads(paths[name].read_text(encoding="utf8"))
    stored = json.loads((ROOT / "results" / "demo" / f"{name}.json").read_text(encoding="utf8"))
    assert "runtime_flags" not in doc and set(doc) == set(stored)
    for k in set(doc) - {"stamp"}:
        _same(_strip(doc[k]), _strip(stored[k]), k)
    log = paths[name].with_name(f"{name}_log.jsonl")
    assert explain.verify_log(log) == (True, None)
    _same(_unchained(_entries(log)), _unchained(_entries(ROOT / "results" / "demo" / f"{name}_log.jsonl")), "log")


@pytest.mark.parametrize("name", DAYS)
def test_day_without_the_registry_is_byte_identical(written, name, tmp_path, monkeypatch, cached):
    _, paths = written
    monkeypatch.setattr(RH, "HOOK_MODULES", ())
    p = _write(name, tmp_path)
    a, b = json.loads(paths[name].read_text(encoding="utf8")), json.loads(p.read_text(encoding="utf8"))
    a["stamp"].pop("date"), b["stamp"].pop("date")
    assert a == b
    log = f"{name}_log.jsonl"
    assert (tmp_path / log).read_bytes() == paths[name].with_name(log).read_bytes()


# (b) guarded import ------------------------------------------------------------------------------------------------
def test_missing_module_is_skipped_and_a_broken_one_raises(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    (tmp_path / "seam_dep_missing.py").write_text("import seam_no_such_dependency\nHOOK = {}\n", encoding="utf8")
    (tmp_path / "seam_bad_name.py").write_text("from os import seam_no_such_name\nHOOK = {}\n", encoding="utf8")
    for mod in ("seam_dep_missing", "seam_bad_name"):
        monkeypatch.delitem(sys.modules, mod, raising=False)
    monkeypatch.setattr(RH, "HOOK_MODULES", ("shahid.hooks.seam_absent", "seam_absent_top"))
    assert RH.hooks() == ()
    monkeypatch.setattr(RH, "HOOK_MODULES", ("shahid.hooks.seam_absent", "seam_dep_missing"))
    with pytest.raises(ModuleNotFoundError, match="seam_no_such_dependency"):
        RH.hooks()
    monkeypatch.setattr(RH, "HOOK_MODULES", ("seam_bad_name",))
    with pytest.raises(ImportError, match="seam_no_such_name"):
        RH.hooks()


def test_registry_rejects_a_malformed_hook(monkeypatch):
    for hook, err in (({"recrod": print}, "unknown HOOK keys"), ({"kinds": ("verdict",)}, "reserved"),
                      ({"kinds": ("meter_health",)}, "reserved"), ({"lanes": ("OUTAGE",)}, "lanes")):
        install(monkeypatch, hook)
        with pytest.raises(ValueError, match=err):
            RH.hooks()


# (c) guards --------------------------------------------------------------------------------------------------------
BASE = {"rule": "R1", "action": "x", "handled_by": "HUMAN", "policy_version": "v1.2", "profile": "v1_2m",
        "queue": "outage", "urgency": "immediate", "recheck": None}
COMMS = {"rule": "R3-confident-comms-provisional", "action": "x", "handled_by": "AUTOMATED", "policy_version": "v1.2",
         "profile": "v1_2m", "queue": "provisional", "urgency": "provisional", "recheck": {"kind": "backlog"}}


def test_reroute_never_replaces_integrity_guard_withheld_or_recheck_routes(monkeypatch):
    install(monkeypatch, {"route": lambda rec, route: RH.load_runtime_route("P-planned-work")})
    for rid in ("A1-integrity", "G1-fits-neither", "U-witness-unsupported", "U-upstream"):
        r = {**BASE, "rule": rid, "verdict_withheld": rid.startswith("U-")}
        assert RH.reroute({}, r) is r
    assert RH.reroute({}, COMMS) is COMMS  # I5: a communication verdict keeps its re-check and its escalation
    comms = {"cause": "COMMS_FAILURE"}  # I5: every route of a communication verdict stays (second review)
    watch = {**COMMS, "rule": "W-watch", "handled_by": "WATCH", "recheck": {"kind": "watch"}}
    assert RH.reroute(comms, watch) is watch
    r4 = {**BASE, "rule": "R4-comms-other", "queue": "comms"}
    assert RH.reroute(comms, r4) is r4
    owatch = {**BASE, "rule": "W-outage-watch", "handled_by": "WATCH", "recheck": {"kind": "watch_outage"}}
    assert RH.reroute({"cause": "OUTAGE"}, owatch)["rule"] == "P-planned-work"  # an outage watch may go to a person
    new = RH.reroute({}, {**BASE, "reason": "large outage"})
    assert new["rule"] == "P-planned-work" and new["replaces"] == "R1" and new["recheck"] is None
    assert new["reason"] is None and "verdict_withheld" not in new
    assert new["policy_version"] == "v1.2" and new["handled_by"] == "HUMAN" and new["queue"] == "planned"


def test_a_hook_editing_its_arguments_in_place_changes_nothing(monkeypatch):
    def rec_hook(rec, g, ctx):
        rec["cause"] = "OUTAGE"
        g["meters"].append("x")

    def route_hook(rec, route):
        route["handled_by"] = "AUTOMATED"
        route["action"] = "Send a crew now"

    def explain_hook(rec, route, text):
        rec["cause"] = "OUTAGE"
        route["rule"] = "X"

    install(monkeypatch, {"record": rec_hook, "route": route_hook, "explain": explain_hook})
    rec, g, r = {"cause": "COMMS_FAILURE"}, {"meters": ["m1"]}, dict(BASE)
    assert RH.record(rec, g, TRIGGER) == {"cause": "COMMS_FAILURE"} and g == {"meters": ["m1"]}
    assert RH.reroute({"cause": "OUTAGE"}, r) == BASE and r == BASE  # an outage route: the hook does run
    assert RH.reroute(rec, r) == BASE and r == BASE
    assert RH.explain(rec, r, "t") == "t" and rec == {"cause": "COMMS_FAILURE"} and r == BASE


def test_a_day_hook_cannot_write_the_readings(monkeypatch):
    import numpy as np

    def day(E, A, T, meters, inputs, day0, ctx):
        E[0, 0] = -1.0

    install(monkeypatch, {"day": day, "kinds": ("test_flag",)})
    E = np.ones((2, 2))
    with pytest.raises(ValueError, match="read-only"):
        RH.day_flags(E, None, np.ones(2), ["a", "b"], {}, 1, TRIGGER)
    assert (E == 1).all()


def test_a_day_hook_that_sets_the_flag_back_writes_only_its_copy(monkeypatch):
    import numpy as np

    def day(E, A, T, meters, inputs, day0, ctx):
        E.flags.writeable = True
        E[0, 0] = -1.0
        if E.base is not None:
            E.base[0, 0] = -1.0

    install(monkeypatch, {"day": day, "kinds": ("test_flag",)})
    E = np.ones((2, 2))
    RH.day_flags(E, None, np.ones(2), ["a", "b"], {}, 1, TRIGGER)
    assert (E == 1).all()


@pytest.mark.parametrize("bad, err", [
    ({"handled_by": "AUTOMATED"}, "HUMAN"), ({"handled_by": "WATCH"}, "HUMAN"),
    ({"action": "Dispatch a crew to the feeder"}, "dispatch"), ({"note": "auto-DISPATCH"}, "dispatch"),
    ({"queue": "nowhere"}, "queue"), ({"action": None}, "action"),
    ({"action": "Disconnect the customer"}, "disconnect"), ({"action": "Cut off the supply"}, "cut off"),
    ({"crew": True}, "unknown keys"), ({"auto_close": True}, "auto_close"), ({"close_after_h": 8}, "unknown keys"),
    ({"urgency": "now"}, "urgency"), ({"urgency": None}, "urgency"), ({"reason": 3}, "reason"),
    ({"queue": "provisional"}, "queue"), ({"queue": "comms"}, "queue"), ({"urgency": "provisional"}, "urgency"),
])
def test_reroute_refuses_a_hook_route_a_person_does_not_handle(monkeypatch, bad, err):
    install(monkeypatch, {"route": lambda rec, route: {**RH.load_runtime_route("P-planned-work"), **bad}})
    with pytest.raises(ValueError, match=err):
        RH.reroute({}, BASE)


def test_runtime_route_is_inform_only_and_validates_against_the_schema(monkeypatch):
    r = RH.load_runtime_route("P-planned-work")
    assert r["handled_by"] == "HUMAN" and r["urgency"] == "deferred" and r["queue"] == "planned"
    schema = json.loads((ROOT / "schemas" / "verdict.schema.json").read_text(encoding="utf8"))
    v = Draft202012Validator({"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": "#/$defs/route"})
    install(monkeypatch, {"route": lambda rec, route: r})
    stored = json.loads((ROOT / "results" / "demo" / "feeder_outage.json").read_text(encoding="utf8"))
    for g in stored["groups"]:
        v.validate(RH.reroute(g["record"], g["escalation"]))
    with pytest.raises(KeyError):
        RH.load_runtime_route("P-no-such-rule")


TRIGGER = {"runtime": {"x": 1}}


@pytest.mark.parametrize("flag, err", [
    ({"kind": "other_flag", "meters": [], "text": "t"}, "declares"),
    ({"meters": [], "text": "t"}, "declares"),
    ({"kind": "test_flag", "meters": [], "text": "t", "cause": "OUTAGE"}, "never a verdict"),
    ({"kind": "test_flag", "meters": [], "text": "t", "verdict": "OUTAGE"}, "never a verdict"),
    ({"kind": "test_flag", "meters": [], "text": "t", "route": {}}, "never a verdict"),
    ({"kind": "test_flag", "text": "t"}, "meters"),
])
def test_day_flag_is_never_a_verdict(monkeypatch, flag, err):
    install(monkeypatch, {"day": lambda *a: [flag], "kinds": ("test_flag",)})
    with pytest.raises(ValueError, match=err):
        RH.day_flags(None, None, None, [], {}, 0, TRIGGER)


def test_record_hook_may_add_but_never_change_a_key(monkeypatch):
    install(monkeypatch, {"record": lambda rec, g, ctx: {**rec, "cause": "OUTAGE"}})
    rec = {"cause": "COMMS_FAILURE"}
    assert RH.record(rec, {}, None) is rec  # no trigger: the hook is not called
    with pytest.raises(ValueError, match="never change"):
        RH.record(rec, {}, TRIGGER)
    install(monkeypatch, {"record": lambda rec, g, ctx: {"x": 1}})
    with pytest.raises(ValueError, match="never change or drop"):
        RH.record(rec, {}, TRIGGER)


def test_outbox_under_results_or_the_day_folder_is_refused(tmp_path, monkeypatch):
    out = tmp_path / "day"
    for bad in (ROOT / "results", ROOT / "results" / "demo" / "outbox", out, out / "outbox"):
        with pytest.raises(ValueError, match="refused"):
            RH.context({}, 0, out, outbox=bad)
    monkeypatch.setenv("SHAHID_OUTBOX", str(ROOT / "results" / "x"))
    with pytest.raises(ValueError, match="refused"):
        RH.context({}, 0, out)
    monkeypatch.setenv("SHAHID_OUTBOX", str(tmp_path / "ob"))
    ctx = RH.context({"runtime": {"a": 1}}, 0, out)
    assert ctx["outbox"] == (tmp_path / "ob").resolve() and ctx["runtime"] == {"a": 1} and RH.triggered(ctx)
    monkeypatch.delenv("SHAHID_OUTBOX")
    assert not RH.triggered(RH.context({}, 0, out))
    assert not RH.triggered(RH.context({}, 0, out, outbox=tmp_path / "ob2"))  # an outbox alone: sink only


# (d) a fake hook end to end ----------------------------------------------------------------------------------------
FLAG = {"kind": "test_flag", "meters": ["m010"], "text": "Test flag (SIMULATED): a person reads it.", "at_interval": 0}


def fake_hook(sinks):
    def record(rec, g, ctx):
        pw = set((ctx["runtime"] or {}).get("planned_work", {}).get("meters", []))
        return {**rec, "planned_work": sorted(pw & set(g["meters"]))} if pw & set(g["meters"]) else None

    return {"record": record,
            "route": lambda rec, route: RH.load_runtime_route("P-planned-work") if rec.get("planned_work") else None,
            "explain": lambda rec, route, text: (text + " " + route["action"]) if route["rule"] == "P-planned-work" else None,
            "day": lambda E, A, T, meters, inputs, day0, ctx: [dict(FLAG)],
            "sink": lambda *a: sinks.append(a),
            "kinds": ("test_flag",), "lanes": ("PLANNED", "FLAGS")}


def test_fake_hook_without_a_trigger_changes_nothing(written, tmp_path, monkeypatch, cached):
    _, paths = written
    sinks = []
    install(monkeypatch, fake_hook(sinks))
    p = _write("feeder_outage", tmp_path)
    a, b = json.loads(paths["feeder_outage"].read_text(encoding="utf8")), json.loads(p.read_text(encoding="utf8"))
    a["stamp"].pop("date"), b["stamp"].pop("date")
    assert a == b and not sinks
    log = "feeder_outage_log.jsonl"
    assert (tmp_path / log).read_bytes() == paths["feeder_outage"].with_name(log).read_bytes()


def test_fake_hook_flows_from_the_log_into_the_console(tmp_path, monkeypatch, cached):
    stored = json.loads((ROOT / "results" / "demo" / "feeder_outage.json").read_text(encoding="utf8"))
    target = next(g for g in stored["groups"] if g["escalation"]["recheck"] and not RH.protected(g["escalation"], g["record"]))
    sinks = []
    install(monkeypatch, fake_hook(sinks))
    day, ob = tmp_path / "day", tmp_path / "outbox"
    p = _write("feeder_outage", day, outbox=ob, runtime={"planned_work": {"meters": target["meters"]}})
    doc = json.loads(p.read_text(encoding="utf8"))
    lp = day / "feeder_outage_log.jsonl"
    assert explain.verify_log(lp) == (True, None)
    assert doc["runtime_flags"] == [FLAG]
    entries = _entries(lp)
    verdicts = [e for e in entries if "kind" not in e]
    assert [e["kind"] for e in entries if e.get("kind") == "test_flag"] == ["test_flag"]
    assert len(verdicts) == len(doc["groups"])
    planned = [i for i, g in enumerate(doc["groups"]) if g["escalation"]["rule"] == "P-planned-work"]
    assert planned and all(doc["groups"][i]["record"]["planned_work"] for i in planned)
    assert [s[0] for s in sinks].count("verdict") == len(doc["groups"]) and all(s[5]["outbox"] == ob.resolve() for s in sinks)
    assert all(s[4] in {e["hash"] for e in entries} for s in sinks)

    monkeypatch.setattr(state, "DEMO", day)
    scn = state.load("feeder_outage")
    assert scn["log_check"][0], scn["log_check"]
    assert [e["kind"] for e in scn["hook_log"]["test_flag"]] == ["test_flag"]
    for g, e in zip(scn["groups"], verdicts):
        assert g["route"] == g["v1_escalation"] == e["escalation"], g["index"]
        assert state.explanation(g) == g["explanation"] == e["explanation"], g["index"]
    q = state.queues(scn, state.INTERVALS - 1, [])
    assert sorted(g["index"] for g in q["PLANNED"]) == planned
    assert [(f["kind"], f["meters"], f["text"]) for f in q["FLAGS"]] == [(FLAG["kind"], FLAG["meters"], FLAG["text"])]
    assert q["FLAGS"][0]["hash"] == scn["hook_log"]["test_flag"][0]["hash"]
    from panels import queues as qp  # the console lane rows build without a KeyError
    from theme import ICONS, TABS
    assert all(k in TABS and k in ICONS for k in state.OPTIONAL_LANES)
    assert len(qp.rows(q["PLANNED"], state.INTERVALS - 1, scn)) == len(planned)
    report = state.shift_report("feeder_outage", scn, state.INTERVALS - 1, [])
    assert "- PLANNED:" in report and "- FLAGS:" in report


def test_stored_day_shows_no_optional_lane():
    scn = state.load("feeder_outage")
    q = state.queues(scn, state.INTERVALS - 1, [])
    assert scn["hook_log"] == {} and not q["PLANNED"] and not q["FLAGS"]
    assert "- PLANNED:" not in state.shift_report("feeder_outage", scn, state.INTERVALS - 1, [])


def test_a_day_is_stamped_with_the_runtime_its_hooks_ran_with():
    """context() lets a runtime argument override cfg['runtime']; the stamp records the one the hooks used."""
    assert demo_day.stamp_cfg({"a": 1}, None) == {"a": 1}
    assert demo_day.stamp_cfg({"a": 1}, {"x": 1}) == {"a": 1, "runtime": {"x": 1}}
    assert demo_day.stamp_cfg({"a": 1, "runtime": {"x": 1}}, {"y": 2})["runtime"] == {"y": 2}
    cfg = {"a": 1}
    assert demo_day.stamp_cfg(cfg, None) is cfg  # no runtime: the stored days' stamps are unchanged
    assert demo_day.stamp_cfg({"a": 1, "runtime": {"x": 1}}, None)["runtime"] is None  # {} switched it off
    c = RH.context({"runtime": {"x": 1}}, 0, None, runtime={})
    assert c["runtime"] is None and demo_day.stamp_cfg({"runtime": {"x": 1}}, c["runtime"])["runtime"] is None


def test_hooks_get_copies_of_inputs_and_ctx(monkeypatch):
    """A day, record or sink hook editing inputs or ctx in place changes neither (second review of REVIEW2)."""
    import numpy as np

    def day(E, A, T, meters, inputs, day0, ctx):
        inputs["readings"].append(-1)
        ctx["runtime"]["x"] = 2

    def rec_hook(rec, g, ctx):
        ctx["runtime"]["y"] = 3

    install(monkeypatch, {"day": day, "record": rec_hook, "kinds": ("test_flag",)})
    inputs, ctx = {"readings": [1]}, {"runtime": {"x": 1}}
    RH.day_flags(np.ones((2, 2)), np.zeros((2, 2)), np.ones(2), ["a", "b"], inputs, 1, ctx)
    RH.record({}, {}, ctx)
    assert inputs == {"readings": [1]} and ctx == {"runtime": {"x": 1}}
