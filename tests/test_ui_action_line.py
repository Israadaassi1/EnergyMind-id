"""ACTIONLINE: the item card says who acts on a decided item and what its rule does (ui/state.action_line).

The rule's action is the route's own text, verbatim (I6). A route handled automatically names the ticket kind
shahid.outbox.kind_for gives it and says the replay sends it nowhere; a route handled by a person, the watch and a
withheld verdict name no ticket; an escalated re-check hands the case to a person; no automatic action names a
dispatch or a disconnection (I5). SIMULATED: stored replays of configs/demo_scenarios.yaml.
"""
import sys
from pathlib import Path

import pytest

UI = Path(__file__).resolve().parents[1] / "ui"
sys.path.insert(0, str(UI))
import state  # noqa: E402

from shahid import outbox  # noqa: E402

END = state.INTERVALS - 1


@pytest.fixture(scope="module")
def all_paths():
    return state.load("all_paths")


def decided(scn, c):
    return [g for g in scn["groups"] if state.status(g, c) == "decided"]


def test_every_decided_item_names_its_rule_and_carries_the_route_text(all_paths):
    gs = decided(all_paths, END)
    assert gs
    for g in gs:
        cs = state.case(all_paths, g, END)
        al = state.action_line(g, cs)
        assert f"(rule {g['route']['rule'].split('-')[0]})" in al["text"]
        if cs["state"] != "escalated":
            assert g["route"]["action"] in al["text"]  # verbatim (I6)
            assert al["who"] == g["route"]["handled_by"]


def test_an_automatic_route_names_its_ticket_and_that_the_replay_sends_none(all_paths):
    auto = [g for g in all_paths["groups"] if g["route"]["handled_by"] == "AUTOMATED"]
    assert auto  # all_paths places the provisional comms route (R3)
    for g in auto:
        c = g["decided_i"]
        al = state.action_line(g, state.case(all_paths, g, c))
        assert al["who"] == "AUTOMATED" and al["ticket"] == outbox.kind_for(g["route"]) == "concentrator_ticket"
        assert "sends it nowhere" in al["text"] and "SHAHID_OUTBOX" in al["text"]
        assert al["text"].startswith("Automatic, no person needed now (rule R3)")


def test_person_watch_and_withheld_routes_name_no_ticket(all_paths):
    seen = set()
    for g in decided(all_paths, END):
        r = g["route"]
        if r["handled_by"] == "AUTOMATED":
            continue
        al = state.action_line(g, state.case(all_paths, g, g["decided_i"]))
        assert al["ticket"] is None, r["rule"]
        if r.get("verdict_withheld"):
            assert al["who"] == "HUMAN"
        seen.add(r["handled_by"])
    assert {"HUMAN", "WATCH"} <= seen


def test_an_escalated_recheck_hands_the_case_to_a_person(all_paths):
    esc = [g for g in decided(all_paths, END) if state.case(all_paths, g, END)["state"] == "escalated"]
    assert esc  # all_paths: the 14:45 zone whose stored readings show no energy (R3, then E2)
    for g in esc:
        al = state.action_line(g, state.case(all_paths, g, END))
        assert al["who"] == "HUMAN" and al["ticket"] is None
        assert al["text"].startswith("A person decides") and "re-check sent this case to a person" in al["text"]


def test_a_case_the_recheck_closed_says_so_and_keeps_its_rule_text(all_paths):
    closed = [g for g in decided(all_paths, END) if state.case(all_paths, g, END)["state"] == "closed"]
    assert closed  # all_paths: stored readings arrive and close the 03:30 line and the 18:00 concentrator (E-closed)
    for g in closed:
        al = state.action_line(g, state.case(all_paths, g, END))
        assert al["text"].startswith("Closed automatically by the re-check") and g["route"]["action"] in al["text"]


@pytest.mark.parametrize("name", [n for n in state.scenarios() if n != state.LIVE_NAME])
def test_no_automatic_action_names_a_dispatch_or_a_disconnection(name):
    scn = state.load(name)
    for g in scn["groups"]:
        if g["route"]["handled_by"] == "AUTOMATED":
            action = g["route"]["action"].lower()
            assert "dispatch" not in action and "disconnect" not in action, (name, g["route"]["rule"])


def test_the_item_card_shows_the_action_line_headless():
    """The demo's tab 2 (demo_script.md, 1:00): concentrator_comms at 15:00, the provisional comms item selected."""
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    scn = state.load("concentrator_comms")
    c = 60  # 15:00
    g = next(g for g in scn["groups"] if g["route"]["handled_by"] == "AUTOMATED" and state.status(g, c) == "decided")
    at = AppTest.from_file(str(UI / "app.py"), default_timeout=240)
    at.query_params["scenario"] = "concentrator_comms"
    at.query_params["cursor"] = "15:00"
    at.session_state["scenario"] = "concentrator_comms"
    at.session_state["sel"] = ("concentrator_comms", g["index"])
    at.run()
    assert not at.exception
    lines = [x.value for x in at.info if x.value.startswith("Automatic, no person needed now (rule R3)")]
    assert len(lines) == 1 and "`concentrator_ticket`" in lines[0] and "sends it nowhere" in lines[0]
