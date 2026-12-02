"""Fast tests of the beat-per-process render (video/build.py, video/scenes/beats.py, video/measure_beats.py).
No Manim, no render: runs with the project environment or the video environment.
  python -m pytest -q video/test_beats.py"""
import ast
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

VIDEO = Path(__file__).resolve().parent
sys.path.insert(0, str(VIDEO / "scenes"))
import beats as bt  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def build(tmp_path, monkeypatch):
    """build.py with its cut folders under tmp_path (nothing written to video/build/)."""
    b = _load("shahid_video_build_beats", VIDEO / "build.py")
    monkeypatch.setattr(b, "BUILD", tmp_path)
    return b


def _use(b, cut):
    b.use_cut(cut)
    b.OUT = b.BUILD if cut == "summary" else b.BUILD / cut
    b.OUT.mkdir(parents=True, exist_ok=True)


def _cuts():
    sys.path.insert(0, str(VIDEO))
    from cuts import CUTS
    return CUTS


def _scene_class(scene, mod):
    src = (VIDEO / "scenes" / f"{mod}.py").read_text(encoding="utf8")
    return next(n for n in ast.parse(src).body if isinstance(n, ast.ClassDef) and n.name == scene)


# ---- the split covers every narration beat once, in order ---------------------------------------------------------
@pytest.mark.parametrize("cut", ["summary", "short", "explainer"])
def test_beat_jobs_cover_every_narration_beat_once_in_order(build, cut):
    _use(build, cut)
    c = _cuts()[cut]
    want = [(s, c["files"][s], k) for s in c["narration"] if s in c["files"] for k in range(len(c["narration"][s]))]
    jobs = build.beat_jobs()
    assert jobs == want
    assert len(set(jobs)) == len(jobs)
    assert {s for s, _, _ in jobs} == set(c["files"])  # every Manim scene, and the console is not one


@pytest.mark.parametrize("cut", ["summary", "short", "explainer"])
def test_every_scene_holds_once_per_narration_beat(cut):
    """style.Timed ends one beat per hold(): the scene code must have as many as the narration has beats."""
    c = _cuts()[cut]
    for scene, mod in c["files"].items():
        cls = _scene_class(scene, mod)
        holds = sum(1 for n in ast.walk(cls) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "hold")
        default = next(ast.literal_eval(a.value) for a in cls.body if isinstance(a, ast.Assign)
                       and any(getattr(t, "id", "") == "DEFAULT" for t in a.targets))
        assert holds == len(c["narration"][scene]) == len(default), scene


# ---- offsets and frame marks ----------------------------------------------------------------------------------
def test_offsets_are_cumulative_beat_lengths():
    b = [13.35, 17.0, 15.175]
    assert bt.offsets(b) == pytest.approx([0, 13.35, 30.35, 45.525])
    assert bt.offsets([]) == [0.0]


def test_marks_and_frames_add_up_to_the_scene():
    for b in ([13.35, 17.0, 15.175], [5.125, 8.35], [11.675], [0.4, 0.4, 0.4]):
        m, f = bt.marks(b, 30), bt.frames(b, 30)
        assert m[0] == 0 and m[-1] == int(sum(b) * 30 + 0.5)
        assert [int(t * 30 + 0.5) for t in bt.offsets(b)] == m
        assert sum(f) == m[-1] and all(n > 0 for n in f)


def test_pad_wait_writes_exactly_the_frames_needed():
    """Manim's Cairo renderer: a frozen wait writes int(d / dt) frames, an animated one len(arange(0, d, dt))."""
    for fps in (30, 15):
        dt = 1 / fps
        for need in range(1, 1500):
            frozen = bt.pad_seconds(need, fps, True)
            anim = max(bt.pad_seconds(need, fps, False), dt)  # Manim lifts a wait under one frame to one frame
            assert int(frozen / dt) == need
            assert len(np.arange(0, anim, dt)) == need


def test_selected_beat_from_the_environment():
    assert bt.selected(3, {}) is None
    assert bt.selected(3, {bt.ENV: ""}) is None
    assert bt.selected(3, {bt.ENV: "2"}) == 2
    with pytest.raises(ValueError):
        bt.selected(3, {bt.ENV: "3"})


# ---- the guard ------------------------------------------------------------------------------------------------
def test_guard_fires_when_an_animation_outruns_its_beat():
    assert bt.late(10.0, 10.0) == 0
    assert bt.late(10.04, 10.0) == 0                       # within the guard
    assert bt.late(10.2, 10.0) == pytest.approx(0.2)       # outran by 0.2 s


def test_build_stops_on_an_overrun_line(build):
    _use(build, "short")
    build.check_beat("SIdeaShort", 1, "FRAMES SIdeaShort beat 1: ends at frame 911, planned 910\n")  # no stop
    with pytest.raises(SystemExit, match="overran"):
        build.check_beat("SIdeaShort", 1, "noise\nOVERRUN SIdeaShort beat 1: 0.40 s\n")


def test_join_plan(build):
    p = {"codec_name": "h264", "width": 426}
    assert build.join_plan([400, 510], [400, 510], [p, p]) == "copy"
    assert build.join_plan([401, 510], [400, 510], [p, p]) == "trim"          # a frame late, within the guard
    assert build.join_plan([400, 510], [400, 510], [p, {**p, "width": 428}]) == "trim"
    with pytest.raises(SystemExit):
        build.join_plan([420, 510], [400, 510], [p, p])                      # far off its plan


# ---- the concat list ------------------------------------------------------------------------------------------
def test_concat_list_follows_beat_order(build):
    _use(build, "short")
    clips = [build.clip_path("SIdeaShort", k) for k in range(3)]
    lines = build.concat_list(clips).splitlines()
    assert [l.split("'")[1] for l in lines] == [c.as_posix() for c in clips]
    assert [Path(l.split("'")[1]).name for l in lines] == ["SIdeaShort_b00.mp4", "SIdeaShort_b01.mp4", "SIdeaShort_b02.mp4"]


def test_beat_lengths_read_durations_or_default(build):
    _use(build, "short")
    assert build.beat_lengths("SIdeaShort") == [11, 13, 10]                 # no voice yet: the scene's DEFAULT
    (build.OUT / "durations.json").write_text(json.dumps({"SIdeaShort": [13.35, 17.0, 15.175]}))
    assert build.beat_lengths("SIdeaShort") == [13.35, 17.0, 15.175]
    (build.OUT / "durations.json").write_text(json.dumps({"SIdeaShort": [13.35, 17.0]}))
    with pytest.raises(SystemExit):
        build.beat_lengths("SIdeaShort")


# ---- the quality switch -------------------------------------------------------------------------------------
def test_quality_switch_changes_only_size(build):
    _use(build, "short")
    build.set_quality("1080p")
    hd, seg_hd, env_hd = build.manim_cmd("SIdeaShort", "short", 1), build.segment_filter(13.35), build.beat_env(1)
    build.set_quality("720p")
    sd, seg_sd, env_sd = build.manim_cmd("SIdeaShort", "short", 1), build.segment_filter(13.35), build.beat_env(1)
    diff = [(a, b) for a, b in zip(map(str, hd), map(str, sd)) if a != b]
    assert len(hd) == len(sd)
    assert diff == [("-qh", "-qm"), ("1920,1080", "1280,720"),
                    (str(build.OUT / "media" / "1080p"), str(build.OUT / "media" / "720p"))]
    assert "--fps" in hd and hd[hd.index("--fps") + 1] == sd[sd.index("--fps") + 1] == build.FPS
    assert seg_hd.replace("scale=1920:1080", "scale=1280:720") == seg_sd
    assert env_hd == env_sd
    assert build.out_name() == "shahid_demo_short_720p"
    build.set_quality("1080p")
    assert build.out_name() == "shahid_demo_short"
    with pytest.raises(SystemExit):
        build.set_quality("4k")


# ---- the watcher and the console fallback --------------------------------------------------------------------
def test_watcher_records_a_process_and_respects_the_floor(tmp_path):
    mb = _load("shahid_measure_beats", VIDEO / "measure_beats.py")
    r = mb.run_watched([sys.executable, "-c", "import time; print('hi'); time.sleep(1.2)"], floor_gb=0)
    assert r["returncode"] == 0 and r["aborted"] is None and "hi" in r["output"] and r["wall_s"] >= 1
    stopped = mb.run_watched([sys.executable, "-c", "print('never')"], floor_gb=1e9)
    assert stopped["returncode"] is None and "floor" in stopped["aborted"] and stopped["output"] == ""
    log = tmp_path / "beat_memory.json"
    mb.append_record(log, {"beat": 0})
    mb.append_record(log, {"beat": 1})
    assert [x["beat"] for x in json.loads(log.read_text())["runs"]] == [0, 1]
    assert mb.slope([(t / 2, 100 + 10 * t / 2) for t in range(20)]) == pytest.approx(10)


@pytest.mark.parametrize("cut", ["summary", "short"])
def test_console_fallback_needs_no_voice(build, cut):
    _use(build, cut)
    b = build.console_beats()
    assert len(b) == len(build.CUT["console"]) == len(build.CUT["narration"]["S04Console"])
    assert all(x > build.LEAD + build.TAIL for x in b)
    (build.OUT / "durations.json").write_text(json.dumps({"S04Console": [1.0] * len(b)}))
    assert build.console_beats() == [1.0] * len(b)                        # the voice's lengths when they exist
