"""Labels that change every frame, without a new Text per frame. No Manim import: the fast tests use it.

A Manim Text is laid out by Pango, and a render that builds a new Text every frame grows native memory fast (a
number redrawn by always_redraw during a bar animation: video/QUEUE.md, "Known risk"). style.LiveText instead
builds each character's glyph once, measured from Pango's own layout of that character between two zeros
(advance, left bearing and baseline relative to '0'), and per frame only picks pre-built glyphs and moves them
to the positions computed here. The string shown is produced by the same formatter as before.
"""
import string

ZERO = string.digits[0]            # the reference glyph of the measurements (style.glyph_set)

NUMERIC = string.digits + ".-"     # f"{v:.2f}" and f"{v:.3f}" (the minus sign only for safety)
PSHOW = NUMERIC + "> "             # pshow(): "> 0.999" above 0.999
R_LABEL = NUMERIC + "R= "          # r_label(): "R = 3.93"


def two_dp(v):
    """A number with two decimals, as the bar labels showed it."""
    return f"{v:.2f}"


def pshow(p):
    """Never 1.000 on screen: above 0.999 it reads '> 0.999' (storyboard rule)."""
    return "> 0.999" if p > 0.999 else f"{p:.3f}"


def r_label(r):
    """The R marker's label on the hypothesis curves."""
    return f"R = {r:.2f}"


def layout(s, metrics):
    """Glyph positions for the string s: [(index in s, character, left edge x, bottom y)], spaces skipped.
    metrics: {'adv': {c: pen advance}, 'lsb': {c: left bearing minus that of '0'}, 'dy': {c: bottom minus the
    bottom of '0'}, 'space': advance of a space}. KeyError for a character without a glyph."""
    out, pen = [], 0.0
    for i, c in enumerate(s):
        if c == " ":
            pen += metrics["space"]
            continue
        out.append((i, c, pen + metrics["lsb"][c], metrics["dy"][c]))
        pen += metrics["adv"][c]
    return out
