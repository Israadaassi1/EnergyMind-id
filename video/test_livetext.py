"""LiveText with Manim: a glyph the label drops is transparent, a glyph taken back is visible again (the stray
digits of the 240p render of 4 Dec). Needs Manim: skipped under pytest without it. The video environment has
Manim but no pytest, so run the file directly there. SIMULATED.
  $SHAHID_VIDEO_PY video/test_livetext.py"""
import sys
from pathlib import Path

try:
    import pytest
except ImportError:  # the video environment: run directly (bottom of the file)
    pytest = None
if pytest is not None:
    pytest.importorskip("manim")
sys.path.insert(0, str(Path(__file__).resolve().parent / "scenes"))
from style import ORIGIN, LiveText  # noqa: E402


def _visible(g):
    return g.get_fill_opacity() > 0


def test_dropped_glyphs_are_transparent_and_come_back_visible():
    v = {"s": "0.50"}
    lt = LiveText(lambda: v["s"], lambda m: m.move_to(ORIGIN), 30)
    first = list(lt.submobjects)
    assert len(first) == 4 and all(_visible(g) for g in first)
    lt.show("0.66")
    gone = [g for g in first if all(g is not h for h in lt.submobjects)]
    assert len(gone) == 2 and not any(_visible(g) for g in gone)  # the "5" and the last "0"
    assert all(_visible(g) for g in lt.submobjects)
    lt.show("0.50")
    assert [id(g) for g in lt.submobjects] == [id(g) for g in first]  # the same pooled glyphs, taken back
    assert all(_visible(g) for g in lt.submobjects)


def test_an_unchanged_string_touches_no_opacity():
    """A fade of a label whose string does not change keeps the fade's opacity (show returns at once)."""
    lt = LiveText(lambda: "4.32", lambda m: m.move_to(ORIGIN), 30)
    for g in lt.submobjects:
        g.set_fill(opacity=0.3)
    lt.show("4.32")
    assert all(abs(g.get_fill_opacity() - 0.3) < 1e-9 for g in lt.submobjects)


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in tests:
        f()
        print("passed", f.__name__)
    print(len(tests), "passed")
