"""The console walk (build.py console) against the current console, without Streamlit or a browser: the queues it
clicks are tabs of ui/theme.py, the rows and onsets it expects are where ui/state.py puts them at each step, the texts
it hovers are on that item's card, and the console accepts the reason it types. Run with the project environment."""
import ast
import sys
from pathlib import Path

import pytest

VIDEO = Path(__file__).resolve().parent
REPO = VIDEO.parent
for p in (REPO, REPO / "ui", VIDEO):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import build  # noqa: E402
import oplog  # noqa: E402
import state  # noqa: E402
from theme import TABS, fmt_hm  # noqa: E402


def row_calls():
    """(queue label, row, onset) of every row(...) call in build.py; a row computed at run time (the last row of
    the Uncertain tab) is None."""
    tree = ast.parse((VIDEO / "build.py").read_text(encoding="utf8"))
    calls = sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "row"
                    and len(n.args) == 3 and all(isinstance(a, ast.Constant) for a in (n.args[0], n.args[2]))),
                   key=lambda n: n.lineno)
    return [tuple(getattr(a, "value", None) for a in n.args) for n in calls]


KEY = {v: k for k, v in TABS.items()}  # tab label -> queue key of ui/state.py


def card(scn, g, c):
    """The texts of the item card (ui/panels/detail.py) that the walk reads."""
    final = state.status(g, c) == "decided"
    parts = [] if state.withheld(g) else ["Expected if only data lost", "Evidence strength for a communication failure"]
    parts.append(state.explanation(g) if final else "")
    if final:
        parts += state.policy_notes(g, state.case(scn, g, c), c, with_route=False)
    return " ".join(parts).lower()


def pick(scn, c, log, call):
    """The item the walk's row(label, k, onset) call opens at cursor c, which must be the one silent from `onset`."""
    label, k, onset = call
    tab = KEY[label]
    rows = state.queues(scn, c, log)[tab]
    k = len(rows) - 1 if k is None else k
    assert k < len(rows), f"{tab}: no row {k} at {fmt_hm(c)}"
    g = rows[k]
    assert fmt_hm(g["onset"]) == onset, f"{tab} row {k} at {fmt_hm(c)} is {fmt_hm(g['onset'])}, the walk expects {onset}"
    return g


def test_the_walk_clicks_queues_the_console_shows():
    calls = row_calls()
    assert len(calls) == 4
    for label, *_ in calls:
        assert label in TABS.values(), label


def test_the_walk_finds_its_items_where_the_console_puts_them():
    comms, outage, uncertain, guard = row_calls()  # in walk order
    scn = state.load("showcase")
    c = state.spec("showcase")["default_cursor"]
    log = []
    # comms: the Provisional lane at the opening cursor
    g = pick(scn, c, log, comms)
    txt = card(scn, g, c)
    for s in ("expected if only data lost", "evidence strength for a communication failure", "stopped reporting at",
              "re-check due at"):
        assert s in txt, s
    # outage: three Next event clicks, then the first outage row, approved
    for _ in range(3):
        c = state.next_event(scn, c)
    g = pick(scn, c, log, outage)
    log.append({"action": "APPROVED", "item": g["hash"], "hash": g["hash"]})
    # uncertain: the last row of the Uncertain queue, its evidence strength, escalated with the typed reason
    g = pick(scn, c, log, uncertain)
    assert "evidence strength for a communication failure" in card(scn, g, c)
    oplog.require("ESCALATED", build.ESCALATE_REASON)
    # guard: feeder_outage at its opening cursor, the first outage row carries the guard's sentence
    scn = state.load("feeder_outage")
    c = state.spec("feeder_outage")["default_cursor"]
    g = pick(scn, c, [], guard)
    assert g["route"]["rule"] == "G1-fits-neither"
    assert "fits neither cause" in card(scn, g, c)


def test_an_escalation_without_the_reason_is_refused():
    with pytest.raises(ValueError):
        oplog.require("ESCALATED", "")
