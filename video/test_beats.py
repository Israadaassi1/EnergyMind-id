"""Fast tests of the chunked render (video/build.py, video/scenes/beats.py, video/measure_beats.py).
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


def test_frame_rule_is_manims():
    """play_frames mirrors manim 0.22.1: CairoRenderer.freeze_current_frame writes int(duration / dt) frames,
    Scene.get_time_progression steps numpy.arange(0, run_time, dt). Checked over many run times."""
    for fps in (30, 15):
        dt = 1 / fps
        for d in [x / 100 for x in range(4, 900, 7)] + [0.8, 1.4, 1.6, 1.8, 2.4, 13.35, 17.0]:
            assert bt.play_frames(d, fps, True) == int(d / dt)
            assert bt.play_frames(d, fps, False) == len(np.arange(0, d, dt))


def test_pad_wait_writes_exactly_the_frames_needed():
    for fps in (30, 15):
        for need in range(1, 1500):
            assert bt.play_frames(bt.pad_seconds(need, fps, True), fps, True) == need
            assert bt.play_frames(bt.pad_seconds(need, fps, False), fps, False) == need


def test_window_from_the_environment():
    assert bt.window(3, {}) == (None, 0, None, None)
    assert bt.window(3, {bt.ENV: ""}) == (None, 0, None, None)
    assert bt.window(3, {bt.ENV: "2", bt.ENV_FROM: "417", bt.ENV_BUDGET: "60", bt.ENV_STOP: "s.json"}) == (2, 417, 60, "s.json")
    assert bt.window(3, {bt.ENV: "1"}) == (1, 0, None, None)
    with pytest.raises(ValueError):
        bt.window(3, {bt.ENV: "3"})
    with pytest.raises(ValueError):
        bt.window(3, {bt.ENV: "0", bt.ENV_BUDGET: "0"})


def test_action_per_play():
    assert bt.action(0, None, 0, 0, 0, None) == "draw"            # no window: the whole scene
    assert bt.action(0, 1, 0, 0, 0, 60) == "skip"                 # an earlier beat replays
    assert bt.action(1, 1, 400, 450, 0, 60) == "skip"             # before the chunk's first frame
    assert bt.action(1, 1, 450, 450, 0, 60) == "draw"
    assert bt.action(1, 1, 500, 450, 59, 60) == "draw"
    assert bt.action(1, 1, 511, 450, 61, 60) == "stop"            # budget used: stop at this play boundary
    assert bt.action(2, 1, 911, 450, 10, 60) == "stop"


# ---- a chunked render covers every frame once, in order ----------------------------------------------------------
def _plays(beats, anims, fps=30):
    """The plays of a scene as style.Timed issues them: each beat's animations (frame counts), then its closing
    wait in pieces of at most beats.PAD frames up to the beat's mark. [(beat, start frame, frames)]."""
    marks, out, f = bt.marks(beats, fps), [], 0
    for k, an in enumerate(anims):
        for n in an:
            out.append((k, f, n))
            f += n
        while f < marks[k + 1]:
            n = min(marks[k + 1] - f, bt.PAD)
            out.append((k, f, n))
            f += n
    return out


def _process(plays, only, start, budget):
    """One chunk process, by style.Timed's rules: (first frame drawn, frame where it stopped, beat done)."""
    drawn, first = 0, None
    for i, (k, f, n) in enumerate(plays):
        act = bt.action(k, only, f, start, drawn, budget)
        if act == "stop":
            return {"start": first, "stop": f, "done": False}
        if act == "draw":
            first = f if first is None else first
            drawn += n
            last_of_beat = i + 1 == len(plays) or plays[i + 1][0] != k
            if last_of_beat:
                return {"start": first, "stop": f + n, "done": True}
    raise AssertionError("beat never reached")


@pytest.mark.parametrize("budget", [1, 25, 60, 90, 10000])
def test_chunks_cover_every_frame_once_in_order(build, budget):
    beats = [13.35, 17.0, 15.175]                                  # SIdeaShort, the short cut's voice
    anims = [[24, 30, 42], [24, 42, 42, 24], [24, 30, 48, 24]]       # its plays, in frames
    plays = _plays(beats, anims)
    marks = bt.marks(beats, 30)
    spans = []
    for k in range(len(beats)):
        stops = build.chunk_loop(lambda j, start: _process(plays, k, start, budget))
        assert stops[-1]["done"] and not any(st["done"] for st in stops[:-1])
        for st in stops:
            assert st["stop"] - st["start"] <= max(budget, max(n for _, _, n in plays)) + max(n for _, _, n in plays)
        spans += [(st["start"], st["stop"]) for st in stops]
        assert stops[-1]["stop"] == marks[k + 1]
    assert spans[0][0] == 0 and spans[-1][1] == marks[-1]
    assert all(a[1] == b[0] for a, b in zip(spans, spans[1:]))     # no gap, no overlap


def test_chunk_loop_hands_the_stop_frame_to_the_next_chunk(build):
    seen = []

    def run(j, start):
        seen.append((j, start))
        return {"start": max(start, 400), "stop": max(start, 400) + 50, "done": j == 2}
    stops = build.chunk_loop(run)
    assert seen == [(0, 0), (1, 450), (2, 500)]
    assert [st["stop"] for st in stops] == [450, 500, 550]
    with pytest.raises(SystemExit, match="no progress"):
        build.chunk_loop(lambda j, start: {"start": start, "stop": start, "done": False})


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
    assert build.drawn_frames("x\nDRAWN 24\nDRAWN 54\nboom") == 54
    assert build.drawn_frames("") == 0


def test_join_plan(build):
    p = {"codec_name": "h264", "width": 426}
    marks = [0, 401, 911]
    ok = [[{"start": 0, "stop": 60, "done": False}, {"start": 60, "stop": 401, "done": True}],
          [{"start": 401, "stop": 911, "done": True}]]
    assert build.join_plan(ok, marks, [p, p, p]) == "copy"
    assert build.join_plan(ok, marks, [p, p, {**p, "width": 428}]) == "reencode"
    late = [ok[0][:1] + [{"start": 60, "stop": 402, "done": True}], [{"start": 402, "stop": 911, "done": True}]]
    assert build.join_plan(late, marks, [p] * 3) == "copy"                  # a frame late, caught up by the next beat
    for bad in ([ok[0], [{"start": 400, "stop": 911, "done": True}]],       # overlap
                [ok[0], [{"start": 402, "stop": 911, "done": True}]],       # gap
                [ok[0][:1], ok[1]],                                          # a beat's last chunk missing
                [ok[0]]):                                                    # a beat missing
        with pytest.raises(SystemExit):
            build.join_plan(bad, marks, [p] * 3)


# ---- the concat list ------------------------------------------------------------------------------------------
def test_concat_list_follows_beat_and_chunk_order(build):
    _use(build, "short")
    clips = [build.clip_path("SIdeaShort", k, j) for k in range(2) for j in range(2)]
    lines = build.concat_list(clips).splitlines()
    assert [l.split("'")[1] for l in lines] == [c.as_posix() for c in clips]
    assert [Path(l.split("'")[1]).name for l in lines] == ["SIdeaShort_b00_c00.mp4", "SIdeaShort_b00_c01.mp4",
                                                           "SIdeaShort_b01_c00.mp4", "SIdeaShort_b01_c01.mp4"]
    assert sorted(clips) == clips                                            # join() globs and sorts them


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


def test_share_texts_fills_this_qualitys_cache_from_other_cuts_and_qualities(build):
    """A text another cut or quality cached is copied in; empty SVGs (an interrupted render) and names this cache
    already has are left alone; a second call copies nothing."""
    _use(build, "short")
    build.QUALITY = "1080p"
    other_q = build.OUT / "media" / "240p" / "texts"
    other_cut = build.BUILD / "media" / "720p" / "texts"  # the summary cut works in BUILD itself
    mine = build.OUT / "media" / "1080p" / "texts"
    for d in (other_q, other_cut, mine):
        d.mkdir(parents=True)
    (other_q / "a.svg").write_bytes(b"<svg>a</svg>")
    (other_q / "empty.svg").write_bytes(b"")
    (other_q / "kept.svg").write_bytes(b"<svg>other</svg>")
    (other_cut / "b.svg").write_bytes(b"<svg>b</svg>")
    (mine / "kept.svg").write_bytes(b"<svg>mine</svg>")
    assert build.share_texts() == 2
    assert sorted(f.name for f in mine.glob("*.svg")) == ["a.svg", "b.svg", "kept.svg"]
    assert (mine / "a.svg").read_bytes() == b"<svg>a</svg>"
    assert (mine / "kept.svg").read_bytes() == b"<svg>mine</svg>"
    assert build.share_texts() == 0


def test_every_chunk_shares_the_text_cache_first(build):
    """run_chunk (inside render_beat) cleans and shares the cache before it starts Manim."""
    import inspect
    src = inspect.getsource(build.render_beat)
    assert src.index("clean_texts()") < src.index("share_texts()") < src.index("run_watched(")


def test_wrap_breaks_long_cues_at_the_most_balanced_space(build):
    """A cue over 56 characters becomes two lines, the longer as short as it can be: no word left alone on the
    second line, no first line wide enough to reach a scene's bottom labels (the M bar's, in the render of 4 Dec)."""
    assert build.wrap("That meter is our witness.") == "That meter is our witness."
    assert build.wrap("x" * 70) == "x" * 70  # one word: nothing to break
    cue8 = "From their own history, the silent customers should use M:"
    l1, l2 = build.wrap(cue8).split("\n")
    assert (l1, l2) == ("From their own history, the", "silent customers should use M:")
    for s in (cue8, "Every fifteen minutes, smart meters report what their customers used.",
              "If the power had been cut, R would be close to zero, and the evidence would point the other way.",
              "Between 0.03 and 0.97 the system does not decide: a person does."):
        lines = build.wrap(s).split("\n")
        assert len(lines) == 2 and " ".join(lines) == s
        assert max(map(len, lines)) <= 56 and all(" " in l for l in lines), lines
        words = s.split()
        best = min(max(len(" ".join(words[:i])), len(" ".join(words[i:]))) for i in range(1, len(words)))
        assert max(map(len, lines)) == best


def _overlay_filter(build, monkeypatch, tmp_path, call):
    from PIL import ImageFont
    font = ImageFont.load_default()  # no font files needed (they are downloaded, not tracked)
    monkeypatch.setattr(ImageFont, "truetype", lambda *a, **k: font)
    seen = []
    monkeypatch.setattr(build, "run", lambda cmd, **k: seen.append([str(c) for c in cmd]))
    monkeypatch.setattr(build, "ffmpeg", lambda: "ffmpeg")  # run is replaced: these tests need no ffmpeg (CI has none)
    call(tmp_path)
    (cmd,) = seen
    return cmd[cmd.index("-filter_complex") + 1]


def test_the_fast_approval_caption_ends_where_the_tamper_test_starts(build, monkeypatch, tmp_path):
    f = _overlay_filter(build, monkeypatch, tmp_path,
                        lambda w: build.overlay_console(10, 2, work=w, other_at=8, flag_end=5))
    assert "between(t,2.00,5.00)" in f and "fade=t=out:st=4.70:d=0.3" in f
    assert "enable='gte(t,8.00)'" in f  # the SIMULATED-only chips from the guard step, as before
    f = _overlay_filter(build, monkeypatch, tmp_path, lambda w: build.overlay_console(10, 2, work=w, other_at=8))
    assert "between(t,2.00,8.00)" in f  # no tamper mark: the caption ends at the guard step


def test_overlays_redraws_from_the_kept_take_and_its_marks(build, monkeypatch, tmp_path):
    (tmp_path / build.CONSOLE_MARKS).write_text(json.dumps(
        {"duration": 75.8, "flag_at": 49.4, "flag_end": 57.9, "other_at": 63.4}), encoding="utf8")
    f = _overlay_filter(build, monkeypatch, tmp_path, lambda w: build.overlays(w))
    assert "between(t,49.40,57.90)" in f and "gte(t,63.40)" in f
    with pytest.raises(SystemExit):
        build.overlays(tmp_path / "no_take_here")


def test_the_console_walk_keeps_the_marks_the_overlays_need(build):
    import inspect
    src = inspect.getsource(build.console)
    tamper = src[src.index("def tamper():"):src.index("def guard():")]
    assert tamper.index('flag["end"] = time.monotonic()') < tamper.index('click(pg.get_by_text("Tamper test")')
    assert "CONSOLE_MARKS" in src and "overlay_console(work=work, **om)" in src


def test_overlays_with_no_argument_redraws_every_kept_take_and_the_fallback_file(build, monkeypatch, tmp_path):
    _use(build, "short")
    marks = json.dumps({"duration": 70.0, "flag_at": 40.0, "flag_end": 48.0, "other_at": 55.0})
    fb = build.OUT / "fallback"
    fb.mkdir(parents=True)
    (fb / build.CONSOLE_MARKS).write_text(marks, encoding="utf8")
    drawn = []

    def fake_overlay(work, **m):
        drawn.append((work, m["flag_end"]))
        (work / "console.mp4").write_bytes(b"redrawn")
    monkeypatch.setattr(build, "overlay_console", fake_overlay)
    build.overlays()
    assert drawn == [(fb, 48.0)]  # the cut's own take has no marks: only the fallback
    assert build.fallback_file() == build.BUILD / "shahid_console_fallback.mp4"
    assert build.fallback_file().read_bytes() == b"redrawn"
    (build.OUT / build.CONSOLE_MARKS).write_text(marks, encoding="utf8")
    drawn.clear()
    build.overlays()
    assert [w for w, _ in drawn] == [build.OUT, fb]
    (fb / build.CONSOLE_MARKS).unlink()
    (build.OUT / build.CONSOLE_MARKS).unlink()
    with pytest.raises(SystemExit):
        build.overlays()


def test_the_explainer_loop_ends_at_the_verdict_before_the_guard_beat(build):
    _use(build, "explainer")
    beats = build.CUT["narration"]["S03Idea"]
    k = next(i for i, t in enumerate(beats) if "adds a guard" in t)  # the explainer has the guard beat
    durs = {"S01Hook": [5.0, 7.0], "S03Idea": [float(i + 1) for i in range(len(beats))]}
    a0, a1 = build.preview_window(durs, beats)
    idea = 12.0 - build.XFADE
    assert a0 == pytest.approx(idea + 1.0)  # the M and R bars
    assert a1 == pytest.approx(idea + sum(durs["S03Idea"][:k]))  # ends where the guard beat starts
    assert a1 < idea + sum(durs["S03Idea"])
    assert build.preview_window(durs, ["no guard"] * len(beats))[1] == pytest.approx(idea + sum(durs["S03Idea"]))


def test_no_scene_clears_the_simulated_tag():
    """A beat that clears the screen keeps the SIMULATED tag (Timed.clear_keep_tag): the guard card of S03Idea
    faded out every mobject, the tag included, and stood untagged in the explainer of 5 Dec."""
    bad = []
    for f in sorted((VIDEO / "scenes").glob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf8"))):
            if (isinstance(node, ast.ListComp) and "FadeOut" in ast.unparse(node.elt)
                    and "self.mobjects" in ast.unparse(node.generators[0].iter) and not node.generators[0].ifs):
                bad.append(f"{f.name}:{node.lineno}")
    assert not bad, f"FadeOut of every mobject, the tag included (use self.clear_keep_tag()): {bad}"
    assert "self.clear_keep_tag(" in (VIDEO / "scenes" / "s03_idea.py").read_text(encoding="utf8")
