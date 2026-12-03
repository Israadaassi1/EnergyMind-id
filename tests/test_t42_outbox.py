"""T42: outbox tickets written at runtime by the runtime-hook sink (shahid.hooks.t42_outbox).
Real path: demo_day.write_day on the stored all_paths scenario (outage, provisional comms, integrity, uncertain, watch
and U- routes) and live.run through the console's own call. SIMULATED."""
import json
import re
import sys
from pathlib import Path

import pytest

from shahid import demo_day, explain, live, outbox, runtime_hooks as RH

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_schemas import validator  # noqa: E402

NAME = "all_paths"


@pytest.fixture(autouse=True)
def _no_outbox_env(monkeypatch):
    monkeypatch.delenv("SHAHID_OUTBOX", raising=False)


def _write(out, **kw):
    cfg, desc, day0 = demo_day.scenario_cfg(NAME)
    return Path(demo_day.write_day(NAME, cfg, desc, day0, out, f"python -m shahid.demo_day {NAME}", **kw))


def _entries(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf8").splitlines() if x]


def _tickets(ob):
    return {p.name: p.read_bytes() for p in sorted(Path(ob).iterdir())}


@pytest.fixture(scope="module")
def day(tmp_path_factory):
    root = tmp_path_factory.mktemp("t42")
    with pytest.MonkeyPatch.context() as mp:
        mp.delenv("SHAHID_OUTBOX", raising=False)
        plain = _write(root / "plain")
        a = _write(root / "a", outbox=root / "ob")
        b = _write(root / "b", outbox=root / "ob2")
    return root, plain, a, b


def test_the_hook_is_registered_as_a_sink_only():
    h = dict(RH.hooks())["shahid.hooks.t42_outbox"]
    assert set(h) == {"sink"}


def test_one_ticket_per_routed_entry_that_needs_one(day):
    root, _, a, _ = day
    log = _entries(a.with_name(f"{NAME}_log.jsonl"))
    hashes = {e["hash"] for e in log}
    verdicts = [e for e in log if e.get("kind") not in ("meter_health", "recheck") and "record" in e]
    rechecks = [e for e in log if e.get("kind") == "recheck"]
    need = [e for e in verdicts if not e["escalation"].get("verdict_withheld") and e["escalation"]["handled_by"] != "WATCH"]
    need += [e for e in rechecks if e["state"] == "escalated"]
    assert any(e["escalation"].get("verdict_withheld") for e in verdicts), "scenario must hold a U- route"
    assert any(e["escalation"]["handled_by"] == "WATCH" for e in verdicts)
    ts = [json.loads(b) for b in _tickets(root / "ob").values()]
    assert len(ts) == len(need) > 0
    tv = validator("ticket")
    for t in ts:
        tv.validate(t)
        assert t["simulated"] is True and t["log_entry_hash"] in hashes
    assert sorted(t["log_entry_hash"] for t in ts) == sorted(e["hash"] for e in need)
    by_hash = {e["hash"]: e for e in log}
    for t in ts:  # the text is the logged explanation, nothing re-generated
        assert t["explanation"] == by_hash[t["log_entry_hash"]]["explanation"]
        assert t["entry_kind"] == ("recheck" if by_hash[t["log_entry_hash"]].get("kind") == "recheck" else "verdict")
    assert explain.verify_log(a.with_name(f"{NAME}_log.jsonl")) == (True, None)


def test_kinds_and_authority(day):
    root, *_ = day
    ts = [json.loads(b) for b in _tickets(root / "ob").values()]
    assert {t["kind"] for t in ts} <= {"integrity_queue", "concentrator_ticket", "human_review"}
    assert {"integrity_queue", "concentrator_ticket", "human_review"} <= {t["kind"] for t in ts}
    for t in ts:
        if t["cause"] == "OUTAGE" or t["kind"] == "integrity_queue":
            assert t["handled_by"] != "AUTOMATED" and t["human_decision_required"]
            assert t["kind"] != "concentrator_ticket"
        if t["kind"] == "concentrator_ticket":
            assert t["provisional"] and t["cause"] == "COMMS_FAILURE" and t["handled_by"] == "AUTOMATED"
    blob = " ".join(b.decode("utf8") for b in _tickets(root / "ob").values()).lower()
    assert not re.search(r"dispatched|crew (?:was|has been|is) sent|sent (?:a|the) crew|disconnect(?:ed|_)", blob)
    assert not re.search(r"\b(?:dispatch|disconnect)\w*\"", blob)  # no kind or value that is a dispatch


def test_withheld_routes_leak_no_cause_into_a_ticket(day):
    root, _, a, _ = day
    log = _entries(a.with_name(f"{NAME}_log.jsonl"))
    wh = {e["hash"] for e in log if e.get("escalation", {}).get("verdict_withheld")}
    assert wh and not wh & {json.loads(b)["log_entry_hash"] for b in _tickets(root / "ob").values()}


def test_ticket_id_is_independent_of_the_detector_version():
    rec = {"detector_version": "bayes@aaaaaaa", "cause": "OUTAGE", "probability": 0.9, "onset": "2016-06-09 04:30:00",
           "evidence": {"n_meters": 2, "meters": ["m1", "m2"]}}
    route = {"rule": "R2-confident-outage", "handled_by": "HUMAN", "action": "x", "queue": "outage", "recheck": None}
    t1 = outbox.runtime_ticket(rec, route, "t", "0" * 64, "verdict")
    t2 = outbox.runtime_ticket({**rec, "detector_version": "bayes@bbbbbbb"}, route, "t", "1" * 64, "verdict")
    assert t1["ticket_id"] == t2["ticket_id"]
    assert outbox.runtime_ticket(rec, route, "t", "0" * 64, "recheck")["ticket_id"] != t1["ticket_id"]


def test_second_run_is_byte_identical_and_a_changed_file_is_an_error(day, tmp_path):
    root, _, _, _ = day
    first = _tickets(root / "ob")
    assert first == _tickets(root / "ob2") and len(first) > 0
    _write(tmp_path / "c", outbox=root / "ob")  # same folder again: same files, no error, no rewrite
    assert _tickets(root / "ob") == first
    victim = sorted((root / "ob").iterdir())[0]
    t = json.loads(victim.read_text(encoding="utf8"))
    t["probability"] = 0.123
    victim.write_text(json.dumps(t), encoding="utf8")
    with pytest.raises(FileExistsError):
        _write(tmp_path / "d", outbox=root / "ob")
    victim.write_bytes(first[victim.name])


def test_a_day_without_an_outbox_writes_no_ticket_and_changes_nothing(day):
    root, plain, a, _ = day
    assert not any(p.suffix == ".json" and p.name != f"{NAME}.json" for p in plain.parent.iterdir())
    assert sorted(p.name for p in plain.parent.iterdir()) == sorted(p.name for p in a.parent.iterdir())
    assert plain.with_name(f"{NAME}_log.jsonl").read_bytes() == a.with_name(f"{NAME}_log.jsonl").read_bytes()
    x, y = (json.loads(p.read_text(encoding="utf8")) for p in (plain, a))
    x.pop("stamp"), y.pop("stamp")
    assert x == y


def test_outbox_under_results_is_refused(tmp_path):
    with pytest.raises(ValueError):
        _write(tmp_path / "e", outbox=ROOT / "results" / "local" / "ob")


def test_live_run_writes_tickets_through_the_env_outbox(tmp_path, monkeypatch):
    ob = tmp_path / "ob"
    monkeypatch.setenv("SHAHID_OUTBOX", str(ob))
    p = live.run("feeder_outage", [{"type": "outage", "feeder": 3, "hour": 10.0, "duration_steps": 8}], out=tmp_path / "live")
    ts = [json.loads(b) for b in _tickets(ob).values()]
    assert ts and all(t["log_entry_hash"] in {e["hash"] for e in _entries(p.with_name("live_log.jsonl"))} for t in ts)
    tv = validator("ticket")
    for t in ts:
        tv.validate(t)
    assert all(t["handled_by"] == "HUMAN" for t in ts if t["cause"] == "OUTAGE")  # an outage is never automated
