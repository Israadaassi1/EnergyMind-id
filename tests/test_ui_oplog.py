"""Operator log of the UI preview: hash chain verifies, tampering is detected, override needs a reason."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ui"))
import oplog  # noqa: E402


def test_operator_log_chain(tmp_path):
    p = tmp_path / "log.jsonl"
    oplog.append_action(p, "a" * 64, "APPROVED", "op")
    oplog.append_action(p, "b" * 64, "DEFERRED", "op", "later")
    oplog.append_action(p, "c" * 64, "OVERRIDDEN", "op", "readings arrived late")
    assert oplog.verify_log(p) == (True, None)
    lines = p.read_text(encoding="utf8").splitlines()
    e = json.loads(lines[1])
    e["action"] = "APPROVED"
    lines[1] = json.dumps(e, sort_keys=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf8")
    assert oplog.verify_log(p) == (False, 1)
    with pytest.raises(ValueError):
        oplog.append_action(p, "d" * 64, "OVERRIDDEN", "op", "")


def test_escalate_and_fast_approval_flag(tmp_path):
    p = tmp_path / "log.jsonl"
    a = oplog.append_action(p, "a" * 64, "APPROVED", "op", seconds=2.0, scenario="calm")
    b = oplog.append_action(p, "b" * 64, "APPROVED", "op", seconds=30.0)
    e = oplog.append_action(p, "c" * 64, "ESCALATED", "op", "second opinion", seconds=1.0)
    assert a["fast"] is True and b["fast"] is False and e["fast"] is False
    assert a["scenario"] == "calm" and oplog.verify_log(p) == (True, None)
    oplog.reset(p)
    assert oplog.read(p) == []


def test_operator_log_carries_seq_and_anchor_and_tamper_variants(tmp_path):
    p = tmp_path / "log.jsonl"
    for i in range(4):
        oplog.append_action(p, f"{i}" * 64, "DEFERRED", "op", "later")
    es = oplog.read(p)
    assert [e["seq"] for e in es] == [0, 1, 2, 3] and len({e["log_id"] for e in es}) == 1
    assert oplog.read_anchor(p)["count"] == 4 and oplog.read_anchor(p)["head"] == es[-1]["hash"]
    assert oplog.verify_log_ex(p)[:2] == (True, "anchored: count and head match the anchor")
    lines = p.read_bytes().splitlines(keepends=True)
    p.write_bytes(b"".join(lines[:3]))
    ok, reason, _ = oplog.verify_log_ex(p)
    assert not ok and "truncated" in reason
    p.unlink()
    assert not oplog.verify_log_ex(p)[0]
    with pytest.raises(ValueError):  # a deleted log is not silently restarted
        oplog.append_action(p, "a" * 64, "APPROVED", "op")


def test_corrupt_operator_log_is_read_without_raising(tmp_path):
    p = tmp_path / "log.jsonl"
    oplog.append_action(p, "a" * 64, "APPROVED", "op")
    with open(p, "ab") as f:
        f.write(b"{broken\n\xff\xfe\n[1]\n")
    assert len(oplog.read(p)) == 1
    ok, reason, line = oplog.verify_log_ex(p)
    assert not ok and line == 1 and reason
    with pytest.raises(ValueError):  # and nothing is appended to a broken log
        oplog.append_action(p, "b" * 64, "APPROVED", "op")


def test_reset_archives_and_next_session_records_the_head(tmp_path):
    p = tmp_path / "log.jsonl"
    oplog.append_action(p, "a" * 64, "APPROVED", "op")
    head = oplog.read(p)[-1]["hash"]
    arch = oplog.reset(p)
    assert arch.exists() and not p.exists() and oplog.archives(p) == [arch]
    assert oplog.verify_log_ex(p)[0] and oplog.verify_log_ex(arch)[0]
    e = oplog.append_action(p, "b" * 64, "APPROVED", "op")
    assert e["archived_head"] == head and e["archived_log"] == arch.name and e["seq"] == 0
    assert oplog.verify_log_ex(p)[0]


def test_override_records_the_replacement_and_the_console_requires_reasons(tmp_path):
    p = tmp_path / "log.jsonl"
    e = oplog.append_action(p, "a" * 64, "OVERRIDDEN", "op", "late readings arrived", replacement="COMMS_FAILURE")
    assert e["replacement"] == "COMMS_FAILURE" and e["reason"] == "late readings arrived"
    oplog.require("APPROVED", "")
    for action in ("OVERRIDDEN", "DEFERRED", "ESCALATED"):
        with pytest.raises(ValueError):
            oplog.require(action, "  ", "OUTAGE")
    with pytest.raises(ValueError):
        oplog.require("OVERRIDDEN", "why", None)
    oplog.require("ESCALATED", "needs a supervisor")


def test_append_action_requires_reasons_for_defer_and_escalate(tmp_path):
    p = tmp_path / "log.jsonl"
    for action in ("OVERRIDDEN", "DEFERRED", "ESCALATED"):
        with pytest.raises(ValueError):
            oplog.append_action(p, "a" * 64, action, "op", "  ")
    assert not p.exists()  # nothing written by a refused action
    oplog.append_action(p, "a" * 64, "DEFERRED", "op", "later")
    oplog.append_action(p, "a" * 64, "OPENED", "op")  # opening and approving need no reason
    assert [e["action"] for e in oplog.read(p)] == ["DEFERRED", "OPENED"]
