"""Explanations only contain numbers from the verdict record; the decision log is tamper-evident."""
import json
import re

import numpy as np
import pandas as pd
import pytest

from shahid import explain

NUM = re.compile(r"-?\d+(?:\.\d+)?")
ROWS = [
    {"onset": pd.Timestamp("2016-06-23 10:00"), "decided_at": pd.Timestamp("2016-06-23 10:30"),
     "latency_intervals": 2, "method": "bayes", "n_meters": 7, "meters": ["m004", "m060"],
     "n_intervals": 2, "R": 0.0312, "M": 2.3061, "visible_share": 0.0135, "sd_O": 0.1311,
     "sd_C": 0.7432, "gap0": 0.0161, "verdict": "OUTAGE", "p_comms": 0.0021,
     "abstain_reason": ""},
    {"onset": pd.Timestamp("2016-03-01 03:15"), "decided_at": pd.Timestamp("2016-03-01 04:15"),
     "latency_intervals": 6, "method": "bayes", "n_meters": 1, "meters": ["m011"],
     "n_intervals": 6, "R": 0.05, "M": 0.12, "visible_share": 0.4167, "sd_O": 0.05,
     "sd_C": 0.09, "gap0": 0.002, "verdict": "UNCERTAIN", "p_comms": None,
     "abstain_reason": "expected energy of silent group too small for the balance"},
    {"onset": pd.Timestamp("2016-06-23 18:00"), "decided_at": pd.Timestamp("2016-06-23 18:30"),
     "latency_intervals": 2, "method": "bayes", "n_meters": 34, "meters": ["m001", "m003"],
     "n_intervals": 2, "R": 3.93, "M": 4.32, "visible_share": 0.91, "sd_O": 0.16,
     "sd_C": 0.68, "gap0": 0.017, "verdict": "COMMS_FAILURE", "p_comms": 0.99997,
     "abstain_reason": ""},
]
BOUNDS = {">0.999": "0.999", "<0.001": "0.001"}  # display bounds of explain.shown_p, not record values


@pytest.mark.parametrize("row", ROWS)
def test_every_number_in_explanation_comes_from_record(row):
    rec = explain.verdict_record(row, "test")
    text = explain.explain(rec)
    allowed = set(NUM.findall(json.dumps(rec))) | {v for k, v in BOUNDS.items() if k in text}
    for n in NUM.findall(text):
        assert n in allowed, f"{n} not in record"


def test_a_rounded_certain_probability_is_never_shown_as_certain():
    rec = explain.verdict_record(ROWS[2], "test")
    assert rec["probability"] == 1.0  # the record keeps the rounded number
    text = explain.explain(rec)
    assert "Confidence in this cause: >0.999." in text and "cause: 1.0" not in text


@pytest.mark.parametrize("x, shown", [
    (1.0, ">0.999"), (0.9995, ">0.999"), (0.9994, "0.999"), (0.5, "0.500"), (0.0006, "0.001"),
    (0.0005, "<0.001"), (0.0, "<0.001"), (None, "—"), (float("nan"), "—"), (np.float32("nan"), "—"),
    (1.2, "—"), (-0.3, "—"),
])
def test_shown_p_ends_and_bad_values(x, shown):
    assert explain.shown_p(x) == shown


def test_escalation_and_log(tmp_path):
    table = explain.load_escalation()
    log = tmp_path / "decisions.jsonl"
    for row in ROWS:
        rec = explain.verdict_record(row, "test")
        explain.append_log(log, rec, explain.explain(rec), explain.escalate(rec, table))
    assert explain.verify_log(log) == (True, None)
    assert explain.escalate(explain.verdict_record(ROWS[1], "t"), table)["handled_by"] == "HUMAN"
    lines = log.read_text(encoding="utf8").splitlines()
    e = json.loads(lines[0])
    e["record"]["cause"] = "COMMS_FAILURE"  # tamper with the first entry
    log.write_text("\n".join([json.dumps(e, sort_keys=True)] + lines[1:]) + "\n", encoding="utf8")
    assert explain.verify_log(log) == (False, 0)


# ---- hash-chain hardening (finding 3): seq, log_id, NaN, lock, total verifier, head anchor --------------------
def _write_log(path, n=3):
    table = explain.load_escalation()
    for row in (ROWS * 3)[:n]:
        rec = explain.verdict_record(row, "test")
        explain.append_log(path, rec, explain.explain(rec), explain.escalate(rec, table))


def test_entries_carry_seq_and_a_fixed_log_id(tmp_path):
    p = tmp_path / "d.jsonl"
    _write_log(p, 3)
    es = [json.loads(x) for x in p.read_text(encoding="utf8").splitlines()]
    assert [e["seq"] for e in es] == [0, 1, 2] and len({e["log_id"] for e in es}) == 1
    assert explain.verify_log_ex(p) == (True, "anchored: count and head match the anchor", None)


def test_nan_fails_loudly_and_leaves_the_log_intact(tmp_path):
    p = tmp_path / "d.jsonl"
    _write_log(p, 2)
    before = p.read_bytes()
    with pytest.raises(ValueError):
        explain.append_log(p, {"x": float("nan")}, "t", {})
    assert p.read_bytes() == before and explain.verify_log(p) == (True, None)


def test_four_concurrent_appenders_keep_the_chain(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    p = tmp_path / "d.jsonl"
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda i: explain.append_entry(p, {"n": i}), range(40)))
    assert explain.verify_log_ex(p)[0] and len(p.read_text(encoding="utf8").splitlines()) == 40
    assert explain.read_anchor(p)["count"] == 40


@pytest.mark.parametrize("junk", [b"\xff\xfe\x00bad", b"\n", b"[1, 2]\n", b"{}\n", b'{"prev": 1, "hash": 2}\n',
                                  b"not json\n", b'{"prev": "0", "hash": "x"}'])
def test_verifier_is_total(tmp_path, junk):
    p = tmp_path / "d.jsonl"
    p.write_bytes(junk)
    ok, reason, line = explain.verify_log_ex(p)
    assert ok is False and isinstance(reason, str)
    assert explain.verify_log(p)[0] is False


def test_anchor_catches_truncation_deletion_and_rewrite(tmp_path):
    p = tmp_path / "d.jsonl"
    _write_log(p, 3)
    good = p.read_bytes()
    lines = good.splitlines(keepends=True)
    p.write_bytes(b"".join(lines[:2]))  # tail truncation: the chain alone cannot see it
    ok, reason, _ = explain.verify_log_ex(p)
    assert not ok and "truncated" in reason
    explain.anchor_path(p).rename(tmp_path / "keep")  # without the anchor it passes: honest about the limit
    assert explain.verify_log_ex(p)[0] and "no entry was edited in place" in explain.verify_log_ex(p)[1]
    (tmp_path / "keep").rename(explain.anchor_path(p))
    p.unlink()  # whole-log deletion
    ok, reason, _ = explain.verify_log_ex(p)
    assert not ok and "deleted" in reason
    q = tmp_path / "other.jsonl"  # a rewrite from genesis: valid chain, other content
    for i in range(3):
        explain.append_entry(q, {"n": i})
    p.write_bytes(q.read_bytes())
    ok, reason, _ = explain.verify_log_ex(p)
    assert not ok and "rewritten" in reason


def test_old_format_logs_still_verify_as_format_1(tmp_path):
    p = tmp_path / "old.jsonl"
    prev, lines = explain.GENESIS, []
    for i in range(3):  # the format of the Phase 1 logs: no seq, no log_id, no anchor
        e = {"record": {"i": i}, "explanation": "x", "escalation": {}, "prev": prev}
        e["hash"] = explain._hash(e)
        prev = e["hash"]
        lines.append(json.dumps(e, sort_keys=True))
    p.write_text("\n".join(lines) + "\n", encoding="utf8")
    ok, reason, line = explain.verify_log_ex(p)
    assert ok and reason.startswith("format 1, no anchor") and line is None
    explain.append_entry(p, {"record": {"i": 3}})  # appending to a format-1 log continues the chain
    assert explain.verify_log_ex(p)[0]


# ---- T30: evidence strength and the counterfactual (A2.1, A2.2, A2.4); stored demo records, no regeneration ----
from pathlib import Path  # noqa: E402

from shahid import detect, policy  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEMOS = sorted(p for p in (ROOT / "results" / "demo").glob("*.json") if not p.name.endswith("_eval.json"))
F30 = (-5.0, 4.65, 0.131, 1.219)  # the F30 case of tests/test_policy_props.py: called COMMS far below zero
SIDE = {"below": -1.0, "above": 1.0}


def _k():
    return explain._policy_cfg(explain.DEMO_PROFILE)["guard"]["k"]


def _verdict(x, M, sd_O, sd_C):
    return detect.score({"R": x, "M": M, "sd_O": sd_O, "sd_C": sd_C}, "bayes", explain.detector_p())[0]


def _stored():
    for f in DEMOS:
        for g in json.loads(f.read_text(encoding="utf8"))["groups"]:
            yield g["record"], explain.policy_route(g["record"])


def _raw(rec):
    return tuple(rec["evidence_raw"][k] for k in ("R", "M", "sd_O", "sd_C"))


def _row(R, M, sd_O, sd_C, n=36):
    verdict, p, reason = detect.score({"R": R, "M": M, "sd_O": sd_O, "sd_C": sd_C}, "bayes", explain.detector_p())
    return {"onset": pd.Timestamp("2016-06-09 06:00"), "decided_at": pd.Timestamp("2016-06-09 06:30"),
            "latency_intervals": 2, "method": "bayes", "n_meters": n, "meters": [f"m{i:03d}" for i in range(n)],
            "n_intervals": 2, "R": R, "M": M, "visible_share": R / M, "sd_O": sd_O, "sd_C": sd_C, "gap0": 0.02,
            "verdict": verdict, "p_comms": p, "abstain_reason": reason}


def _check_flips(ev, steps_by_side):
    """Each stated threshold, +/- 1e-6 kWh through detect.score, gives the two verdicts the text names; each guard
    edge is where policy.fits_neither turns true."""
    R, M, sO, sC = ev
    for side, steps in steps_by_side.items():
        s, before = SIDE[side], _verdict(R, M, sO, sC)
        for x, v in steps:
            if v == "GUARD":
                assert not policy.fits_neither(x, M, sO, sC, _k()) and policy.fits_neither(x + s * 1e-6, M, sO, sC, _k())
                assert _verdict(x, M, sO, sC) == before
                continue
            assert _verdict(x - s * 1e-6, M, sO, sC) == before and _verdict(x + s * 1e-6, M, sO, sC) == v, (side, x)
            before = v


@pytest.mark.parametrize("cause", ["OUTAGE", "COMMS_FAILURE", "UNCERTAIN"])
def test_counterfactual_threshold_flips_the_verdict(cause):
    n = 0
    for rec, route in _stored():
        cf = explain.counterfactual(rec, route)
        if rec["cause"] != cause or not cf.startswith("What would change the call"):
            continue
        f = explain.flips(*_raw(rec), _k())
        _check_flips(_raw(rec), f)
        for side, steps in f.items():
            for x, v in steps:
                if v != "GUARD":
                    assert f"{explain._WORD[v]} {explain._cond(x, side)}" in cf  # the text names this verdict and value
        n += 1
    assert n, f"no stored {cause} record with a counterfactual"


def test_every_number_in_the_counterfactual_comes_from_the_record_or_params():
    a = explain.detector_p()["abstain_band"]
    band = {str(explain._num(a, 3)), str(explain._num(1 - a, 3))}
    for rec, route in _stored():
        text = explain.explain_policy(rec, route)
        allowed = set(NUM.findall(json.dumps(rec) + json.dumps(route))) | band | set(BOUNDS.values())
        ev = explain._raw(rec)
        if ev is not None:
            s = detect.score(dict(zip(("R", "M", "sd_O", "sd_C"), ev)), "bayes", explain.detector_p())[1]
            assert explain.strength(rec) == s  # the frozen detector itself, not a copy of its formula
            allowed |= set(NUM.findall(explain.shown_p(s)))
            if explain.counterfactual(rec, route).startswith("What would change"):
                f = explain.flips(*ev, _k())
                _check_flips(ev, f)
                allowed |= {str(explain._num(abs(x))) for st in f.values() for x, v in st if v != "GUARD"}
        for n in NUM.findall(text):
            assert n in allowed, (n, text)


def test_counterfactual_in_a_g1_tail_defers_to_the_guard():
    rec = explain.routed_record(_row(*F30), "test")
    route = explain.policy_route(rec)
    assert rec["cause"] == "COMMS_FAILURE" and route["rule"] == "G1-fits-neither" and route["handled_by"] == "HUMAN"
    cf = explain.counterfactual(rec, route)
    assert cf.startswith("No change of the unexplained energy") and "balance guard" in cf and not NUM.findall(cf)
    text = explain.explain_policy(rec, route)
    assert cf in text and "What would change the call" not in text


def test_the_search_stops_at_the_guard_and_never_reports_the_turned_back_tail():
    """F30 shape inside the guard (the feeder_outage_morning outage): below the outage window the score abstains,
    then the guard edge; the tail where detect.score turns back to COMMS (about R = -2.5) is never reported."""
    ev = (-0.173, 4.654, 0.131, 1.219)
    assert _verdict(-3.0, *ev[1:]) == "COMMS_FAILURE"  # the turned-back tail exists
    f = explain.flips(*ev, _k())
    assert [v for _, v in f["below"]] == ["UNCERTAIN", "GUARD"] and [v for _, v in f["above"]] == ["UNCERTAIN", "COMMS_FAILURE"]
    _check_flips(ev, f)
    lo = f["below"][-1][0]
    xs = np.linspace(lo, ev[0], 4000)  # a dense scan of the guarded range finds the same single change below R
    vs = [_verdict(x, *ev[1:]) for x in xs]
    changes = [xs[i] for i in range(1, len(xs)) if vs[i] != vs[i - 1]]
    assert len(changes) == 1 and abs(changes[0] - f["below"][0][0]) <= xs[1] - xs[0]


def test_uncertain_reads_its_strength_inside_the_band_and_who_decides():
    rec = explain.routed_record(_row(0.973, 4.505, 1.376, 1.962, n=8), "test")
    route = explain.policy_route(rec)
    assert rec["cause"] == "UNCERTAIN" and route["handled_by"] == "HUMAN"
    text = explain.explain_policy(rec, route)
    assert "Evidence strength for a communication failure: 0.17" in text and "not a frequency" in text
    assert "inside the abstention band 0.03 to 0.97, so the detector makes no call: a person decides." in text
    assert "posterior" not in text and "probability" not in text.lower() and "Confidence" not in text


def test_no_operator_text_calls_the_score_a_probability():
    hits = [p for p in (ROOT / "ui").rglob("*") if p.suffix in (".py", ".md")
            and "Probability of a communication" in p.read_text(encoding="utf8")]
    assert not hits, hits
