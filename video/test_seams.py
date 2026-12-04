"""The seams check (build.seam_check) on synthetic frames: keyframe noise passes, stray glyphs fail. No Manim.
  python -m pytest -q video/test_seams.py"""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

VIDEO = Path(__file__).resolve().parent


@pytest.fixture(scope="module")
def build():
    spec = importlib.util.spec_from_file_location("shahid_video_build_seams", VIDEO / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H, W = 240, 426


def _still():
    f = np.full((H, W), 12.0)
    f[100:140, 150:280] = 200.0  # a block of "text"
    return f


def test_a_still_picture_passes(build):
    f = _still()
    assert build.seam_check(f, f, f.copy())[2]


def test_keyframe_noise_on_text_edges_passes(build):
    """Every chunk opens on a fresh keyframe: text edges move by up to about 50 grey levels, almost none past 64."""
    f = _still()
    g = f.copy()
    rng = np.random.default_rng(0)
    edge = np.zeros_like(f, bool)
    edge[95:105, 150:280] = edge[135:145, 150:280] = True  # about 2 600 px, as the real seams moved
    g[edge] += rng.uniform(-50, 50, edge.sum())
    g[rng.random(f.shape) < 0.0002] += 80  # a stray handful past 64
    across, inner, ok = build.seam_check(f, f, g)
    assert across > 0.5 and inner == 0.0 and ok  # the old rule alone would call this a JUMP


def test_stray_glyphs_left_on_screen_fail(build):
    """The defect of 4 Dec: digits drawn over the label, about half a percent of the pixels changing by over 64."""
    f = _still()
    g = f.copy()
    g[40:60, 160:186] = 140.0  # one glyph-sized patch: 520 px, 0.5 %
    assert not build.seam_check(f, f, g)[2]


def test_a_moving_picture_passes_when_the_cut_moves_like_the_frames_before_it(build):
    a, b, c = _still(), _still(), _still()
    b[100:140, 150:280] = 0.0
    b[100:140, 160:290] = 200.0
    c[100:140, 150:290] = 0.0
    c[100:140, 170:300] = 200.0
    assert build.seam_check(a, b, c)[2]
