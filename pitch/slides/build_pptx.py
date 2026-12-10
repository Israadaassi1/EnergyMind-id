"""Build pitch/slides/deck.pptx from pitch/deck.md (the checked source). Everything is SIMULATED.

Slide titles, tables and ledger ids are read from deck.md; the short slide sentences below are copied from it
and tests/test_deck.py checks that every number in the pptx text and notes occurs in deck.md.

Needs python-pptx and Pillow in a tools environment (not in requirements*.lock), see README.md:
    python pitch/slides/build_pptx.py [out.pptx]
"""
import re
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DECK_MD = ROOT / "pitch" / "deck.md"
SCRIPT_MD = ROOT / "pitch" / "speaker_script.md"
FOOTER = "SIMULATED, SimBench networks. No utility data."
FONT = "Calibri"

NAVY, INK, MUTED = RGBColor(0x14, 0x21, 0x3D), RGBColor(0x1F, 0x29, 0x37), RGBColor(0x5B, 0x65, 0x78)
AMBER, RED, TEAL = RGBColor(0xFC, 0xA3, 0x11), RGBColor(0xB3, 0x26, 0x1E), RGBColor(0x1B, 0x7F, 0x79)
WHITE, PAPER, TINT = RGBColor(255, 255, 255), RGBColor(0xF4, 0xF6, 0xFA), RGBColor(0xE4, 0xE9, 0xF2)
REDTINT, TEALTINT = RGBColor(0xFB, 0xE9, 0xE7), RGBColor(0xDF, 0xF1, 0xEF)

ID_RE = re.compile(r"\b[A-Z]{1,4}\d*-(?=[A-Za-z0-9]*\d)[A-Za-z0-9]+\b")
SECTIONS = {1: "PROJECT", 2: "PROJECT", 3: "PROJECT", 4: "PROJECT", 5: "RESULTS", 6: "RESULTS", 7: "DEMO",
            8: "RESULTS", 9: "RESULTS", 10: "RESULTS", 11: "IMPACT"}


# ---------------------------------------------------------------- source parsing
def parse_deck(text):
    """Return {n: dict(title, ids, tables)} for '## Slide n. title' sections of deck.md."""
    out = {}
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        m = re.match(r"Slide (\d+)\. (.*)", block)
        if not m:
            continue
        rows, tables = [], []
        for line in block.splitlines():
            if line.startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
            elif rows:
                tables.append(rows)
                rows = []
        if rows:
            tables.append(rows)
        ids = list(dict.fromkeys(ID_RE.findall(block)))
        out[int(m.group(1))] = dict(title=m.group(2).rstrip("."), ids=ids, tables=tables)
    return out


def speaker_paragraphs():
    """The spoken text of slides 1-10, in order: the body under each '### Slide N.' heading of speaker_script.md
    (since T25 the script is sectioned by headings; the earlier '---' separators are gone)."""
    text = SCRIPT_MD.read_text(encoding="utf8")
    parts = re.split(r"^### Slide (\d+)\..*$", text, flags=re.M)
    by_slide = {}
    for n, body in zip(parts[1::2], parts[2::2]):
        body = re.split(r"^#", body, maxsplit=1, flags=re.M)[0]  # stop at the next heading of any level
        by_slide[int(n)] = " ".join(body.split())
    missing = [n for n in range(1, 11) if not by_slide.get(n)]
    if missing:
        raise SystemExit(f"speaker_script.md: no text for slide(s) {missing}")
    return [by_slide[n] for n in range(1, 11)]


# ---------------------------------------------------------------- drawing helpers
def rgb_fill(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def box(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    rgb_fill(s, fill)
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def text(slide, x, y, w, h, runs, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         shape=None, italic=False, name=None, space_after=0):
    """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {bold,color,size}) runs."""
    if shape is None:
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        shape.name = name
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        for seg in ([(para, {})] if isinstance(para, str) else para):
            t, o = seg
            r = p.add_run()
            r.text = t
            f = r.font
            f.name, f.size = FONT, Pt(o.get("size", size))
            f.bold, f.italic = o.get("bold", bold), o.get("italic", italic)
            f.color.rgb = o.get("color", color)
    return shape


def card(slide, x, y, w, h, fill, paras, size=18, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name=None):
    s = box(slide, x, y, w, h, fill, MSO_SHAPE.ROUNDED_RECTANGLE, name)
    s.adjustments[0] = 0.06
    text(slide, 0, 0, 0, 0, paras, size, color, align=align, anchor=anchor, shape=s)
    s.text_frame.margin_left = s.text_frame.margin_right = Inches(0.2)
    return s


def sim_tag(slide, dark=False):
    s = box(slide, 11.2, 0.35, 1.7, 0.42, AMBER if dark else RED, MSO_SHAPE.ROUNDED_RECTANGLE, "SIMULATED tag")
    text(slide, 0, 0, 0, 0, "SIMULATED", 16, NAVY if dark else WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, shape=s)


def footer(slide, dark=False):
    c = RGBColor(0xC9, 0xD2, 0xE3) if dark else MUTED
    text(slide, 0.6, 7.05, 9.5, 0.32, FOOTER, 12, c, name="footer")
    tb = slide.shapes.add_textbox(Inches(12.0), Inches(7.05), Inches(0.8), Inches(0.32))
    tb.name = "slide number"
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    fld = etree.SubElement(p._p, qn("a:fld"), id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum")
    rpr = etree.SubElement(fld, qn("a:rPr"), lang="en-US", sz="1200")
    sf = etree.SubElement(rpr, qn("a:solidFill"))
    etree.SubElement(sf, qn("a:srgbClr"), val=str(c))
    etree.SubElement(rpr, qn("a:latin"), typeface=FONT)
    etree.SubElement(fld, qn("a:t")).text = "‹#›"


def new_slide(prs, n, title, dark=False, size=34):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = NAVY if dark else WHITE
    text(s, 0.6, 0.3, 4.0, 0.3, SECTIONS[n], 12, AMBER if dark else TEAL, True, name="section")
    if title:
        text(s, 0.6, 0.65, 10.4, 1.2, title, size, WHITE if dark else NAVY, True, anchor=MSO_ANCHOR.TOP, name="title")
    sim_tag(s, dark)
    footer(s, dark)
    return s


def picture(slide, path, x, y, w, h):
    """Place the image inside the w x h frame, keeping its aspect ratio."""
    iw, ih = Image.open(path).size
    k = min(w / iw, h / ih)
    pw, ph = iw * k, ih * k
    box(slide, x - 0.05, y - 0.05, w + 0.1, h + 0.1, TINT, name="figure frame")
    pic = slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    pic.name = "figure"
    pic._element.nvPicPr.cNvPr.set("descr", f"SIMULATED figure: {Path(path).name}")


def table(slide, rows, x, y, w, col_w, size=14, row_h=0.5, hi_col=None):
    gt = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    gt.name = "table"
    t = gt.table
    tblpr = gt._element.graphic.graphicData.tbl.tblPr
    for a in ("bandRow", "firstRow"):
        tblpr.set(a, "0")
    sid = tblpr.find(qn("a:tableStyleId"))
    if sid is not None:
        sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # no style, grid lines
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = NAVY if i == 0 else (PAPER if i % 2 == 0 else WHITE)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_left = c.margin_right = Inches(0.1)
            p = c.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            f = r.font
            f.name, f.size = FONT, Pt(size)
            f.bold = i == 0
            f.color.rgb = WHITE if i == 0 else INK
            if hi_col is not None and j == hi_col and i > 0:
                f.color.rgb, f.bold = RED, True
    return t


def notes(slide, ids, extra):
    tf = slide.notes_slide.notes_text_frame
    tf.text = (extra + "\n\n" if extra else "") + ("Ledger: " + ", ".join(ids) if ids else "Ledger: none")


# ---------------------------------------------------------------- slides
def build(out):
    src = parse_deck(DECK_MD.read_text(encoding="utf8"))
    say = speaker_paragraphs()
    say_for = {n: say[n - 1] for n in range(1, 11)}  # keyed by deck.md slide number; the demo slot has no paragraph
    fig_console = ROOT / "docs" / "figures" / "console_situation.png"
    fig_explainer = HERE / "explainer_still.png"
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    prs.core_properties.title = "SHAHID pitch deck (SIMULATED)"
    prs.core_properties.author = "SHAHID team"

    # ---- 1 hook
    s = new_slide(prs, 1, src[1]["title"], dark=True, size=40)
    s.shapes[1].width, s.shapes[1].height = Inches(5.2), Inches(2.8)
    text(s, 0.6, 3.6, 5.2, 1.0, "Crew or data fix?", 44, AMBER, True, name="question")
    picture(s, fig_console, 6.3, 1.4, 6.5, 4.06)
    text(s, 6.3, 5.65, 6.5, 0.4, "Console Situation view, SIMULATED replay", 14, RGBColor(0xC9, 0xD2, 0xE3))
    notes(s, src[1]["ids"], say_for[1])

    # ---- 2 cost of a wrong call
    s = new_slide(prs, 2, src[2]["title"])
    card(s, 0.6, 2.0, 5.9, 2.2, REDTINT, [[("Called an outage, only data was lost:", {"bold": True, "color": RED})],
                                           "a crew drives out for nothing."], 24, name="error 1")
    card(s, 6.83, 2.0, 5.9, 2.2, REDTINT, [[("Called a data fault, power was really lost:", {"bold": True, "color": RED})],
                                            "customers wait."], 24, name="error 2")
    text(s, 0.6, 4.6, 4.2, 1.0, "34.96 to 105.1 TND", 34, NAVY, True, name="cost number")
    text(s, 0.6, 5.3, 4.5, 0.9, "per crew visit, labour and diesel (ESTIMATE, design-choice crew; sourced prices, not a STEG figure)",
         14, MUTED)
    text(s, 5.6, 4.7, 7.1, 1.6, [[("The second error is the dangerous one.", {"bold": True})],
                                 "We count it separately as the missed-outage rate."], 22, INK, space_after=6)
    notes(s, src[2]["ids"], say_for[2])

    # ---- 3 witness
    s = new_slide(prs, 3, src[3]["title"])
    text(s, 0.6, 1.9, 5.6, 4.6,
         ["R is the energy the transformer meter sees that no reporting meter explains.",
          "M is what the silent customers would normally use.",
          [("Power lost: R near zero. Only data lost: R near M.", {"bold": True, "color": TEAL})],
          [("Each hypothesis has a spread fitted on fault-free days.", {"size": 16, "color": MUTED})]],
         22, INK, space_after=14)
    picture(s, fig_explainer, 6.6, 1.9, 6.1, 3.43)
    text(s, 6.6, 5.5, 6.1, 0.4, "Explainer still, SIMULATED replay", 14, MUTED)
    notes(s, src[3]["ids"], say_for[3])

    # ---- 4 where the AI is
    s = new_slide(prs, 4, src[4]["title"], size=30)
    s.shapes[1].width = Inches(10.4)
    bx, by, bw = 1.2, 3.0, 10.9
    box(s, bx, by, bw, 0.28, TINT, name="scale")
    end = bw * 0.03 + 0.12  # drawn wider than 0.03 of the scale so it stays visible
    box(s, bx, by, end, 0.28, RED, name="decides low")
    box(s, bx + bw - end, by, end, 0.28, RED, name="decides high")
    text(s, bx - 0.3, by + 0.35, 0.8, 0.4, "0", 16, MUTED, align=PP_ALIGN.CENTER)
    text(s, bx + bw - 0.5, by + 0.35, 0.8, 0.4, "1", 16, MUTED, align=PP_ALIGN.CENTER)
    text(s, bx, by - 0.65, bw, 0.5, "Decides only within 0.03 of either end; a person decides in between", 20, INK, True,
         align=PP_ALIGN.CENTER)
    text(s, 0.6, 4.05, 6.0, 1.2, "The AI here is a fitted likelihood-ratio test with a rule to abstain. No black box.", 22,
         INK, True)
    card(s, 6.6, 4.0, 3.4, 1.6, REDTINT, [[("0.089 to 0.250", {"size": 28, "bold": True, "color": RED})],
                                           [("trained classifiers missed", {"size": 15})]], align=PP_ALIGN.CENTER)
    card(s, 10.2, 4.0, 2.6, 1.6, TEALTINT, [[("0.036", {"size": 30, "bold": True, "color": TEAL})],
                                             [("frozen test missed", {"size": 15})]], align=PP_ALIGN.CENTER)
    text(s, 6.6, 5.7, 6.2, 0.7, "Share of validation outages missed, same limits. Policy v1 detector, validation weeks.", 14, MUTED)
    notes(s, src[4]["ids"], say_for[4])

    # ---- 5 frozen v1
    s = new_slide(prs, 5, src[5]["title"], size=30)
    s.shapes[1].width = Inches(10.4)
    text(s, 0.6, 1.85, 12, 0.4, "Policy v1 (frozen Phase 1 method), test weeks, each run once.", 16, MUTED)
    table(s, src[5]["tables"][0], 0.6, 2.35, 12.1, [4.3, 1.2, 1.9, 1.3, 1.3, 2.1], size=15, row_h=0.5)
    text(s, 0.6, 5.0, 12.1, 1.2,
         [[("Safety line (post hoc, descriptive): ", {"bold": True}),
           ("pooled over the four networks not used for design, frozen v1 missed 2 of 391 outages "
            "(exact 95% interval 0.0006 to 0.0184) and made 0 false outages in 577 (0 to 0.0064). "
            "This describes the simulated event mix, not a field guarantee.", {})]], 16, INK)
    text(s, 0.6, 6.2, 12.1, 0.5, "Decided is the share of events the test settles. The rest, a person reviews.", 18, TEAL, True)
    notes(s, src[5]["ids"], say_for[5])

    # ---- 6 tested our own rule
    s = new_slide(prs, 6, src[6]["title"])
    text(s, 0.6, 1.8, 12, 0.4, "Real outages closed with no person, before and after (SIMULATED)", 16, MUTED)
    bars = [("v1: rule R3", 1.8, "0.9% to 1.8%", RED), ("v1 under 10 kW load-shaped unmetered energy", 24.1, "24.1%", RED),
            ("v1.2 (console profile v1_2m)", 0.0, "0", TEAL)]
    for i, (lab, v, vl, col) in enumerate(bars):
        y = 2.35 + i * 0.7
        text(s, 0.6, y, 4.6, 0.5, lab, 16, INK, True, anchor=MSO_ANCHOR.MIDDLE)
        if v:
            box(s, 5.3, y + 0.06, 6.6 * v / 24.1, 0.38, col, name="bar")
        text(s, 5.3 + 6.6 * v / 24.1 + 0.05, y, 1.2 if v > 5 else 2.4, 0.5, vl, 18, col, True, anchor=MSO_ANCHOR.MIDDLE)
    box(s, 5.3, 2.3, 0.02, 2.1, MUTED, name="axis")
    card(s, 0.6, 4.65, 7.6, 1.55, REDTINT,
         [[("The price. ", {"bold": True, "color": RED}),
           ("The guard sends 2 to 11 genuine communication failures per family to a person that v1 closed. "
            "A misrouted outage still waits for the 8-hour re-check, median 8.0 h.", {})]], 16)
    card(s, 8.5, 4.65, 4.2, 1.55, TEALTINT,
         [[("v1.2 closes 0 real outages automatically", {"bold": True, "color": TEAL})],
          [("on all stored families and on six scenario-1 variant families", {"size": 14})]], 16)
    text(s, 0.6, 6.3, 12.1, 0.6, "v1 vs v1.2 (v1_2m is defined after stage B, development-only, first checked on variants). Now watch it work.",
         14, MUTED)
    notes(s, src[6]["ids"], say_for[6])

    # ---- demo slot
    s = new_slide(prs, 7, None, dark=True)
    text(s, 0.6, 2.2, 12.1, 1.6, "LIVE DEMO", 72, WHITE, True, PP_ALIGN.CENTER)
    text(s, 0.6, 3.9, 12.1, 0.8, "3:00, console, SIMULATED replay", 28, AMBER, True, PP_ALIGN.CENTER)
    text(s, 0.6, 4.9, 12.1, 1.0, ["Fallback: the recorded video at the marked point if the console fails.",
                                  "See pitch/demo_script.md."], 18, RGBColor(0xC9, 0xD2, 0xE3), align=PP_ALIGN.CENTER)
    notes(s, [], "Run the 3-minute demo, see pitch/demo_script.md. Switch to the recorded fallback video at the marked point if the console fails.")

    # ---- 7 promise
    s = new_slide(prs, 8, src[7]["title"])
    text(s, 0.6, 1.8, 12, 0.4, "Human items per transformer-day, fault-free year, 1% data loss", 16, MUTED)
    table(s, src[7]["tables"][0], 0.6, 2.35, 12.1, [3.7, 2.4, 2.4, 3.6], size=16, row_h=0.46)
    text(s, 0.6, 5.25, 12.1, 0.8,
         "On the variant networks v1_2m gives 4.9413 and 5.0806; a longer small-group watch of 1, 2, 4 h reaches 3.7131 on rural2, never 1.93.",
         16, MUTED)
    text(s, 0.6, 6.1, 12.1, 0.7, "Only the policy that lets real outages close with no person gets below 1.93. We did not ship it.",
         22, RED, True)
    notes(s, src[7]["ids"], say_for[7])

    # ---- 8 collective defense
    s = new_slide(prs, 9, src[8]["title"], size=30)
    s.shapes[1].width = Inches(10.4)
    card(s, 0.6, 2.0, 3.6, 1.3, TINT, [[("Stays local", {"bold": True})], [("readings, meter ids, topology", {"size": 15})]], 18,
         align=PP_ALIGN.CENTER)
    arrow = box(s, 2.1, 3.4, 0.6, 0.55, TEAL, MSO_SHAPE.DOWN_ARROW, "arrow")
    card(s, 0.6, 4.05, 3.6, 1.8, TEALTINT, [[("Travels", {"bold": True, "color": TEAL})],
                                             [("shape parameters, anonymous failure signatures", {"size": 15})],
                                             [("(PROPOSED, not built)", {"size": 14, "italic": True})]], 18, align=PP_ALIGN.CENTER)
    rows = [r[:2] for r in src[8]["tables"][0]]
    table(s, rows, 4.6, 2.0, 8.1, [4.3, 3.8], size=14, row_h=0.64)
    text(s, 0.6, 6.4, 12.1, 0.6, "We claim no robustness at half the peers.", 22, RED, True)
    notes(s, src[8]["ids"], say_for[8])

    # ---- 9 limits
    s = new_slide(prs, 10, src[9]["title"])
    text(s, 0.6, 1.8, 12, 0.4, "Policy v1 unless stated", 16, MUTED)
    table(s, [r[:2] for r in src[9]["tables"][0]], 0.6, 2.3, 12.1, [3.9, 8.2], size=16, row_h=0.68)
    text(s, 0.6, 5.9, 12.1, 0.9, "No STEG data. No operator has used the console. The Tunisia facts are sourced secondary press reports.",
         18, INK, True)
    notes(s, src[9]["ids"], say_for[9])

    # ---- 10 ask
    s = new_slide(prs, 11, src[10]["title"], dark=True, size=32)
    s.shapes[1].width = Inches(10.4)
    for i, lab in enumerate(["a transformer meter", "quarter-hour readings", "a human on every dispatch"]):
        card(s, 0.6, 1.95 + i * 1.0, 4.4, 0.85, RGBColor(0x24, 0x35, 0x5C), [[(lab, {"bold": True, "color": WHITE})]], 20)
    text(s, 5.4, 1.9, 7.3, 0.5, "Operator review, 149-substation district, 5 min per item", 16, RGBColor(0xC9, 0xD2, 0xE3))
    text(s, 5.4, 2.4, 3.6, 0.7, "120486.23 TND", 30, AMBER, True)
    text(s, 5.4, 3.0, 3.6, 0.7, "per district-year, v1", 16, WHITE)
    text(s, 9.1, 2.4, 3.6, 0.7, "55951.44 TND", 30, AMBER, True)
    text(s, 9.1, 3.0, 3.6, 0.7, "per district-year, policy v1.2", 16, WHITE)
    text(s, 5.4, 3.55, 7.3, 0.7, "121.7 h per day under the Phase 1 table, legal minimum wage, rural2 rates; semiurb4 rates give 22138.69 TND for v1.2. "
         "ESTIMATE on simulated rates, not STEG prices.", 14, RGBColor(0xC9, 0xD2, 0xE3))
    card(s, 0.6, 5.1, 12.1, 1.15, AMBER,
         [[("Ask: ", {"bold": True, "color": NAVY}),
           ("Tell us whether LV-side transformer meters exist in your substations. That one answer decides if this works.", {"color": NAVY})],
          [("Nothing here has been validated by STEG.", {"size": 14, "color": NAVY})]], 20)
    text(s, 0.6, 6.4, 12.1, 0.5, "When the meters go quiet, the transformer still talks.", 24, WHITE, True, PP_ALIGN.CENTER)
    notes(s, src[10]["ids"], say_for[10])

    prs.save(out)
    return out


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "deck.pptx"
    print(build(dest))
