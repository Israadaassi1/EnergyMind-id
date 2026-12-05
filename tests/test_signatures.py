"""Anonymous failure signatures (shahid/signatures.py, B-G4.1, Phase 1 promise 5): the producer reads only operator
decisions (I3), the bulletin carries only the closed schema's four fields, an excluded bulletin contributes nothing,
and peers' signatures are context for a person, never an input to a verdict, a route or a re-check (I5, I6)."""
import json
import re
import sys
from pathlib import Path

import pytest

from shahid import bulletin
from shahid import collective as C
from shahid import signatures as S

ROOT = Path(__file__).resolve().parents[1]
ITEMS = {"h1": {"cause": "OUTAGE", "lead": 1, "n_meters": 2},
         "h2": {"cause": "COMMS_FAILURE", "lead": 2, "n_meters": 5},
         "h3": {"cause": "UNSUPPORTED", "lead": 0, "n_meters": 12},
         "h4": {"cause": "UNCERTAIN", "lead": 3, "n_meters": 1}}


def entry(item, action, replacement=None):
    e = {"timestamp": "2026-12-05T10:00:00+00:00", "action": action, "user": "ops-1", "item": item,
         "reason": "seen on site", "scenario": "showcase"}
    if replacement:
        e["replacement"] = replacement
    return e


def test_size_classes_follow_the_schema():
    assert [S.size_class(n) for n in (1, 2, 3, 9, 10, 400)] == ["1-2", "1-2", "3-9", "3-9", "10+", "10+"]
    enum = json.loads((ROOT / "schemas" / "bulletin.schema.json").read_text(encoding="utf8"))
    assert set(enum["$defs"]["event"]["properties"]["size_class"]["enum"]) == {"1-2", "3-9", "10+"}
    with pytest.raises(ValueError):
        S.size_class(0)


def test_only_approvals_and_overrides_of_outage_or_comms_are_signatures():
    log = [entry("h1", "OPENED"), entry("h1", "APPROVED"),                  # approved outage
           entry("h2", "APPROVED"), entry("h2", "OVERRIDDEN", "OUTAGE"),    # last decision wins: an outage
           entry("h3", "APPROVED"),                                         # withheld class: nothing
           entry("h4", "OVERRIDDEN", "UNCERTAIN"),                          # overridden to uncertain: nothing
           entry("h9", "APPROVED")]                                         # not an item of this console
    ev = S.events_from_log(log, ITEMS)
    assert ev == [{"cause": "OUTAGE", "lead": 1, "size_class": "1-2", "confirmed": True},
                  {"cause": "OUTAGE", "lead": 2, "size_class": "3-9", "confirmed": True}]
    for action in ("DEFERRED", "ESCALATED"):  # a later deferral or escalation withdraws the confirmation
        assert S.events_from_log(log[:2] + [entry("h1", action)], ITEMS) == []
    assert S.events_from_log([entry("h1", "OPENED")], ITEMS) == []
    fast = dict(entry("h1", "APPROVED"), seconds=1.0, fast=True)  # the rubber-stamp flag of ui/oplog.py
    assert S.events_from_log([fast], ITEMS) == []
    assert S.events_from_log([fast, entry("h1", "OVERRIDDEN", "COMMS_FAILURE")], ITEMS)[0]["cause"] == "COMMS"


def test_nothing_but_the_four_coarse_fields_leaves_the_node():
    log = [entry("h1", "APPROVED"), entry("h2", "APPROVED")]
    ev = S.events_from_log(log, ITEMS)
    assert all(set(v) == {"cause", "lead", "size_class", "confirmed"} for v in ev)
    text = json.dumps(ev)
    for secret in ("h1", "h2", "ops-1", "seen on site", "showcase", "2026-12-05"):
        assert secret not in text
    b = bulletin.build(C.local_vectors()[C.CONSOLE], C.CONSOLE, C.EPOCH, C.N_DAYS, C.N_GROUPS,
                       key=C.KEYRING[C.CONSOLE], events=ev)
    assert bulletin.is_valid(b) and bulletin.verify(b, C.KEYRING[C.CONSOLE]) and b["events"] == ev
    forged = json.loads(json.dumps(b))
    forged["events"][0]["lead"] += 1  # the signature covers the events: an altered event is detected
    assert bulletin.is_valid(forged) and not bulletin.verify(forged, C.KEYRING[C.CONSOLE])
    b["events"][0]["meter_id"] = "m042"  # the closed event schema refuses a meter id
    assert not bulletin.is_valid(b)


def test_peer_counts_skip_the_console_and_unconfirmed_events():
    bs = [{"node": "n-a1b2", "events": [{"cause": "OUTAGE", "lead": 1, "size_class": "1-2", "confirmed": True}]},
          {"node": "n-c3d4", "events": [{"cause": "COMMS", "lead": 2, "size_class": "3-9", "confirmed": True},
                                        {"cause": "COMMS", "lead": 2, "size_class": "3-9", "confirmed": False}]},
          {"node": "n-e5f6"}]
    assert S.peer_counts(bs, exclude="n-a1b2") == {("COMMS", "3-9", 2): 1}
    assert S.peer_counts(bs) == {("OUTAGE", "1-2", 1): 1, ("COMMS", "3-9", 2): 1}


def test_peer_note_is_a_template_that_never_names_a_verdict_change():
    c = {("OUTAGE", "3-9", 2): 1, ("COMMS", "3-9", 2): 2}
    assert S.peer_note(c, 5, 2) == ("Peers confirmed 1 outage and 2 communication failures of 3-9 meters at this "
                                    "decision point. Context only: it does not change this verdict.")
    assert S.peer_note(c, 5, 1) == "No peer has shared a confirmed event of 3-9 meters at this decision point."
    assert S.peer_note({}, 30, 0).startswith("No peer")


@pytest.mark.parametrize("run", C.RUNS)
def test_an_exchange_counts_only_accepted_peers(run, tmp_path):
    mine = [{"cause": "COMMS", "lead": 0, "size_class": "10+", "confirmed": True}]
    s = C.run(run, out=tmp_path, console_events=mine)
    accepted = {r["node"] for r in s["received"] if r["accepted"]}
    want = S.peer_counts([{"node": n, "events": C.PLACEHOLDER_EVENTS[n]} for n in sorted(accepted - {C.CONSOLE})])
    got = {(r["cause"], r["size_class"], r["lead"]): r["count"] for r in s["peer_signatures"]}
    assert got == dict(want)
    assert ("COMMS", "10+", 0) not in got  # the console's own event is shared, never counted back to it
    assert s["shared_events"][C.CONSOLE] == 1
    for n in C.NODES:
        if n not in accepted:  # tampered and privacy: the excluded bulletin's signatures count for nothing
            assert s["shared_events"][n] == 0
    log = [json.loads(x) for x in Path(s["log"]).read_text(encoding="utf8").splitlines()]
    assert next(e for e in log if e["kind"] == "signatures")["events"] == sum(got.values())


def test_no_decision_path_reads_peer_signatures():
    """I5: the counts reach a person as a caption. Only the exchange and the two console panels that show them use
    the module or the exchange summary; the detector, the policy, the escalation and the console state never do."""
    allowed = {"shahid/signatures.py", "shahid/collective.py", "ui/panels/collective.py", "ui/panels/detail.py"}
    pattern = re.compile(r"shahid\.signatures|from\s+shahid\s+import\s+[^\n]*\bsignatures\b|"
                         r"import\s+signatures\b|\bpeer_signatures\b|\bcoll_summary\b|\bpeer_counts\b|\bpeer_note\b")
    users = {p.relative_to(ROOT).as_posix() for p in [*(ROOT / "shahid").rglob("*.py"), *(ROOT / "ui").rglob("*.py")]
             if pattern.search(p.read_text(encoding="utf8", errors="replace"))}
    assert users and users <= allowed, sorted(users - allowed)


def test_a_withheld_verdict_gets_no_peer_note(monkeypatch, tmp_path):
    """Addendum F: a withheld verdict (UNSUPPORTED, UPSTREAM) shows no evidence, so no peer counts either; a decided
    verdict of the same day does get the note, labelled SIMULATED."""
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    sys.path.insert(0, str(ROOT / "ui"))
    import state
    monkeypatch.setenv("SHAHID_OPLOG", str(tmp_path / "operator_log.jsonl"))
    scn = state.load("all_paths")
    held = next(g for g in scn["groups"] if state.withheld(g))
    shown = next(g for g in scn["groups"] if not state.withheld(g))
    summary = {"peer_signatures": [{"cause": "OUTAGE", "size_class": S.size_class(g["n_meters"]),
                                    "lead": g["decided_lead"], "count": 1} for g in (held, shown)]}
    for g, want in ((held, False), (shown, True)):
        at = AppTest.from_file(str(ROOT / "ui" / "app.py"), default_timeout=240)
        at.query_params["scenario"] = "all_paths"
        at.run()
        at.session_state["coll_summary"] = summary
        at.session_state["cursor"] = state.INTERVALS - 1
        at.session_state["sel"] = ("all_paths", g["index"])
        at.session_state["view"] = "Queues"
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        notes = [c.value for c in at.caption if "decision point" in c.value]
        assert bool(notes) == want, (state.shown(g), notes)
        assert all(S.SIMULATED_PEERS in n for n in notes)


def test_the_console_shares_its_operator_s_approval_and_shows_the_peer_note(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    sys.path.insert(0, str(ROOT / "ui"))
    import oplog
    import state
    log = tmp_path / "operator_log.jsonl"
    monkeypatch.setenv("SHAHID_OPLOG", str(log))
    monkeypatch.setattr(C, "OUT", tmp_path / "collective")
    scn = state.load("showcase")
    g = next(g for g in scn["groups"] if state.shown(g) in S.CAUSE)
    before = [(x["verdict"], x["route"], x["escalation"], x["record"]) for x in scn["groups"]]
    oplog.append_action(log, g["hash"], "APPROVED", "ops-1", scenario="showcase")
    at = AppTest.from_file(str(ROOT / "ui" / "app.py"), default_timeout=240)
    at.query_params["scenario"] = "showcase"
    at.session_state["view"] = "Collective"
    at.run()
    next(b for b in at.button if b.label == "Run exchange").click().run()
    assert not at.exception, [e.value for e in at.exception]
    s = at.session_state["coll_summary"]
    assert s["shared_events"][C.CONSOLE] == 1
    sent = json.loads((tmp_path / "collective" / "honest" / "bulletins" / f"{C.CONSOLE}.json").read_text("utf8"))
    assert sent["events"] == [{"cause": S.CAUSE[state.shown(g)], "lead": g["decided_lead"],
                               "size_class": S.size_class(g["n_meters"]), "confirmed": True}]
    assert any("Failure signatures from peers" in h.proto.body for h in at.get("html"))
    at.session_state["cursor"] = state.INTERVALS - 1
    at.session_state["sel"] = ("showcase", g["index"])
    at.session_state["view"] = "Queues"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    counts = {(r["cause"], r["size_class"], r["lead"]): r["count"] for r in s["peer_signatures"]}
    note = S.peer_note(counts, g["n_meters"], g["decided_lead"]) + " " + S.SIMULATED_PEERS
    assert note in [c.value for c in at.caption]
    after = [(x["verdict"], x["route"], x["escalation"], x["record"]) for x in state.load("showcase")["groups"]]
    assert after == before  # the note changed no verdict, route, escalation or record
