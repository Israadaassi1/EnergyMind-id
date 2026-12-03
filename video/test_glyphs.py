"""Fast tests of the per-frame labels (video/scenes/glyphs.py, style.LiveText). No Manim, no render.
  python -m pytest -q video/test_glyphs.py"""
import ast
import sys
from pathlib import Path

import numpy as np
import pytest

VIDEO = Path(__file__).resolve().parent
SCENES = VIDEO / "scenes"
sys.path.insert(0, str(SCENES))
import glyphs as gl  # noqa: E402

TEXT_BUILDERS = {"T", "Text", "MarkupText", "Paragraph", "Tex", "MathTex", "chip", "tag", "DecimalNumber", "Integer"}
MAX_TEXT_PER_PLAY = 20


# ---- (a) no updater builds a Text: a play builds at most a fixed number, whatever its frame count ---------------
def _per_frame_functions(tree):
    """Bodies Manim runs every frame: arguments of always_redraw(...), f_always(...) and .add_updater(...)."""
    out = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call) or not n.args:
            continue
        name = n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else ""
        if name in ("always_redraw", "f_always", "add_updater", "always"):
            out.append((n.lineno, n.args[0]))
    return out


def _text_calls(node, defs, seen):
    """Text constructions reachable from node, following calls to functions and methods defined in the same file."""
    found = []
    for n in ast.walk(node):
        if not isinstance(n, ast.Call):
            continue
        name = n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else ""
        if name in TEXT_BUILDERS or name == "caption":
            found.append((n.lineno, name))
        elif name in defs and name not in seen:
            seen.add(name)
            for d in defs[name]:
                found += _text_calls(d, defs, seen)
    return found


@pytest.mark.parametrize("path", sorted(SCENES.glob("*.py")), ids=lambda p: p.name)
def test_no_updater_builds_a_text(path):
    tree = ast.parse(path.read_text(encoding="utf8"))
    defs = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef):
            defs.setdefault(n.name, []).append(n)
    for line, fn in _per_frame_functions(tree):
        body = defs[fn.id] if isinstance(fn, ast.Name) and fn.id in defs else [fn]
        calls = [c for b in body for c in _text_calls(b, defs, set())]
        assert not calls, f"{path.name}:{line}: an updater builds text every frame: {calls}"


def test_the_scan_catches_the_old_code():
    """The check fails on the code it replaced (the bar number of SIdeaShort, 2 Dec)."""
    old = ("mnum = always_redraw(lambda: T(f'{mT.get_value():.2f}', 30).next_to(mbar, UP, buff=0.15))\n"
           "def lab():\n    return Text('x')\nm.add_updater(lambda m: m.become(lab()))\n")
    tree = ast.parse(old)
    defs = {n.name: [n] for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    hits = [c for _, fn in _per_frame_functions(tree) for c in _text_calls(fn, defs, set())]
    assert [h[1] for h in hits] == ["T", "Text"]


def test_a_label_builds_a_bounded_number_of_texts():
    """LiveText builds one Text per character of its alphabet plus two reference Texts, once, at its creation."""
    for alphabet in (gl.NUMERIC, gl.PSHOW, gl.R_LABEL):
        assert len(set(alphabet) - {" "}) + 2 <= MAX_TEXT_PER_PLAY


# ---- (b) the glyph labels show exactly the strings the old code showed ---------------------------------------
def _animated(a, b, run_time, fps=30):
    """Values a tracker takes per frame when animated from a to b (manim's default rate, smooth, and ease_out_cubic)."""
    t = np.arange(0, run_time, 1 / fps) / run_time
    smooth = lambda x: (np.tanh(10 * (x - 0.5)) / np.tanh(5) + 1) / 2  # noqa: E731  (shape only; values are what matter)
    return [a + (b - a) * r for r in np.concatenate([1 - (1 - t) ** 3, smooth(t), [1.0]])]


SEQUENCES = {  # the tracker animations of SIdeaShort and S03Idea, and the R markers of S03Idea and S06Governance
    "two_dp": _animated(0, 4.32, 1.4) + _animated(0, 3.93, 1.8) + _animated(3.93, 0.03, 1.4) + _animated(0.03, 4.32, 1.4)
              + list(np.linspace(0, 5, 2001)),
    "pshow": _animated(0.5, 0.99998, 1.6) + _animated(0.5, 0.99998, 1.2) + list(np.linspace(0, 1, 4001)),
    "r_label": [3.93, 1.27] + list(np.linspace(-0.5, 5.5, 601)),
}
OLD = {"two_dp": lambda v: f"{v:.2f}", "pshow": lambda p: "> 0.999" if p > 0.999 else f"{p:.3f}",
       "r_label": lambda r: f"R = {r:.2f}"}
NEW = {"two_dp": (gl.two_dp, gl.NUMERIC), "pshow": (gl.pshow, gl.PSHOW), "r_label": (gl.r_label, gl.R_LABEL)}


def _metrics(alphabet):
    """Made-up but distinct glyph metrics: the layout must follow them exactly."""
    chars = sorted(set(alphabet) - {" "})
    return {"adv": {c: 0.3 + 0.01 * i for i, c in enumerate(chars)}, "lsb": {c: 0.002 * i for i, c in enumerate(chars)},
            "dy": {c: (0.1 if c in ".=>-" else 0.0) for c in chars}, "space": 0.17}


@pytest.mark.parametrize("kind", sorted(SEQUENCES))
def test_glyph_label_shows_the_old_strings(kind):
    fmt, alphabet = NEW[kind]
    met = _metrics(alphabet)
    for v in SEQUENCES[kind]:
        s = fmt(v)
        assert s == OLD[kind](v)                                   # same format, same rounding
        assert set(s) <= set(alphabet), (kind, s)                  # every character has a pre-built glyph
        placed = gl.layout(s, met)
        assert "".join(c for _, c, _, _ in placed) == s.replace(" ", "")
        assert [i for i, _, _, _ in placed] == [i for i, c in enumerate(s) if c != " "]
        xs = [x for _, _, x, _ in placed]
        assert xs == sorted(xs) and len(set(xs)) == len(xs)
        pen = 0.0
        for i, c in enumerate(s):                                  # each glyph at its pen position plus bearing
            if c == " ":
                pen += met["space"]
                continue
            assert (i, c, pen + met["lsb"][c], met["dy"][c]) in placed
            pen += met["adv"][c]


def test_pshow_never_reads_one():
    assert gl.pshow(0.99998) == "> 0.999" and gl.pshow(0.999) == "0.999" and gl.pshow(1.0) == "> 0.999"


def test_layout_refuses_a_character_without_a_glyph():
    with pytest.raises(KeyError):
        gl.layout("1e5", _metrics(gl.NUMERIC))
