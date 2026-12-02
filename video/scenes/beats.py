"""Beat arithmetic shared by the scenes (style.Timed) and the build (build.py). No Manim import, so the fast
tests (video/test_beats.py) run in either environment.

A scene in beats is rendered one beat per process: the process for beat k replays beats 0..k-1 without drawing
(Manim's skip path: every animation jumps to its end state, no frame is written), sets the clock to the frame
where beat k starts, draws beat k, and stops. Every beat starts and ends on a fixed frame mark, so the beat clips
join end to end with no gap and no overlap.
"""
import os

ENV = "SHAHID_BEAT"   # the beat this process draws; unset: the whole scene in one process
LATE = 0.05           # s an animation may outrun its beat before the build stops (the guard)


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
    """Frames planned for every beat clip."""
    m = marks(beats, fps)
    return [b - a for a, b in zip(m, m[1:])]


def late(now, end):
    """Seconds by which the clock `now` has passed the beat end `end`, if beyond the guard; else 0."""
    over = now - end
    return over if over > LATE else 0.0


def pad_seconds(need, fps, frozen):
    """The wait that writes exactly `need` frames in Manim's Cairo renderer: a frozen (static) wait writes
    int(duration * fps) frames, an animated wait one frame per step of numpy.arange(0, duration, 1 / fps)."""
    return max((need + 0.5) / fps if frozen else (need - 0.5) / fps, 1 / fps)  # Manim lifts shorter waits to a frame


def selected(n_beats, env=None):
    """The beat this process draws (None: all of them), from SHAHID_BEAT. ValueError when out of range."""
    v = (os.environ if env is None else env).get(ENV, "").strip()
    if not v:
        return None
    k = int(v)
    if not 0 <= k < n_beats:
        raise ValueError(f"{ENV}={k}: the scene has {n_beats} beats")
    return k
