"""Scene headers keep clear of the SIMULATED tag (the results header ran into it in the render of 4 Dec).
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
from style import TAG_GAP, T, Timed, tag  # noqa: E402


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


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in tests:
        f()
        print("passed", f.__name__)
    print(len(tests), "passed")
