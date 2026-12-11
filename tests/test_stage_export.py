"""The 3D stage (stage/) shows only what the operator console shows: its exporter reads ui/state.py, never the
injected events (I3), and never reveals a verdict before the console would."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "stage")]

import export  # noqa: E402  (stage/export.py)
import state  # noqa: E402  (ui/state.py, put on the path by the exporter)


def test_stage_export_matches_console_and_hides_truth():
    out = export.export("showcase")
    scn = state.load("showcase")
    assert "events" not in str(out.get("stamp", "")) and "stamp" not in out  # the injected truth is never exported
    assert len(out["frames"]) == state.INTERVALS + 1
    for c in (0, 30, 42, 60, 96):
        f = out["frames"][c]
        assert [x["g"] for x in f["g"]] == [g["index"] for g in state.visible(scn, c)]
        for x in f["g"]:
            g = scn["groups"][x["g"]]
            assert x["shown"] == state.shown(g, c) and x["status"] == state.status(g, c)
            if c < g["decided_i"]:
                assert x["shown"] == "UNCERTAIN"  # no verdict before the console shows one
    for g, e in zip(scn["groups"], out["groups"]):
        assert e["explanation"] == state.explanation(g)  # the template text, unchanged (I6)
