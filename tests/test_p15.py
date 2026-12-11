"""Protocol 15 (T33): readability rule worked by hand, faithfulness catches a planted number, determinism.
Synthetic logs only: the committed logs are measured once by the orchestrator after the T29 merge."""
import json

import pandas as pd
import pytest

from shahid import detect, explain
from shahid import p15_explain_quality as q
from shahid.verify_repro import strip


@pytest.mark.parametrize("word, n", [("the", 1), ("table", 2), ("whole", 1), ("evidence", 3), ("energy", 3),
                                     ("communication", 5), ("customers", 3), ("they", 1), ("only", 2),
                                     ("used", 2), ("kWh", 1), ("0.23", 1), ("03:15", 1), (">0.999", 1), ("m026", 1)])
def test_syllable_rule(word, n):
    assert q.syllables(word) == n


def test_flesch_worked_by_hand():
    # 6 words, 6 syllables, 1 sentence: 206.835 - 1.015 * 6 - 84.6 * 1 = 116.145
    fre, w, s, y = q.flesch("The cat sat on the mat.")
    assert (w, s, y) == (6, 1, 6) and fre == pytest.approx(116.145)
    # Power 2, was 1, lost 1, at 1, 03:15 1 | The 1, meters 2, used 2, 0.23 1, kWh 1: 10 words, 13 syllables,
    # 2 sentences (no break inside 0.23): 206.835 - 1.015 * 5 - 84.6 * 1.3 = 91.78
    fre, w, s, y = q.flesch("Power was lost at 03:15. The meters used 0.23 kWh.")
    assert (w, s, y) == (10, 2, 13) and fre == pytest.approx(91.78)
    assert q.flesch("—") == (None, 0, 0, 0)


def _row(R, M, sd_O, sd_C, n=36):
    verdict, p, reason = detect.score({"R": R, "M": M, "sd_O": sd_O, "sd_C": sd_C}, "bayes", explain.detector_p())
    return {"onset": pd.Timestamp("2016-06-09 06:00"), "decided_at": pd.Timestamp("2016-06-09 06:30"),
            "latency_intervals": 2, "method": "bayes", "n_meters": n, "meters": [f"m{i:03d}" for i in range(n)],
            "n_intervals": 2, "R": R, "M": M, "visible_share": R / M, "sd_O": sd_O, "sd_C": sd_C, "gap0": 0.02,
            "verdict": verdict, "p_comms": p, "abstain_reason": reason}


EVIDENCE = [(0.03, 2.31, 0.131, 0.743), (3.93, 4.32, 0.16, 0.68), (0.973, 4.505, 1.376, 1.962, 8), (-5.0, 4.65, 0.131, 1.219)]
RECHECK = {"kind": "recheck", "group": 1, "onset": "2016-06-09 02:15:00", "state": "closed", "rule": "W-closed",
           "at": "2016-06-09 03:30:00",
           "result": {"at": "2016-06-09 03:30:00", "delivered": 1, "n": 1, "outcome": "watch_resolved_comms",
                      "rule": "W-closed", "state": "closed"}}


def _health():
    """Meter-health entries through the real path: p12_meter_health.week_findings (as replay_findings calls it, R1 and
    R2 only, thresholds unused) wrapped by demo_day.health_entry."""
    import numpy as np
    import yaml
    from shahid import demo_day, p12_meter_health
    mcfg = yaml.safe_load(open("configs/p12_monitor.yaml", encoding="utf8"))
    z, no = np.zeros(2), np.zeros(2, bool)
    fs = p12_meter_health.week_findings(1, ["m044", "m045"], z, no, no, z, z, np.array([True, False]),
                                        np.array([False, True]), {"theta1": float("nan"), "theta2": float("nan")}, mcfg)
    return [demo_day.health_entry(f, "2016-06-09 00:00:00") for f in fs]


def _entries(plant=None):
    out = []
    for ev in EVIDENCE:
        rec = explain.routed_record(_row(*ev), "test")
        route = explain.policy_route(rec)
        out.append({"record": rec, "explanation": explain.explain_policy(rec, route), "escalation": route})
    rec = {**explain.routed_record(_row(*EVIDENCE[1]), "test"),
           "witness": {"status": "frozen", "reason": "the transformer meter repeated one value for 8 intervals"}}
    route = explain.policy_route(rec)
    out.append({"record": rec, "explanation": explain.explain_policy(rec, route), "escalation": route})
    out.append({**RECHECK, "explanation": explain.explain_recheck({}, RECHECK["result"])})
    out += _health()
    if plant is not None:
        out[plant[0]] = {**out[plant[0]], "explanation": out[plant[0]]["explanation"] + plant[1]}
    return out


def _log(path, entries):
    for e in entries:
        explain.append_entry(path, e)
    return path


def test_synthetic_log_is_faithful_and_withheld_stays_withheld(tmp_path, monkeypatch):
    monkeypatch.chdir(q.explain.ROOT)
    doc = q.main([_log(tmp_path / "x_log.jsonl", _entries())], tmp_path / "out.json")
    a = doc["all"]
    assert a["counts"] == {"overall": 8, "verdict": 5, "recheck": 1, "meter_health": 2}
    assert a["faithfulness"]["passed"] and a["faithfulness"]["overall"]["share"] == 1
    assert a["withheld_compliance"]["n"] == 1 and a["withheld_compliance"]["passed"]
    rows = doc["entries"]
    assert rows[4]["withheld"] and rows[4]["rule"] == "U-witness-unsupported" and rows[4]["cf"] is None
    cd = a["counterfactual_decided"]  # the withheld verdict is not in the denominator
    assert cd["any"]["n"] == sum(r["kind"] == "verdict" and not r["withheld"] and r["cause"] in q.DECIDED for r in rows)
    assert {r["cf"] for r in rows[:4] if r["cause"] in q.DECIDED} <= set(q.CF)
    assert rows[2]["cause"] == "UNCERTAIN" and a["counterfactual_uncertain"]["any"]["n"] == 1
    cov = a["coverage"]
    assert cov["route_rules"]["n"] == len(q.REGISTERED_RULES) == 22 and cov["finding_kinds"]["n"] == 4
    assert "W-closed" not in cov["route_rules"]["never_fired"]
    assert cov["finding_kinds"]["never_fired"] == ["M_HIGH", "M_LOW"]  # R1 and R2 fired, both faithful
    assert [r["rule"] for r in rows if r["kind"] == "meter_health"] == ["R1_REPLAY", "R2_FROZEN"]
    assert cov["pooled_reachable_v1_2m"]["n"] == 23 and cov["added_after_registration"] == []


@pytest.mark.parametrize("i", [0, 3, 4, 5, 6, 7])
def test_a_planted_unfaithful_number_is_caught(tmp_path, monkeypatch, i):
    monkeypatch.chdir(q.explain.ROOT)
    doc = q.main([_log(tmp_path / "x_log.jsonl", _entries((i, " About 7.77 kWh more.")))], tmp_path / "out.json")
    f = doc["all"]["faithfulness"]
    assert not f["passed"] and f["overall"]["k"] == 7
    assert f["unfaithful"] == [{"file": (tmp_path / "x_log.jsonl").as_posix(), "seq": i,
                                "kind": doc["entries"][i]["kind"], "untraced": ["7.77"]}]


def test_withheld_leak_is_reported(tmp_path, monkeypatch):
    monkeypatch.chdir(q.explain.ROOT)
    doc = q.main([_log(tmp_path / "x_log.jsonl", _entries((4, " These customers most likely lost power.")))],
                 tmp_path / "out.json")
    w = doc["all"]["withheld_compliance"]
    assert w["passed"] is False and w["leaks"][0]["strings"] == ["most likely lost power"]


def test_constructed_day_is_left_out_of_replays_only(tmp_path, monkeypatch):
    monkeypatch.chdir(q.explain.ROOT)
    a = _log(tmp_path / "a_log.jsonl", _entries()[:2])
    b = _log(tmp_path / "all_paths_log.jsonl", _entries()[4:])
    doc = q.main([b, a], tmp_path / "out.json")
    assert [lg["path"] for lg in doc["logs"]] == [a.as_posix(), b.as_posix()]  # sorted
    assert doc["all"]["counts"]["overall"] == 6 and doc["replays_only"]["counts"]["overall"] == 2


def test_broken_chain_stops_the_run(tmp_path, monkeypatch):
    monkeypatch.chdir(q.explain.ROOT)
    p = _log(tmp_path / "x_log.jsonl", _entries()[4:])
    lines = p.read_text(encoding="utf8").splitlines()
    e = json.loads(lines[0])
    e["explanation"] = "edited"
    p.write_text("\n".join([json.dumps(e, sort_keys=True)] + lines[1:]) + "\n", encoding="utf8")
    with pytest.raises(SystemExit):
        q.main([p], tmp_path / "out.json")
    assert not (tmp_path / "out.json").exists()


def test_deterministic(tmp_path, monkeypatch):
    monkeypatch.chdir(q.explain.ROOT)
    p = _log(tmp_path / "x_log.jsonl", _entries())
    q.main([p], tmp_path / "a.json")
    q.main([p], tmp_path / "b.json")
    a, b = (json.loads((tmp_path / n).read_text()) for n in ("a.json", "b.json"))
    assert strip(a) == strip(b) and a["label"] == "SIMULATED" and "not a usefulness or trust measure" in a["note"].lower()


def test_absent_counterfactual_gets_its_reason(tmp_path, monkeypatch):
    monkeypatch.chdir(q.explain.ROOT)
    rec = explain.verdict_record(_row(*EVIDENCE[1]), "test")  # rounded record only: no unrounded evidence
    route = explain.policy_route(rec)
    e = {"record": rec, "explanation": explain.explain_policy(rec, route), "escalation": route}
    doc = q.main([_log(tmp_path / "x_log.jsonl", [e])], tmp_path / "out.json")
    cd = doc["all"]["counterfactual_decided"]
    assert cd["any"] == {"n": 1, "k": 0, "share": 0.0} and cd["absent_by_reason"] == {"no unrounded evidence": 1}
    assert doc["all"]["faithfulness"]["passed"]


def test_a_rule_added_after_registration_is_named(tmp_path, monkeypatch):
    monkeypatch.chdir(q.explain.ROOT)
    rules, findings = q.coverage_items()
    assert tuple(rules) == q.REGISTERED_RULES and tuple(findings) == q.REGISTERED_FINDINGS  # configs as registered
    monkeypatch.setattr(q, "coverage_items", lambda: (rules[:8] + ["X-new"] + rules[8:], findings))
    doc = q.main([_log(tmp_path / "x_log.jsonl", _entries()[:1])], tmp_path / "out.json")
    cov = doc["all"]["coverage"]
    assert cov["added_after_registration"] == ["X-new"] and cov["route_rules"]["n"] == 23


def test_default_population_is_the_registered_one():
    """Protocol 15, section 1: the logs committed at the merge named after T29, as stamped in the result; a day added
    later (SURGEDAY) does not enter it."""
    doc = json.loads((q.explain.ROOT / "results" / "p15" / "explain_quality.json").read_text(encoding="utf8"))
    assert sorted(q.default_logs()) == sorted(lg["path"] for lg in doc["logs"])
    assert not any("surge_or_bad_reading" in p for p in q.default_logs())
