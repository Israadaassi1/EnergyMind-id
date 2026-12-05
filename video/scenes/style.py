"""Shared style for every scene: palette from ui/theme.py, Inter and JetBrains Mono, beat timing, and the
drawing helpers used by more than one scene (network, hypothesis curves, evidence-strength scale)."""
import json
import os
from pathlib import Path

import manimpango
import numpy as np
from manim import *
from manim.utils.exceptions import EndSceneEarlyException
from manim.utils.rate_functions import ease_out_cubic
from scipy import stats

import beats as bt
import glyphs as gl
from glyphs import pshow, r_label, two_dp  # noqa: F401  (the scenes use them)

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"

# palette: ui/theme.py tokens
BG, CARD, RAISED, BORDER, LINE = "#0b1220", "#111a2e", "#16233a", "#1e293b", "#334155"
TEXT, MUTED, FAINT = "#e2e8f0", "#94a3b8", "#64748b"
OUTAGE, COMMS, UNCERTAIN, OK = "#ef4444", "#3b82f6", "#f59e0b", "#34d399"

config.background_color = BG

for f in (BUILD / "fonts").rglob("*.ttf"):
    if f.name in ("Inter-Regular.ttf", "Inter-SemiBold.ttf", "Inter-Bold.ttf", "JetBrainsMono-Regular.ttf"):
        manimpango.register_font(str(f))
FONT, MONO = "Inter", "JetBrains Mono"
MARGIN = 0.6
TAG_GAP = 0.3  # least space between a header and the SIMULATED tag

# detector constants (results/detector_params.json: fitted.t_df, thresholds.bayes.abstain_band)
NU, BAND = 4, 0.03


def T(s, size=30, color=TEXT, weight=NORMAL, font=FONT):
    return Text(s, font=font, font_size=size, color=color, weight=weight)


_GLYPHS = {}


def glyph_set(size, color, weight, font, alphabet):
    """Glyph templates and metrics for one text style, built once per process: each character is laid out by
    Pango between two zeros, so its advance, left bearing and baseline come from the font itself."""
    key = (size, color, weight, font)
    have = _GLYPHS.setdefault(key, {"tmpl": {}, "metrics": None})

    def inked(m):
        return [x for x in m.submobjects if x.has_points()]
    if have["metrics"] is None:
        z = inked(T(gl.ZERO * 2, size, color, weight, font))
        sp = inked(T(gl.ZERO + " " + gl.ZERO, size, color, weight, font))
        adv0 = z[1].get_left()[0] - z[0].get_left()[0]
        have["metrics"] = {"adv": {}, "lsb": {}, "dy": {}, "space": sp[1].get_left()[0] - sp[0].get_left()[0] - adv0,
                           "adv0": adv0}
    met = have["metrics"]
    for c in alphabet:
        if c == " " or c in have["tmpl"]:
            continue
        g = inked(T(gl.ZERO + c + gl.ZERO, size, color, weight, font))
        if len(g) != 3:
            raise ValueError(f"glyph {c!r}: Pango laid out {len(g)} shapes")
        met["lsb"][c] = g[1].get_left()[0] - g[0].get_left()[0] - met["adv0"]
        met["adv"][c] = g[2].get_left()[0] - g[0].get_left()[0] - met["adv0"]
        met["dy"][c] = g[1].get_bottom()[1] - g[0].get_bottom()[1]
        have["tmpl"][c] = g[1].copy()
    return have["tmpl"], met


class LiveText(VGroup):
    """A label that changes every frame without a new Text per frame (glyphs.py): the glyphs of its alphabet are
    built once, a pool keeps one copy per (position, character), and the updater only shows, hides and moves them.
    text_fn gives the string (the same formatter as before), place positions the label (as the old
    always_redraw did with next_to or move_to).

    A glyph the label drops is made transparent as well as removed: during a play the renderer keeps drawing
    every mobject it listed when the play began, so a glyph only removed from the group stayed on screen until
    the play ended (the stray digits of the 240p render of 4 Dec, SIdeaShort beats 1 and 2). A glyph taken back
    gets its template's opacity again. Only glyphs that enter or leave are touched, so a fade of an unchanged
    label is not disturbed; no scene fades a label while its string changes."""

    def __init__(self, text_fn, place, size=30, color=TEXT, weight=NORMAL, font=FONT, alphabet=gl.NUMERIC):
        super().__init__()
        self.text_fn, self.place = text_fn, place
        self.tmpl, self.met = glyph_set(size, color, weight, font, alphabet)
        self.pool, self.shown = {}, None
        self.alpha = {c: (t.get_fill_opacity(), t.get_stroke_opacity()) for c, t in self.tmpl.items()}
        self.place(self.show(self.text_fn()))
        self.add_updater(lambda m: m.place(m.show(m.text_fn())))

    def show(self, s):
        if s == self.shown:
            return self
        glyphs, now = [], {id(g) for g in self.submobjects}
        for i, c, x, y in gl.layout(s, self.met):
            g = self.pool.get((i, c))
            if g is None:
                g = self.pool[(i, c)] = self.tmpl[c].copy()
            elif id(g) not in now:  # taken back from the pool: visible again
                g.set_fill(opacity=self.alpha[c][0]).set_stroke(opacity=self.alpha[c][1])
            g.shift([x - g.get_left()[0], y - g.get_bottom()[1], 0])
            glyphs.append(g)
        keep = {id(g) for g in glyphs}
        for g in self.submobjects:
            if id(g) not in keep:  # dropped: transparent, so a play that listed it draws nothing there
                g.set_fill(opacity=0).set_stroke(opacity=0)
        self.remove(*self.submobjects)
        self.add(*glyphs)  # laid out from the origin; place() moves the label right after
        self.shown = s
        return self


def chip(s, color=UNCERTAIN, size=18):
    t = T(s, size, color, weight=SEMIBOLD)
    box = RoundedRectangle(corner_radius=0.12, width=t.width + 0.4, height=t.height + 0.22,
                           stroke_color=color, stroke_width=2, fill_color=BG, fill_opacity=1)
    return VGroup(box, t.move_to(box))


def tag(s="SIMULATED", color=UNCERTAIN):
    """Amber outline chip, top-right. Marked, so Timed.clear_keep_tag() leaves it on screen."""
    t = chip(s, color).to_corner(UR, buff=MARGIN)
    t.is_tag = True
    return t


class Timed(Scene):
    """A scene in beats. Each beat lasts as long as its narration clip (video/build/durations.json,
    written by build.py); without it, the storyboard targets in DEFAULT are used.

    Rendered in chunks (scenes/beats.py, build.py): with SHAHID_BEAT=k, SHAHID_FROM=f and SHAHID_BUDGET=n the
    process draws at most about n frames of beat k from frame f on. Every play before that replays through
    Manim's skip path (no frame written; animations end in their final state, so the picture at the cut is the
    one a single long render shows). A frame counter kept by Manim's own frame rule sets the clock after every
    play, drawn or replayed, so every process has the same clock; the flow dots and the lower third read their
    phase from it. The process stops at a play boundary and writes where (SHAHID_STOP); the next one starts there."""
    DEFAULT = []
    SECTION = ""

    def setup(self):
        f = Path(os.environ.get("SHAHID_DURATIONS", BUILD / "durations.json"))  # a cut sets its own
        d = json.loads(f.read_text()).get(type(self).__name__) if f.exists() else None
        self.beats, self.k = d or self.DEFAULT, 0
        self.marks = bt.marks(self.beats, config.frame_rate)
        self.only, self.from_frame, self.budget, self.stopfile = bt.window(len(self.beats))
        self.fcount, self.drawn, self.first, self.stopped = 0, 0, None, False

    def drawing(self, on):
        """Draw frames (True) or replay without writing any (False). Manim's play() resets skip_animations from
        _original_skipping_status on every call, so both are set."""
        self.renderer._original_skipping_status = self.renderer.skip_animations = not on

    def play(self, *animations, **kwargs):
        fps, name = config.frame_rate, type(self).__name__
        act = bt.action(self.k, self.only, self.fcount, self.from_frame, self.drawn, self.budget)
        if act == "stop":
            self.stop(done=False)
        draw = act == "draw"
        self.drawing(draw)
        before = self.renderer.time
        super().play(*animations, **kwargs)
        n = bt.play_frames(self.duration, fps, self.is_current_animation_frozen_frame())
        if draw:
            wrote = int(round((self.renderer.time - before) * fps))
            if wrote != n:  # Manim's frame rule changed: the clocks of the chunks would disagree
                print(f"FRAMES {name} beat {self.k}: a play wrote {wrote} frames, the counter says {n}")
            self.first = self.fcount if self.first is None else self.first
            self.drawn += n
            print(f"DRAWN {self.drawn}", flush=True)  # read by the watcher, also when a chunk is stopped
        self.fcount += n
        self.renderer.time = self.fcount / fps

    def animated(self):
        """Whether a wait now redraws every frame, by Manim's own rule (Scene.should_update_mobjects)."""
        return bool(self.always_update_mobjects or self.updaters or
                    any(m.has_time_based_updater() for m in self.get_mobject_family_members()))

    def clear_keep_tag(self, run_time=0.8):
        """Fade out everything on screen but the SIMULATED tag (video/test_beats.py: no scene clears the tag)."""
        self.play(*[FadeOut(m) for m in list(self.mobjects) if not getattr(m, "is_tag", False)], run_time=run_time)

    def hold(self):
        """End the current beat: wait out what is left of it, to its end frame exactly, in pieces of at most
        beats.PAD frames so a chunk can end inside the wait."""
        fps, name = config.frame_rate, type(self).__name__
        end = self.marks[self.k + 1]
        over = bt.late(self.fcount / fps, end / fps)
        if over:  # build.py fails on this line: the voice would drift from the picture
            print(f"OVERRUN {name} beat {self.k}: {over:.2f} s")
        while self.fcount < end:
            was, n = self.fcount, min(end - self.fcount, bt.PAD)
            frozen = not self.animated()
            self.wait(bt.pad_seconds(n, fps, frozen), frozen_frame=frozen)
            if self.fcount <= was:
                raise RuntimeError(f"{name} beat {self.k}: a closing wait wrote no frame")
        if self.fcount != end:  # within the guard (a frame or so late): the next beat ends on its mark again
            print(f"FRAMES {name} beat {self.k}: ends at frame {self.fcount}, planned {end}")
        self.k += 1
        if self.only is not None and self.k == self.only + 1:
            self.stop(done=True)

    def stop(self, done):
        """End this process at a play boundary: write the frames drawn and where it stopped, end the scene."""
        if self.first is None:
            raise RuntimeError(f"{type(self).__name__} beat {self.only}: the chunk drew no frame")
        if self.stopfile:
            Path(self.stopfile).write_text(json.dumps({"beat": self.only, "start": self.first, "stop": self.fcount,
                                                       "done": done}), encoding="utf8")
        self.stopped = True
        raise EndSceneEarlyException()  # Manim ends the scene normally and writes the clip

    def tear_down(self):
        if self.only is None and self.k != len(self.beats):  # the hold() calls do not match the narration beats
            raise RuntimeError(f"{type(self).__name__}: {self.k} beats played, {len(self.beats)} expected")
        if self.only is not None and not self.stopped:
            raise RuntimeError(f"{type(self).__name__}: beat {self.only} was never reached")

    def caption(self, s, color=MUTED):
        """Header, top-left. One that would run into the SIMULATED tag (top-right) is scaled down to end `TAG_GAP`
        before it: the results header did, in the render of 4 Dec (test_layout.py)."""
        t = T(s, 24, color).to_corner(UL, buff=MARGIN)
        room = tag().get_left()[0] - TAG_GAP - t.get_left()[0]
        if t.width > room:
            t.scale_to_fit_width(room).to_corner(UL, buff=MARGIN)
        return t

    def lower_third(self):
        """Section title, bottom-left: a blue rule and the section name, faded in and out over 2.8 s. Its age is
        read from the scene clock, so a chunk that starts inside the fade continues it exactly."""
        rule = Rectangle(width=0.06, height=0.42, stroke_width=0, fill_color=COMMS, fill_opacity=1)
        name = T(self.SECTION, 24, MUTED).next_to(rule, RIGHT, buff=0.2)
        lt = VGroup(rule, name).to_corner(DL, buff=MARGIN)
        lt.t0 = self.time

        def fade(m, dt):
            age = self.time - m.t0
            m.set_opacity(max(0.0, min(1.0, (2.8 - age) / 0.4, age / 0.4)))
        lt.set_opacity(0).add_updater(fade)
        self.add(lt)
        return lt


def network():
    """Illustrative LV network: transformer, bus, five feeders, 54 meters (feeders 2 to 4, 34 meters, go silent)."""
    tr = VGroup(Circle(0.32, color=TEXT, stroke_width=3), Circle(0.32, color=TEXT, stroke_width=3).shift(RIGHT * 0.3))
    tr.move_to([-5.9, 0, 0])
    bus = Line([-5.25, 2.4, 0], [-5.25, -2.4, 0], color=LINE, stroke_width=3)
    feeders, meters = VGroup(), VGroup()
    for y, n in zip([2.4, 1.2, 0, -1.2, -2.4], [12, 12, 12, 10, 8]):
        feeders.add(Line([-5.25, y, 0], [-4.6 + 0.42 * n, y, 0], color=LINE, stroke_width=2))
        for i in range(n):
            meters.add(Circle(0.085, color=COMMS, stroke_width=2, fill_color=COMMS, fill_opacity=0.9)
                       .move_to([-4.6 + 0.42 * (i + 0.5), y, 0]))
    link = Line(tr.get_right(), [-5.25, 0, 0], color=LINE, stroke_width=3)
    return tr, VGroup(link, bus, feeders), meters


def flow_dots(scene, feeders, n=60, speed=0.35):
    """Energy dots running down the feeders, silent ones included. The phase is read from the scene clock
    (frames written so far), not summed from dt, so a beat drawn in its own process starts with every dot exactly
    where the previous beat left it. The updater keeps its dt argument: a time-based updater keeps waits animated."""
    dots = VGroup(*[Dot(radius=0.04, color=TEXT).set_opacity(0.7) for _ in range(n)])
    for j, d in enumerate(dots):
        d.f, d.a0 = feeders[j % 5], (j * 0.137) % 1
    t_add = scene.time

    def flow(grp, dt):
        t = scene.time - t_add
        for d in grp:
            d.move_to(d.f.point_from_proportion((d.a0 + speed * t) % 1))
    dots.add_updater(flow)
    return dots


SILENT = slice(12, 46)  # feeders 2, 3, 4: 12 + 12 + 10 = 34 meters


def silence(m):
    return m.set_fill(BG, 1).set_stroke(FAINT)


def pdf(x, mu, s):
    """Student-t density with the detector's degrees of freedom (shahid/detect.py score())."""
    return stats.t.pdf((np.asarray(x) - mu) / s, NU) / s


class Hypotheses(VGroup):
    """Axis in kWh with the two hypothesis curves, the R marker and the two heights at R,
    driven by trackers M, R, sO, sC."""

    def __init__(self, case, center=(-2.0, 0.9, 0)):
        super().__init__()
        self.P = {k: ValueTracker(v) for k, v in case.items()}
        g = self.g
        ax = self.ax = Axes(x_range=[-0.5, 5.5, 1], y_range=[0, 3.0, 1], x_length=8.2, y_length=3.6, tips=False,
                            axis_config={"color": LINE, "stroke_width": 2},
                            y_axis_config={"include_ticks": False}).move_to(center)
        ax.add(VGroup(*[T(str(i), 22, MUTED).next_to(ax.c2p(i, 0), DOWN, buff=0.18) for i in range(6)]))
        self.xl = T("kWh the witness sees", 18, FAINT).next_to(ax.x_axis, DOWN, buff=0.5).align_to(ax.x_axis, RIGHT)
        xs = np.linspace(-0.5, 5.5, 241)

        def curve(mu, sk, col):
            """Curve and its fill built straight from points: fast enough to redraw every frame."""
            pts = [ax.c2p(x, min(y, 3.0)) for x, y in zip(xs, pdf(xs, mu, g(sk)))]
            line = VMobject(stroke_color=col, stroke_width=3).set_points_as_corners(pts)
            fill = Polygon(ax.c2p(-0.5, 0), *pts, ax.c2p(5.5, 0), stroke_width=0, fill_color=col, fill_opacity=0.15)
            return VGroup(fill, line)
        top = 2.85
        self.out = always_redraw(lambda: curve(0, "sO", OUTAGE))
        self.com = always_redraw(lambda: curve(g("M"), "sC", COMMS))
        self.rx = always_redraw(lambda: DashedLine(ax.c2p(g("R"), 0), ax.c2p(g("R"), top), color=TEXT, stroke_width=2))
        self.rlab = LiveText(lambda: r_label(g("R")), lambda m: m.next_to(ax.c2p(g("R"), top), UP, buff=0.1), 22,
                             alphabet=gl.R_LABEL)
        self.do = always_redraw(lambda: Dot(ax.c2p(g("R"), pdf(g("R"), 0, g("sO"))), 0.09, color=OUTAGE))
        self.dc = always_redraw(lambda: Dot(ax.c2p(g("R"), pdf(g("R"), g("M"), g("sC"))), 0.09, color=COMMS))

    def g(self, k):
        return self.P[k].get_value()


def fraction(pos=(4.4, 1.6, 0)):
    """p = blue / (blue + red): the two curve heights at R."""
    num = Dot(radius=0.13, color=COMMS)
    den = VGroup(Dot(radius=0.13, color=COMMS), T("+", 30), Dot(radius=0.13, color=OUTAGE)).arrange(RIGHT, buff=0.15)
    bar = Line(LEFT * 0.75, RIGHT * 0.75, color=TEXT, stroke_width=3)
    return VGroup(T("p =", 34), VGroup(num, bar, den).arrange(DOWN, buff=0.18)).arrange(RIGHT, buff=0.3).move_to(pos)



class Scale(VGroup):
    """Evidence-strength scale 0..1 with the abstention band and a needle following tracker pt."""

    def __init__(self, pt, y=-2.55):
        super().__init__()
        sc = self.sc = NumberLine(x_range=[0, 1, 0.5], length=9.6, color=LINE, stroke_width=2).move_to([0, y, 0])
        sc.add(VGroup(*[T(s, 22, MUTED).next_to(sc.n2p(v), DOWN, buff=0.18) for s, v in [("0", 0), ("0.5", 0.5), ("1", 1)]]))
        self.band = Rectangle(width=sc.n2p(1 - BAND)[0] - sc.n2p(BAND)[0], height=0.42, stroke_width=0,
                              fill_color=UNCERTAIN, fill_opacity=0.22).move_to(sc.n2p(0.5))
        self.bl = T("between 0.03 and 0.97: a person decides", 22, UNCERTAIN).next_to(self.band, UP, buff=0.18)
        self.ends = VGroup(T("outage", 22, OUTAGE).next_to(sc.n2p(0), LEFT, buff=0.3),
                           T("data lost", 22, COMMS).next_to(sc.n2p(1), RIGHT, buff=0.3))
        self.needle = always_redraw(lambda: Triangle(color=TEXT, fill_opacity=1).scale(0.12).rotate(PI)
                                    .next_to(sc.n2p(pt.get_value()), UP, buff=0.02))


ITEMS = [("Phase 1 policy", 9.7992, MUTED), ("policy v1.2", 4.5505, COMMS)]  # ledger P11-09: rural2, fault-free year, 1% loss
PROMISE = 1.93                                                              # the submitted proposal's promise 1


def items_card(width=8.0):
    """Human items per transformer-day, Phase 1 policy against v1.2, with the promised level: v1.2 does not meet it.
    Each row is (bar, value, label); the label sits left of its bar, so the dashed promise line crosses only bars,
    and the note takes two lines, so the card keeps inside the margins (video/test_layout.py)."""
    k = width / ITEMS[0][1]
    rows = VGroup()
    for i, (lab, v, col) in enumerate(ITEMS):
        r = Rectangle(width=v * k, height=0.5, stroke_width=0, fill_color=col, fill_opacity=0.75)
        r.move_to(DOWN * 1.0 * i, aligned_edge=LEFT)
        rows.add(VGroup(r, T(f"{v:.1f}", 30, TEXT, SEMIBOLD).next_to(r, RIGHT, buff=0.2),
                        T(lab, 22, MUTED).next_to(r, LEFT, buff=0.3)))
    x = rows[0][0].get_left()[0] + PROMISE * k
    line = DashedLine([x, rows.get_top()[1] + 0.3, 0], [x, rows.get_bottom()[1] - 0.3, 0], color=UNCERTAIN, stroke_width=3)
    lab = T(f"promised {PROMISE}: not met", 20, UNCERTAIN).next_to(line, DOWN, buff=0.15)
    note = VGroup(T("items for a person per transformer-day · rural2, fault-free year, 1% loss", 20, FAINT),
                  T("0 real outages closed automatically", 20, FAINT)).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
    note.next_to(lab, DOWN, buff=0.4).align_to(rows, LEFT)
    return VGroup(rows, line, lab, note).move_to(ORIGIN)
