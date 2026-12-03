"""Beat and chunk arithmetic shared by the scenes (style.Timed) and the build (build.py). No Manim import, so the
fast tests (video/test_beats.py) run in either environment.

A scene in beats renders in chunks: each Manim process draws at most a budget of frames of one beat, then stops.
The process for a chunk replays everything before it without drawing (Manim's skip path: every animation jumps
to its end state, no frame is written), keeps its own frame counter by Manim's frame rule so the clock is the
same in every process, draws from its start frame (a play boundary) until the budget is used or the beat ends,
and writes where it stopped to a small JSON file; the next process starts there. Every beat ends on a fixed
frame mark, so the chunk clips join end to end with no gap and no overlap.
"""
import os

import numpy as np

ENV = "SHAHID_BEAT"           # the beat this process draws; unset: the whole scene in one process
ENV_FROM = "SHAHID_FROM"      # first frame to draw (a play boundary of that beat); earlier plays are replayed
ENV_BUDGET = "SHAHID_BUDGET"  # frames to draw before stopping at the next play boundary
ENV_STOP = "SHAHID_STOP"      # JSON file where the process writes the frames it drew and where it stopped
LATE = 0.05                   # s an animation may outrun its beat before the build stops (the guard)
PAD = 30                      # frames per piece of a beat's closing wait, so a chunk can end inside a hold


def offsets(beats):
    """Start time of every beat in s (the cumulative beat lengths), and the scene's end as the last entry."""
    out, t = [0.0], 0.0
    for b in beats:
        t += b
        out.append(t)
    return out


def marks(beats, fps):
    """Frame index where every beat starts, and the scene's frame count as the last entry (half up)."""
    return [int(t * fps + 0.5) for t in offsets(beats)]


def frames(beats, fps):
    """Frames planned for every beat."""
    m = marks(beats, fps)
    return [b - a for a, b in zip(m, m[1:])]


def late(now, end):
    """Seconds by which the clock `now` has passed the beat end `end`, if beyond the guard; else 0."""
    over = now - end
    return over if over > LATE else 0.0


def play_frames(duration, fps, frozen):
    """Frames one play writes in Manim's Cairo renderer (manim 0.22.1): a frozen (static) wait writes
    int(duration / dt) frames (CairoRenderer.freeze_current_frame), any other play one frame per step of
    numpy.arange(0, duration, dt) (Scene.get_time_progression); dt = 1 / fps."""
    dt = 1 / fps
    return int(duration / dt) if frozen else len(np.arange(0, duration, dt))


def pad_seconds(need, fps, frozen):
    """The wait that writes exactly `need` frames (play_frames); Manim lifts a wait under one frame to one frame."""
    return max((need + 0.5) / fps if frozen else (need - 0.5) / fps, 1 / fps)


def action(k, only, start, from_frame, drawn, budget):
    """What the play about to start does in this process: 'skip' (replay, no frames), 'draw', or 'stop' (end the
    process before it). k: the play's beat; start: its first frame; only: the beat this process draws (None: all);
    from_frame: the first frame to draw; drawn: frames drawn so far; budget: frames to draw (None: no limit)."""
    if only is None:
        return "draw"
    if k < only or start < from_frame:
        return "skip"
    if k > only or (budget is not None and drawn >= budget):
        return "stop"
    return "draw"


def window(n_beats, env=None):
    """(beat, from_frame, budget, stop_file) of this process, from the environment; beat None: draw the whole
    scene. ValueError when the beat is out of range or the budget is not positive."""
    e = os.environ if env is None else env
    v = e.get(ENV, "").strip()
    if not v:
        return None, 0, None, None
    k = int(v)
    if not 0 <= k < n_beats:
        raise ValueError(f"{ENV}={k}: the scene has {n_beats} beats")
    budget = int(e[ENV_BUDGET]) if e.get(ENV_BUDGET, "").strip() else None
    if budget is not None and budget < 1:
        raise ValueError(f"{ENV_BUDGET} must be positive")
    return k, int(e.get(ENV_FROM, "").strip() or 0), budget, e.get(ENV_STOP) or None
