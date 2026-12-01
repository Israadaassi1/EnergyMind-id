"""T28 METER-HEALTH: the weekly meter-health review reaches the policy, the chained log and the console. SIMULATED.
Fast: no simulation. Findings are built with the protocol 12 monitor (configs/p12_monitor.yaml), never by hand."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

from shahid import demo_day, explain
from shahid import p12_meter_health as p12

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ui"))
import state  # noqa: E402

MCFG = yaml.safe_load(open(ROOT / "configs" / "p12_monitor.yaml", encoding="utf8"))
SRC = "feeder_outage"
AT = "2016-06-09 00:00:00"


def finding(meter, kind):
    """One finding record of a given kind, routed and explained by p12.week_findings."""
    ids, z = [meter], np.zeros(1)
    t = lambda b: np.array([b])  # noqa: E731
    th = {"theta1": 5.0, "theta2": 7.6}
    flags = dict(m1=t(kind in ("M_HIGH", "M_LOW")), m2=t(False), r1=t(kind == "R1_REPLAY"), r2=t(kind == "R2_FROZEN"))
    return p12.week_findings(2, ids, z + {"M_HIGH": -1.0, "M_LOW": 1.0}.get(kind, 0.0), flags["m1"], flags["m2"], np.zeros(1),
                             np.zeros(1), flags["r1"], flags["r2"], th, MCFG)[0]


@pytest.fixture
def day(tmp_path, monkeypatch):
    """A copy of one stored scenario in tmp_path; the console reads it through state.DEMO."""
    for ext in (".json", "_log.jsonl", "_log.jsonl.anchor"):
        shutil.copy(ROOT / "results" / "demo" / f"{SRC}{ext}", tmp_path / f"{SRC}{ext}")
    monkeypatch.setattr(state, "DEMO", tmp_path)
    return tmp_path / f"{SRC}_log.jsonl"


def chain(log, *fs):
    for f in fs:
        explain.append_entry(log, demo_day.health_entry(f, AT))


def test_meter_health_finding_reaches_policy_log_and_console(day):
    base = state.load(SRC)
    g0 = base["groups"][7]  # a stored silent group with a decided verdict
    assert g0["route"]["rule"] != "A1-integrity" and not base["meter_health_log"]
    m = g0["meters"][0]
    chain(day, finding(m, "R1_REPLAY"))
    s = state.load(SRC)
    assert s["log_check"][0], s["log_check"]
    assert [e["kind"] for e in s["meter_health_log"]] == ["meter_health"] and s["meter_health_log"][0]["class"] == "H5"
    marked = [g for g in s["groups"] if m in g["meters"]]
    assert marked and all(g["route"]["rule"] == "A1-integrity" and g["route"]["handled_by"] == "HUMAN" for g in marked)
    end = state.INTERVALS - 1
    items = state.queues(s, end, [])["METER_HEALTH"]
    assert len(items) == 1 and items[0]["meter"] == m and items[0]["status"] == "investigator only"
    assert items[0]["text"] == finding(m, "R1_REPLAY")["explanation"]  # template from configs/p12_monitor.yaml (I6)
    assert len(state.queues(s, 0, [])["METER_HEALTH"]) == 1  # the review of the previous week is there from 00:00


def test_h4_finding_never_acts_on_a_customer(day):
    before = state.load(SRC)
    routes = [g["route"] for g in before["groups"]]
    m = before["groups"][7]["meters"][0]
    chain(day, finding(m, "M_HIGH"), finding(m, "M_LOW"))
    s = state.load(SRC)
    assert [g["route"] for g in s["groups"]] == routes  # neither H4 nor H4_OR_H5 sets the integrity flag
    h4, mixed = state.queues(s, state.INTERVALS - 1, [])["METER_HEALTH"]
    assert "maintenance ticket proposed" in h4["status"] and "nothing automatic" in mixed["status"]
    assert not list(day.parent.glob("**/outbox*")) and "disconnect" not in h4["text"].lower()
    assert set(MCFG["allowed_automatic"]) == {"annotate_low_trust", "open_maintenance_ticket"}


@pytest.mark.parametrize("log", sorted((ROOT / "results" / "demo").glob("*_log.jsonl")), ids=lambda p: p.name)
def test_meter_health_log_verifies(log):
    es = [json.loads(x) for x in log.read_text(encoding="utf8").splitlines() if x]
    assert explain.verify_log(log) == (True, None)
    for e in (e for e in es if e.get("kind") == "meter_health"):
        assert e["explanation"].startswith(f"Meter {e['meter']}, week {e['week']}")
        assert e["route"]["class"] == e["class"] and (e["class"] == "H4" or e["route"]["automatic"] == [])


def test_replay_findings_runs_r1_and_r2_on_delivered_readings():
    rng = np.random.default_rng(0)
    E = rng.uniform(0.2, 1.0, (15 * 96, 3))
    E[14 * 96:, 0] = E[13 * 96:14 * 96, 0]  # meter 0: the last day repeats the day before
    E[14 * 96 + 10:14 * 96 + 30, 1] = 0.5  # meter 1: 20 equal readings in a row
    fs = p12.replay_findings(E, ["a", "b", "c"], MCFG, 2)
    assert {(f["meter"], f["rule"], f["kind"]) for f in fs} == {("a", "R1", "R1_REPLAY"), ("b", "R2", "R2_FROZEN")}
    assert all(np.isnan(f["thr"]) for f in fs if f["rule"] in ("R1", "R2"))


def test_h5_mark_routes_the_same_in_log_and_console(day):
    m = state.load(SRC)["groups"][7]["meters"][0]
    f = finding(m, "R1_REPLAY")
    chain(day, f)
    s = state.load(SRC)
    marked = demo_day.integrity_marked([f])
    assert marked == {m}
    for g in s["groups"]:
        logged = explain.policy_route(demo_day.mark_integrity(g["record"], marked, g["meters"]))  # what replay logs
        assert g["route"] == logged, g["index"]
        assert (g["route"]["rule"] == "A1-integrity") == (m in g["meters"])
    assert state.queues(s, 0, [])["METER_HEALTH"][0]["meter"] == m
