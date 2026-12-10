"""Scene headers keep clear of the SIMULATED tag (the results header ran into it in the render of 4 Dec); the
items card (policy v1.2) stays inside the margins, keeps its labels off the dashed promise line and its note above
the short cut's footnote (its bars started at the frame's edge and the line crossed the labels in the renders of 4
and 5 Dec).
Needs Manim and the fonts (`video/build.py fonts`): skipped under pytest without them. The video environment has
Manim but no pytest, so run the file directly there. SIMULATED.
  $SHAHID_VIDEO_PY video/test_layout.py"""
import ast
import sys
from pathlib import Path

VIDEO = Path(__file__).resolve().parent
try:
    import pytest
except ImportError:  # the video environment: run directly (bottom of the file)
    pytest = None
if pytest is not None:
    pytest.importorskip("manim")
    if not (VIDEO / "build" / "fonts" / "Inter-Regular.ttf").exists():
        pytest.skip("fonts not downloaded (video/build.py fonts): widths would be a fallback font's",
                    allow_module_level=True)
sys.path.insert(0, str(VIDEO / "scenes"))
from manim import DOWN, config  # noqa: E402
from style import MARGIN, TAG_GAP, UNCERTAIN, T, Timed, items_card, tag  # noqa: E402


def _captions():
    """Every literal string passed to self.caption(...) in the scene files."""
    out = []
    for f in sorted((VIDEO / "scenes").glob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "caption"
                    and node.args and isinstance(node.args[0], ast.Constant)):
                out.append(node.args[0].value)
    return out


def test_every_header_ends_before_the_tag():
    caps = _captions()
    assert "Phase 1 policy · held-out urban network · method frozen · evaluated once" in caps
    limit = tag().get_left()[0] - TAG_GAP
    for s in caps:
        t = Timed.caption(None, s)
        assert t.get_right()[0] <= limit + 1e-6, s


def test_only_a_header_that_does_not_fit_is_scaled_and_not_by_much():
    for s, scaled in (("the transformer meter: the witness", False),
                      ("Phase 1 policy · held-out urban network · method frozen · evaluated once", True)):
        ratio = Timed.caption(None, s).width / T(s, 24).width
        assert bool(ratio < 1 - 1e-6) == scaled, s
        assert ratio > 0.9, s  # still about the same type size



def _texts(card):
    rows, _, lab, note = card
    return [m for r in rows for m in r[1:]] + [lab] + list(note)


def test_items_card_stays_inside_the_margins():
    card = items_card()
    half = config.frame_width / 2 - MARGIN
    assert card.get_left()[0] >= -half - 1e-6 and card.get_right()[0] <= half + 1e-6, (card.get_left(), card.get_right())


def test_items_card_bars_start_together_and_no_text_crosses_the_promise_line():
    card = items_card()
    rows, line = card[0], card[1]
    assert abs(rows[0][0].get_left()[0] - rows[1][0].get_left()[0]) < 1e-6
    x, top, bottom = line.get_center()[0], line.get_top()[1], line.get_bottom()[1]
    for m in _texts(card):
        crosses = m.get_left()[0] < x < m.get_right()[0] and m.get_bottom()[1] < top and m.get_top()[1] > bottom
        assert not crosses, m


def test_items_card_note_stays_above_the_short_cut_footnote():
    foot = T("SIMULATED on German benchmark networks · no Tunisian data tested yet", 20, UNCERTAIN).move_to(DOWN * 2.95)
    assert items_card()[3].get_bottom()[1] > foot.get_top()[1] + 0.2


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in tests:
        f()
        print("passed", f.__name__)
    print(len(tests), "passed")
