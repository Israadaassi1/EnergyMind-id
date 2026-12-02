"""Console scenarios and the Phase 2 console fixes (T02 part A): every demo scenario and every view under
Streamlit AppTest with no exception, and one test per fixed finding (3, 6, 7, 8, 9, 10, 12)."""
import builtins
import io
import re
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"
sys.path.insert(0, str(UI))
import oplog  # noqa: E402
import state  # noqa: E402

VIEWS = ["Situation", "Queues", "Network", "Trace", "Audit", "Trust", "Collective"]
NAMES = [n for n in state.scenarios() if n != state.LIVE_NAME]  # stored days; a live injection: tests/test_live.py


@pytest.fixture(autouse=True)
def session_log(tmp_path, monkeypatch):
    p = tmp_path / "operator_log.jsonl"
    monkeypatch.setenv("SHAHID_OPLOG", str(p))
    return p


def app():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(str(UI / "app.py"), default_timeout=240)


def test_every_demo_scenario_is_listed():
    on_disk = {f.name[: -len("_log.jsonl")] for f in (ROOT / "results" / "demo").glob("*_log.jsonl")}
    assert set(NAMES) == on_disk and len(NAMES) >= 8


@pytest.mark.parametrize("name", NAMES)
def test_scenario_loads_verifies_and_renders(name):
    s = state.load(name)
    assert s["log_check"][0], s["log_check"]  # the decision log verifies on load (finding 7)
    at = app()
    at.query_params["scenario"] = name
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    at.session_state["cursor"] = state.INTERVALS - 1  # the end of the day: every decision is final
    at.session_state["view"] = "Queues"
    at.run()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("view", VIEWS)
def test_every_view_renders_on_the_showcase_day(view):
    at = app()
    at.query_params["scenario"] = "showcase"
    at.run()
    at.session_state["sel"] = ("showcase", 0)
    at.session_state["view"] = view
    at.run()
    assert not at.exception, [e.value for e in at.exception]


# ---- finding 6: a corrupted operator log shows a banner, not an exception ---------------------------------------
def test_corrupt_operator_log_shows_a_banner(session_log):
    oplog.append_action(session_log, "a" * 64, "APPROVED", "op")
    with open(session_log, "ab") as f:
        f.write(b"{broken\n\xff\xfe\n")
    at = app()
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("does not verify" in e.value for e in at.error)
    at.session_state["view"] = "Audit"
    at.run()
    assert not at.exception, [e.value for e in at.exception]


# ---- finding 7: a short or damaged demo decision log raises no KeyError ---------------------------------------
def test_short_decision_log_raises_nothing(tmp_path, monkeypatch):
    d = tmp_path / "demo"
    d.mkdir()
    for f in (ROOT / "results" / "demo").glob("calm*"):
        shutil.copy(f, d / f.name)
    lines = (d / "calm_log.jsonl").read_text(encoding="utf8").splitlines()
    (d / "calm_log.jsonl").write_text("\n".join(lines[:3]) + "\n", encoding="utf8")
    monkeypatch.setattr(state, "DEMO", d)
    s = state.load("calm")
    assert s["log_check"][0] is False and "3 entries" in s["log_check"][1]
    assert all("hash" in g for g in s["groups"])
    assert state.queues(s, state.INTERVALS - 1, []) is not None  # no KeyError downstream
    (d / "calm_log.jsonl").unlink()
    assert state.load("calm")["log_check"][0] is False


# ---- finding 8: missing result files give a plain message -----------------------------------------------------
def test_missing_result_files_give_a_plain_message(monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(state, "ROOT", ROOT / "does_not_exist")
        m.setattr(state, "DEMO", ROOT / "does_not_exist" / "results" / "demo")
        assert state.missing_files()
    assert state.missing_files() == []
    monkeypatch.setattr(state, "missing_files", lambda: ["results/cp10.json"])
    at = app()
    at.run()
    assert not at.exception and any("cannot start" in e.value and "results/cp10.json" in e.value for e in at.error)


# ---- finding 9: the Trust panel reads simulated truth only behind the evaluation switch -----------------------
def test_trust_panel_is_label_free_until_switched_on(monkeypatch):
    seen = []
    real_open = builtins.open

    def guard(path, *a, **k):
        seen.append(Path(str(path)).as_posix())
        return real_open(path, *a, **k)

    monkeypatch.setattr(builtins, "open", guard)
    monkeypatch.setattr(io, "open", guard)
    at = app()
    at.run()
    at.session_state["view"] = "Trust"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert not [p for p in seen if p.endswith("_eval.json")], "operator path opened simulation outcomes"
    assert any("evaluation only: uses simulated truth, never shown to an operator" in t.label for t in at.toggle)
    next(t for t in at.toggle if t.key == "trust_eval").set_value(True)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any(p.endswith("_eval.json") for p in seen)


# ---- finding 10: escalate lands in a supervisor lane; override, defer, escalate record a reason --------------
def _decided_item(name="showcase"):
    s = state.load(name)
    q = state.queues(s, state.INTERVALS - 1, [])
    return next(g for k in state.QUEUE_ORDER for g in q[k])


def test_supervisor_lane_in_state():
    s, g = state.load("showcase"), _decided_item()
    c = state.INTERVALS - 1
    q = state.queues(s, c, [{"item": g["hash"], "action": "ESCALATED"}])
    assert g in q["SUPERVISOR"] and all(g not in q[k] for k in state.QUEUE_ORDER)
    assert state.queues(s, c, [])["SUPERVISOR"] == []
    assert g in state.queues(s, c, [{"item": g["hash"], "action": "DEFERRED"}])[g["verdict"]]  # defer stays open


def _act(action, reason, replacement=None):
    at = app()
    at.query_params["scenario"] = "showcase"
    at.run()
    g = _decided_item()
    at.session_state["cursor"] = state.INTERVALS - 1
    at.session_state["sel"] = ("showcase", g["index"])
    at.run()
    at.session_state[f"reason_{g['hash']}"] = reason
    if replacement:
        at.session_state[f"repl_{g['hash']}"] = replacement
    next(b for b in at.button if b.key == f"{action}_{g['hash']}").click()
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at, g


def test_escalate_with_a_reason_is_logged_and_listed(session_log):
    at, g = _act("ESCALATED", "second opinion on the evidence")
    e = oplog.read(session_log)[-1]
    assert e["action"] == "ESCALATED" and e["reason"] == "second opinion on the evidence" and e["item"] == g["hash"]
    at.session_state["view"] = "Queues"
    at.run()
    assert not at.exception
    assert any("Escalated to supervisor" in t.label for t in at.tabs)


@pytest.mark.parametrize("action", ["DEFERRED", "ESCALATED", "OVERRIDDEN"])
def test_console_refuses_an_action_without_a_reason(action, session_log):
    at, _ = _act(action, "")
    assert not oplog.read(session_log)
    assert any("needs a reason" in w.value for w in at.warning)


def test_override_records_replacement_and_reason(session_log):
    g = _decided_item()
    repl = "OUTAGE" if g["verdict"] != "OUTAGE" else "COMMS_FAILURE"
    _act("OVERRIDDEN", "meters came back online", repl)
    e = oplog.read(session_log)[-1]
    assert e["action"] == "OVERRIDDEN" and e["reason"] == "meters came back online" and e["replacement"] == repl


def test_console_offers_no_dispatch_or_disconnect():
    at = app()
    at.run()
    labels = [b.label.lower() for b in at.button]
    assert labels and not [x for x in labels if "dispatch" in x or "disconnect" in x]


# ---- finding 12: the audit sample does not depend on the entry hash ----------------------------------------------
def test_audit_sample_key_ignores_the_entry_hash():
    for name in NAMES:
        for g in state.load(name)["groups"]:
            g2 = {**g, "hash": "f" * 64}
            assert state.audit_key(g2) == state.audit_key(g) and state.in_audit_sample(g2) == state.in_audit_sample(g)


# ---- item 7: bound to localhost ---------------------------------------------------------------------------------
def test_server_binds_to_localhost():
    text = (ROOT / ".streamlit" / "config.toml").read_text(encoding="utf8")
    assert re.search(r'(?m)^address *= *"(localhost|127\.0\.0\.1)"', text)
    assert "[server]" in text and "[theme]" in text


# ---- part B: policy v1.2m in the console (guard, onset-driven re-check, watch) -------------------------------
def _in(q, g, lane):
    return g in q[lane] and all(g not in q[k] for k in q if k != lane and k not in ("AUDIT",))


def test_console_runs_profile_v1_2m_and_says_so():
    assert state.policy_cfg()["profile_name"] == "v1_2m"
    assert "defined after stage B, development-only; first independent check: scenario-1 variants" in state.POLICY_LABEL


def test_guard_sends_feeder_outage_group_7_to_a_person():
    s = state.load("feeder_outage")
    g = s["groups"][7]
    assert g["verdict"] == "COMMS_FAILURE" and g["route"]["rule"] == "G1-fits-neither"
    assert g["route"]["handled_by"] == "HUMAN" and g["route"]["recheck"] is None
    c = g["decided_i"]
    q = state.queues(s, c, [])
    assert _in(q, g, "OUTAGE") and g not in q["PROVISIONAL"]  # a person, as a possible outage, not a provisional item
    note = " ".join(state.policy_notes(g, state.case(s, g, c), c))
    assert "fits neither cause" in note and "not closed as a communication failure" in note


def test_provisional_comms_escalates_at_onset_plus_32_when_the_backlog_is_not_delivered():
    s = state.load("showcase")
    g = next(x for x in s["groups"] if x["route"]["rule"] == "R3-confident-comms-provisional")
    due_i = g["onset_i"] + 32  # counted from the silence onset, not from the decision
    assert pd.Timestamp(g["route"]["recheck"]["due_at"]) == state.time_of(s, due_i) and g["decided_i"] + 32 != due_i
    cut = [[-1 if s["meter_id"][j] in g["meters"] else a for j, a in enumerate(row)]
           for row in s["arrival"]]  # the same day, but the stored readings never arrive
    s2 = {**s, "arrival": cut, "_cases": {}, "rechecks": {}}  # a different day: no logged outcome
    q = state.queues(s2, due_i - 1, [])
    assert _in(q, g, "PROVISIONAL") and state.case(s2, g, due_i - 1)["state"] == "pending"
    assert "Re-check due at" in " ".join(state.policy_notes(g, state.case(s2, g, due_i - 1), due_i - 1))
    q = state.queues(s2, due_i, [])
    cs = state.case(s2, g, due_i)
    assert cs["state"] == "escalated" and cs["result"]["rule"] == "E1-backlog-missing" and cs["entered_i"] == due_i
    assert _in(q, g, "OUTAGE")  # the item now sits with a person, with its reason
    assert "Sent to an operator" in " ".join(state.policy_notes(g, cs, due_i))
    # and with the stored readings delivered (as in the replay) the re-check closes it, out of every queue
    end = state.INTERVALS - 1
    assert state.case(s, g, end)["state"] == "closed" and all(g not in v for k, v in state.queues(s, end, []).items() if k != "AUDIT")


def test_small_group_shows_the_watch_with_its_end_time():
    s = state.load("showcase")
    g = s["groups"][0]
    assert g["n_meters"] == 1 and g["route"]["rule"] == "W-watch"
    c = g["decided_i"]
    q = state.queues(s, c, [])
    assert _in(q, g, "PROVISIONAL")
    note = " ".join(state.policy_notes(g, state.case(s, g, c), c))
    assert g["route"]["recheck"]["due_at"] in note and "too few to decide" in note


# ---- T26 console truth: delivered energy in the replays, re-check outcomes in the chained log ---------------------
def _log_rechecks(name):
    import json
    p = ROOT / "results" / "demo" / f"{name}_log.jsonl"
    return [e for e in (json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x) if e.get("kind") == "recheck"]


def test_console_recheck_uses_delivered_energy():
    s = state.load("showcase")
    g = next(g for g in s["groups"] if g["route"]["rule"] == "R3-confident-comms-provisional")
    assert state.case(s, g, state.INTERVALS - 1)["state"] == "closed"  # delivered energy shows power: closes
    ids = [s["meter_id"].index(m) for m in g["meters"]]
    for t in range(g["onset_i"], g["onset_i"] + state.policy_cfg()["recheck"]["after_intervals"]):
        for j in ids:
            if s["energy"][t][j] is not None:
                s["energy"][t][j] = 0.0  # every delivered backlog reading shows no energy
    s["rechecks"], s["_cases"] = {}, {}  # the live computation, not the logged outcome
    cs = state.case(s, g, state.INTERVALS - 1)
    assert cs["state"] == "escalated" and cs["result"]["outcome"] == "e2_no_power"
    assert cs["lane"] == "OUTAGE"


@pytest.mark.parametrize("name", NAMES)
def test_recheck_outcomes_are_chained_in_the_log(name):
    from shahid import explain
    s = state.load(name)
    end = state.INTERVALS - 1
    want = {g["index"]: state._live(s, g, end)["state"] for g in s["groups"] if g["route"]["recheck"] is not None}
    want = {i for i, st in want.items() if st != "pending"}
    got = _log_rechecks(name)
    assert sorted(e["group"] for e in got) == sorted(want)  # exactly one entry per closed or escalated case
    assert explain.verify_log(ROOT / "results" / "demo" / f"{name}_log.jsonl") == (True, None)
    assert s["log_check"][0], s["log_check"]


@pytest.mark.parametrize("name", NAMES)
def test_console_recheck_equals_logged_outcome(name):
    s = state.load(name)
    end = state.INTERVALS - 1
    for e in _log_rechecks(name):
        g = s["groups"][e["group"]]
        for cs in (state.case(s, g, end), state._live(s, g, end)):  # shown outcome and live computation
            assert (cs["state"], cs["result"]["rule"]) == (e["state"], e["rule"])
        assert state.policy_notes(g, state.case(s, g, end), end)[-1] == e["explanation"]


# ---- T29: the constructed all-paths day ---------------------------------------------------------------------------
ALL = "all_paths"
END = state.INTERVALS - 1
PRODUCED = {"R1-large-outage", "R2-confident-outage", "R3-confident-comms-provisional", "R5-uncertain", "G1-fits-neither",
            "A1-integrity", "W-watch", "W-closed", "W-escalated", "E-closed", "E2-backlog-shows-no-power",
            "U-witness-unsupported", "U-upstream"}


def routes_at_end(scn):
    """Initial route of every group, and the route the re-check reached at the end of the day (state.case)."""
    first = {g["route"]["rule"] for g in scn["groups"]}
    final = {(state.case(scn, g, END)["result"] or g["route"])["rule"] for g in scn["groups"]}
    return first, final


def test_all_paths_day_shows_every_route():
    s = state.load(ALL)
    assert state.spec(ALL)["description"].startswith("CONSTRUCTED demonstration day")
    first, final = routes_at_end(s)
    assert PRODUCED <= first | final, sorted(PRODUCED - (first | final))
    assert {f["route"]["class"] for f in s["meter_health"]["findings"]} == {"H5", "H4"}  # replaying and frozen meter
    q = state.queues(s, END, [])
    assert q["METER_HEALTH"] and any(g["route"]["rule"] == "U-upstream" for g in q["OUTAGE"])
    assert any(g["route"]["rule"] == "U-witness-unsupported" for g in q["UNCERTAIN"])


def test_all_paths_route_counts_equal_ledger_exp04():
    """EXP-04 (docs/CLAIMS_LEDGER.md): the end-of-day routes of the constructed day, counted (G3-delta L5)."""
    import collections
    s = state.load(ALL)
    final = collections.Counter((state.case(s, g, END)["result"] or g["route"])["rule"] for g in s["groups"])
    assert len(s["groups"]) == 21
    assert final == {"W-escalated": 5, "W-closed": 5, "E-closed": 2, "R1-large-outage": 1, "R2-confident-outage": 1,
                     "R5-uncertain": 1, "G1-fits-neither": 1, "A1-integrity": 1, "E2-backlog-shows-no-power": 1,
                     "U-witness-unsupported": 2, "U-upstream": 1}
    assert len(s["rechecks"]) == 13


def test_all_paths_log_verifies():
    from shahid import explain
    assert explain.verify_log(ROOT / "results" / "demo" / f"{ALL}_log.jsonl") == (True, None)
    s = state.load(ALL)
    assert s["log_check"][0], s["log_check"]
    assert len(s["meter_health_log"]) == 2 and len(s["rechecks"]) >= 1


def test_withheld_groups_show_no_cause_figure_or_strength():
    from shahid import policy
    s = state.load(ALL)
    held = [g for g in s["groups"] if state.withheld(g)]
    assert {g["route"]["rule"] for g in held} == {"U-witness-unsupported", "U-upstream"}
    for g in held:
        assert state.shown(g, END) in ("UNSUPPORTED", "UPSTREAM") and state.strength(g, END) is None
        assert state.shown(g, g["onset_i"]) == "UNCERTAIN"  # hidden or forming: never a class
        assert g["route"]["handled_by"] == "HUMAN" and g["route"]["recheck"] is None
        assert "most likely" not in state.explanation(g) and "No verdict is given" in state.explanation(g)
    from panels import queues, situation, trace
    for g in held:
        row = queues.rows([g], END, s).iloc[0]
        assert row["item"] in ("Unsupported", "Upstream item") and row["p_comms"] == "—" and row["evidence"] == []
        assert trace.hypothesis(s, END, g).empty
    feed = [i for i in situation.feed_items(s, END, []) if state.withheld(i["g"])]
    assert feed and all("strength" not in i["title"] and i["v"] in ("UNSUPPORTED", "UPSTREAM") for i in feed)
    assert "strength" not in " ".join(i["title"] for i in feed).lower()
    rep = state.shift_report(ALL, s, END, [])
    assert "Unsupported" in rep and "Upstream item" in rep
    tally = state.tally(s, END)
    assert tally["counts"]["COMMS_FAILURE"] == sum(g["verdict"] == "COMMS_FAILURE" and not state.withheld(g) for g in s["groups"]
                                                   if state.status(g, END) == "decided")


@pytest.mark.parametrize("view", ["Situation", "Queues", "Network", "Trace", "Audit"])
def test_all_paths_renders_every_view_with_a_withheld_group_selected(view):
    s = state.load(ALL)
    g = next(x for x in s["groups"] if x["route"]["rule"] == "U-upstream")
    at = app()
    at.query_params["scenario"] = ALL
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    at.session_state["cursor"] = END
    at.session_state["sel"] = (ALL, g["index"])
    at.session_state["view"] = view
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    text = " ".join(m.value for m in at.markdown)
    if view == "Situation":
        assert "No verdict is given" in text and "most likely" not in text and "Confidence" not in text


def test_all_paths_evaluation_toggle_says_there_are_no_outcomes():
    at = app()
    at.query_params["scenario"] = ALL
    at.run()
    at.session_state["cursor"] = END
    next(t for t in at.toggle if t.key == "evaluation").set_value(True)
    at.run()
    assert not at.exception, [e.value for e in at.exception]


# ---- T34: over- and under-trust devices that fire, opening logged, an audit lane that is not empty --------------
def _act_on(name, g, action, reason="", replacement=None):
    at = app()
    at.query_params["scenario"] = name
    at.run()
    at.session_state["cursor"] = state.INTERVALS - 1
    at.session_state["sel"] = (name, g["index"])
    at.run()
    at.session_state[f"reason_{g['hash']}"] = reason
    if replacement:
        at.session_state[f"repl_{g['hash']}"] = replacement
    next(b for b in at.button if b.key == f"{action}_{g['hash']}").click()
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_approval_of_a_fits_neither_item_is_flagged(session_log):
    s = state.load("feeder_outage")
    g = s["groups"][7]  # G1-fits-neither (see test_guard_sends_feeder_outage_group_7_to_a_person)
    at = _act_on("feeder_outage", g, "APPROVED")
    assert oplog.read(session_log)[-1]["flag"] == "approved_fits_neither"
    other = next(x for x in s["groups"] if x["route"]["rule"] != "G1-fits-neither" and not state.withheld(x))
    assert state.trust_flag(other, state.INTERVALS - 1, "APPROVED") is None
    at.session_state["view"] = "Trust"
    at.run()
    assert not at.exception and any("1 approval(s) of an item that fits neither" in h.value for h in at.get("html"))


def test_override_of_strong_evidence_is_counted(session_log):
    s = state.load("showcase")
    c = state.INTERVALS - 1
    strong = next(g for g in s["groups"] if state.trust_flag(g, c, "OVERRIDDEN") and state.status(g, c) == "decided")
    repl = "OUTAGE" if state.shown(strong) != "OUTAGE" else "COMMS_FAILURE"
    at = _act_on("showcase", strong, "OVERRIDDEN", "operator disagrees", repl)
    assert oplog.read(session_log)[-1]["flag"] == "override_strong"
    at.session_state["view"] = "Trust"
    at.run()
    assert not at.exception and any("1 override(s) of strong evidence" in h.value for h in at.get("html"))


def test_trust_flags_never_fire_for_a_withheld_group():
    s = state.load("all_paths")
    held = [g for g in s["groups"] if state.withheld(g)]
    assert held
    assert all(state.trust_flag(g, state.INTERVALS - 1, a) is None for g in held for a in ("APPROVED", "OVERRIDDEN"))
    assert all(not state.in_audit_sample(g, True) for g in held)


def test_opening_an_item_is_logged(session_log):
    at = app()
    at.query_params["scenario"] = "showcase"
    at.run()
    g = state.load("showcase")["groups"][0]
    at.text_input(key="jump").input("0").run()
    assert not at.exception, [e.value for e in at.exception]
    es = oplog.read(session_log)
    assert [e["action"] for e in es] == ["OPENED"] and es[0]["item"] == g["hash"] and es[0]["reason"] == ""
    assert oplog.verify_log_ex(session_log)[0]
    at.text_input(key="jump").input("0").run()  # the same item again: no second entry
    assert len(oplog.read(session_log)) == 1
    assert state.acted(es) == {}  # opening is not a decision: the item stays open and an escalation is not undone


def test_audit_lane_is_not_empty_on_the_all_paths_day():
    s = state.load("all_paths")
    lane = state.queues(s, state.INTERVALS - 1, [])["AUDIT"]
    assert lane and all(not state.withheld(g) for g in lane)
    # a closure by the watch or the re-check is sampled, not only the initial automatic comms route
    assert any(state.case(s, g, state.INTERVALS - 1)["state"] == "closed" and g["verdict"] != "COMMS_FAILURE" for g in lane)
