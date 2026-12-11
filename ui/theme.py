"""Design tokens, formatters and the one stylesheet of the operator console.

Neon-dark skin on the ISA-101 principle: surfaces carry no hue (one blue-grey background with a slight gradient,
translucent cards over it), and saturation marks state only: outage rose, uncertain amber, communication failure
cyan, verified chain mint. Cyan is also the one interaction colour (selection, focus, primary actions); a verdict
always carries its glyph and left edge as well, so no state is told by hue alone. Glow is layered low-alpha shadow,
strongest on the selected verdict card, softer on KPI tiles, faintest on chips.

Every numeral on screen goes through the fmt_* functions below (checked by tests/test_ui_panels.py).
Fonts: Inter and JetBrains Mono come from .streamlit/config.toml (the only route to native widgets, tables and
charts); the stacks below repeat them with a system fallback for the console's own HTML.
"""
import math

import altair as alt
import pandas as pd

# surfaces and text (background kept; text tokens checked for WCAG AA on every surface, see ui/README.md)
BG, CARD, RAISED, BORDER, HOVER = "#0b1220", "#111a2e", "#16233a", "#1e293b", "#1c2a42"
TEXT, MUTED, FAINT = "#e8edf7", "#9aa7bf", "#8592a8"
OK = "#34d399"  # ONLY for "chain intact" and verified states
ACCENT = "#22d3ee"  # the one interaction colour (selection, focus, primary actions); also the communication-failure hue
COLORS = {"OUTAGE": "#fb7185", "UNCERTAIN": "#fbbf24", "COMMS_FAILURE": ACCENT,
          "UNSUPPORTED": "#a8b3c7", "UPSTREAM": "#a8b3c7",  # T29: no verdict is given; neutral, never a cause colour
          "REPORTING": FAINT, "PV": "#a3e635", "LINE": "#334155", "TRANSFORMER": TEXT, "ABSTAIN": "#475569"}
VERDICTS = ("OUTAGE", "UNCERTAIN", "COMMS_FAILURE")
SHORT = {"OUTAGE": "Outage", "UNCERTAIN": "Uncertain", "COMMS_FAILURE": "Comms failure",
         "UNSUPPORTED": "Unsupported", "UPSTREAM": "Upstream item"}
TABS = {"OUTAGE": "Outages awaiting approval", "UNCERTAIN": "Uncertain", "COMMS_FAILURE": "Comms unconfirmed",
        "PROVISIONAL": "Provisional (re-check pending)", "AUDIT": "Audit sample", "SUPERVISOR": "Escalated to supervisor",
        "METER_HEALTH": "Meter health", "PLANNED": "Planned work (inform only)", "FLAGS": "Runtime flags"}
LABELS = TABS
ICONS = {"OUTAGE": ":material/power_off:", "UNCERTAIN": ":material/help:",
         "COMMS_FAILURE": ":material/signal_wifi_off:", "PROVISIONAL": ":material/hourglass_top:", "AUDIT": ":material/fact_check:",
         "SUPERVISOR": ":material/supervisor_account:", "METER_HEALTH": ":material/electric_meter:",
         "PLANNED": ":material/event_note:", "FLAGS": ":material/flag:"}
GLYPH = {"OUTAGE": "power_off", "UNCERTAIN": "help", "COMMS_FAILURE": "signal_wifi_off",
         "UNSUPPORTED": "block", "UPSTREAM": "electric_bolt"}  # Material Symbols names
BANNER = "SIMULATED DATA — Phase 1/2 prototype, not a deployed system."
VIEWS = {"Situation": ":material/dashboard:", "Queues": ":material/inbox:", "Network": ":material/hub:",
         "Trace": ":material/show_chart:", "Audit": ":material/receipt_long:", "Trust": ":material/shield_person:",
         "Collective": ":material/share:"}

# Delta direction per KPI tile: "inverse" = an increase is bad (shown red), "normal" = an increase is
# good (green). Comparator for every delta: the same replay one hour (4 intervals) earlier.
DELTA = {"OUTAGE": "inverse", "UNCERTAIN": "inverse", "COMMS_FAILURE": "inverse", "reporting": "normal"}
DELTA_BACK = 4  # intervals

# type: one variable sans for everything, a mono only for timestamps, hashes and probabilities
FONT_SANS = "Inter, 'Segoe UI', system-ui, -apple-system, Roboto, 'Helvetica Neue', Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', ui-monospace, 'Cascadia Mono', Consolas, monospace"

# charts (Altair): quiet grid, no domain lines or ticks, labels on FAINT, rounded line ends; colours per class from COLORS
GRID = "rgba(148,163,184,0.07)"
AXIS = {"gridColor": GRID, "gridWidth": 1, "domain": False, "ticks": False, "labelColor": FAINT, "titleColor": FAINT,
        "titleFontWeight": 400, "labelFontSize": 11, "titleFontSize": 11, "labelPadding": 8, "titlePadding": 10}
ROUND = {"strokeCap": "round", "strokeJoin": "round"}
SMOOTH = {"interpolate": "monotone"}  # lines and areas between the 15-min samples: no overshoot past a sample
HALO = {"stroke": BG, "strokeWidth": 1}  # verdict points stay legible over a gradient fill


def fade(hex_colour, alpha):
    """A palette colour at a given opacity (shades between the tokens, never a new hue)."""
    h = hex_colour.lstrip("#")
    return "rgba(" + ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + "," + str(alpha) + ")"


def gradient(colour, top=0.16, bottom=0.0):
    """Vertical Vega-Lite gradient of one palette colour, for the fill under or between lines."""
    return {"gradient": "linear", "x1": 1, "x2": 1, "y1": 0, "y2": 1,
            "stops": [{"offset": 0, "color": fade(colour, top)}, {"offset": 1, "color": fade(colour, bottom)}]}


def chart_base(chart):
    """The shared frame of every chart, applied to the top-level chart only (a layer's parts take no config):
    transparent background, no view border, the quiet axes above."""
    return (chart.configure(background="transparent")
            .configure_view(stroke=None)
            .configure_axis(**AXIS))


def ring(share, colour, text=None, size=116):
    """The one ring of the console, for a share only (abstention on Situation): a dim
    track, the value arc over a soft copy of itself (its glow), and an optional centre text shown as given
    (format it with fmt_* first). A missing share draws the track alone."""
    s = size / 116
    inner, outer = 41 * s, 51 * s
    th = alt.Theta("t:Q", scale=alt.Scale(domain=[0, 1]), stack=False)
    fg = alt.Chart(pd.DataFrame({"t": [0 if share is None else share]}))
    ch = (alt.Chart(pd.DataFrame({"t": [1.0]})).mark_arc(innerRadius=inner, outerRadius=outer, color=fade(TEXT, 0.07),
                                                         theta=0, theta2=6.2832).encode()
          + fg.mark_arc(innerRadius=38 * s, outerRadius=54 * s, cornerRadius=8 * s, color=colour, opacity=0.16).encode(theta=th)
          + fg.mark_arc(innerRadius=inner, outerRadius=outer, cornerRadius=6 * s, color=colour).encode(theta=th))
    if text is not None:
        ch += alt.Chart(pd.DataFrame({"s": [text]})).mark_text(fontSize=20, fontWeight=600, color=TEXT).encode(text="s:N")
    return chart_base(ch.properties(height=size, width=size, padding=0))  # no inner padding: the glow arc stays inside


# ---- formatters --------------------------------------------------------------------------------------------
def _ok(x):
    return x is not None and not (isinstance(x, float) and math.isnan(x))


def fmt_kwh(x, unit=True, signed=False):
    if not _ok(x):
        return "—"
    s = f"{x:+.2f}" if signed else f"{x:.2f}"
    return f"{s} kWh" if unit else s


def fmt_p(x):
    """Three decimals; the ends read '>0.999' and '<0.001', never a rounded 1.000 or 0.000 (one rule, shared
    with the explanation text in shahid/explain.py); a missing or out-of-range value reads '—'."""
    from shahid.explain import shown_p
    return shown_p(x) if _ok(x) else "—"


def fmt_hm(t):
    """24-hour HH:MM of a timestamp, an ISO string or an interval index of the day."""
    if isinstance(t, (int,)) and not isinstance(t, bool):
        return f"{(t * 15) // 60:02d}:{(t * 15) % 60:02d}"
    return pd.Timestamp(t).strftime("%H:%M")


def fmt_pct(x, n=None):
    """'43%' or, with a denominator n, '43% (3 of 7)' where x is the count."""
    if n is None:
        return f"{100 * x:.0f}%" if _ok(x) else "—"
    return f"{100 * x / n:.0f}% ({x} of {n})" if n else "—"


def fmt_int(x, unit=""):
    if not _ok(x):
        return "—"
    return f"{int(x)}{(' ' + unit) if unit else ''}"


def fmt_num(x, dp=2):
    return f"{x:.{dp}f}" if _ok(x) else "—"


def fmt_signed(x, unit=""):
    return f"{int(x):+d}{(' ' + unit) if unit else ''}" if _ok(x) else "—"


# ---- small HTML pieces (classes from CSS below) ------------------------------------------------------------
def chip(text, kind="", title=""):
    return f'<span class="chip {kind}" title="{title}">{text}</span>'


def icon(name, color=MUTED, size=18):
    return f'<span class="msym" style="color:{color};font-size:{size}px">{name}</span>'


def tile(name, color=MUTED, size=18):
    """A Material Symbols icon on the shared 30 px rounded tile."""
    return f'<span class="tile">{icon(name, color, size)}</span>'


def mono(text):
    """Monospaced figures: timestamps, hashes and probabilities only."""
    return f'<span class="mono">{text}</span>'


def section(title, glyph=None, count=None, note=""):
    """The one header of every card and panel: icon tile, title, optional count chip, hairline rule, and an
    optional note line under it. `count` is shown as given: format it with fmt_* first."""
    return ('<div class="sec">' + (tile(glyph) if glyph else "") + f'<span class="sec-title">{title}</span>'
            + (chip(count, "chip-count") if count is not None else "") + '<span class="sec-rule"></span></div>'
            + (f'<div class="sec-note">{note}</div>' if note else ""))


def empty_state(glyph, title, note=""):
    """An empty card body in the card's own style: neutral tile, one bold line, an optional note."""
    return (f'<div class="empty">{tile(glyph, FAINT)}<div><b>{title}</b>'
            + (f'<span class="note">{note}</span>' if note else "") + "</div></div>")


# ---- the one stylesheet ------------------------------------------------------------------------------------
# Every rule is scoped to an st.key class (div[class*="st-key-..."]) or to the console's own HTML classes. The few
# surfaces that take no key (app background, header, sidebar, tabs, tables, pop-overs) use Streamlit's data-testid.
def _rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


_ROOT = (":root{"
         f"--bg:{BG};--card:{CARD};--raised:{RAISED};--border:{BORDER};--hover:{HOVER};"
         f"--text:{TEXT};--muted:{MUTED};--faint:{FAINT};--ok:{OK};--accent:{ACCENT};"
         f"--outage:{COLORS['OUTAGE']};--uncertain:{COLORS['UNCERTAIN']};--comms:{COLORS['COMMS_FAILURE']};"
         f"--neutral:{COLORS['UNSUPPORTED']};--line:{COLORS['LINE']};"
         f"--outage-rgb:{_rgb(COLORS['OUTAGE'])};--uncertain-rgb:{_rgb(COLORS['UNCERTAIN'])};"
         f"--comms-rgb:{_rgb(COLORS['COMMS_FAILURE'])};--ok-rgb:{_rgb(OK)};--accent-rgb:{_rgb(ACCENT)};"
         f"--text-rgb:{_rgb(TEXT)};--slate-rgb:148,163,184;"
         f"--font-sans:{FONT_SANS};--font-mono:{FONT_MONO};"
         # type scale: nothing under 11 px; uppercase labels loose, large numerals tight
         "--fs-display:34px;--fs-h1:26px;--fs-h2:15px;--fs-body:13px;--fs-sub:12px;--fs-label:11px;--fs-mono:12px;"
         "--track-tight:-.025em;--track-label:.09em;"
         "--r-card:16px;--r-ctl:12px;--r-tile:8px;"
         # surfaces: the background with a slight gradient of its own shade; translucent cards over it (no blur);
         # glass with blur only where content moves beneath (top bar, sidebar, pop-overs)
         f"--canvas:radial-gradient(1200px 520px at 16% -12%,rgba(22,35,58,.62) 0%,rgba(11,18,32,0) 62%),"
         f"linear-gradient(168deg,#0e172a 0%,{BG} 48%,#090f1a 100%);"
         "--card-fill:linear-gradient(180deg,rgba(22,35,58,.58) 0%,rgba(17,26,46,.50) 100%);"
         "--card-edge:rgba(148,163,184,.10);--ctl-fill:rgba(22,35,58,.52);"
         "--glass:rgba(17,26,46,.72);--glass-edge:rgba(255,255,255,.08);--blur:blur(14px) saturate(140%);"
         # elevation, three levels (card, raised control, overlay); each with the 1 px top highlight
         "--elev-1:inset 0 1px 0 rgba(255,255,255,.05),0 1px 2px rgba(0,0,0,.35);"
         "--elev-2:inset 0 1px 0 rgba(255,255,255,.06),0 2px 4px rgba(0,0,0,.22),0 12px 26px -14px rgba(0,0,0,.70);"
         "--elev-3:inset 0 1px 0 rgba(255,255,255,.08),0 4px 10px rgba(0,0,0,.28),0 22px 48px -16px rgba(0,0,0,.78);"
         # neon: hairline + near bloom + far bloom; "-2" is the hover step
         + "".join(f"--glow-{n}:0 0 0 1px rgba(var(--{n}-rgb),.35),0 0 12px -2px rgba(var(--{n}-rgb),.28),"
                   f"0 0 36px -8px rgba(var(--{n}-rgb),.22);"
                   f"--glow-{n}-2:0 0 0 1px rgba(var(--{n}-rgb),.48),0 0 14px -2px rgba(var(--{n}-rgb),.38),"
                   f"0 0 44px -8px rgba(var(--{n}-rgb),.30);"
                   for n in ("outage", "uncertain", "comms", "ok", "accent"))
         + "}")

_SHEET = """
/* ---- canvas and type ------------------------------------------------------------------------------------------- */
.stApp{background:var(--canvas);background-attachment:fixed}
.stHtml{font-family:var(--font-sans)}
.block-container{padding-top:3.2rem;padding-bottom:1.5rem;max-width:100%}
header[data-testid="stHeader"]{background:transparent;pointer-events:none}header[data-testid="stHeader"] *{pointer-events:auto}
[data-testid="stMetricValue"],[data-testid="stMetricDelta"],.hero-num,.vm b,.probrow b,.meta-strip b,.chip,.railcard,
.kpi-sub,td{font-variant-numeric:tabular-nums}
.msym{font-family:'Material Symbols Rounded';font-weight:400;line-height:1;vertical-align:middle;display:inline-block}
.mono,.clock{font-family:var(--font-mono);font-size:var(--fs-mono);font-variant-numeric:tabular-nums;letter-spacing:0}
.micro{font-size:var(--fs-label);font-weight:600;text-transform:uppercase;letter-spacing:var(--track-label);
 color:var(--faint);margin:0 0 6px 0;line-height:1.3}
.kpi-sub{font-size:var(--fs-sub);color:var(--muted);margin-top:-2px;line-height:1.45}
.unit{font-size:var(--fs-sub);color:var(--muted);font-weight:450;margin-left:4px;letter-spacing:0}
.hero-num{font-size:var(--fs-h1);font-weight:650;letter-spacing:var(--track-tight);color:var(--text);line-height:1.1;margin-top:2px}
.railcard{font-size:var(--fs-body);color:var(--text);line-height:1.5}
.card-title{font-size:var(--fs-h2);font-weight:650;color:var(--text);letter-spacing:-.005em;line-height:1.3}
.shows{margin:0 0 6px 0;padding-left:16px;font-size:var(--fs-sub);color:var(--muted)}.shows li{margin:2px 0}

/* ---- section header: icon tile, title, count chip, hairline rule ----------------------------------------------- */
.sec{display:flex;align-items:center;gap:10px;min-height:30px;margin:0 0 12px 0}
.sec-title{flex:0 1 auto;min-width:0;font-size:var(--fs-h2);font-weight:600;color:var(--text);letter-spacing:-.005em;line-height:1.3}
.sec-rule{flex:1 1 24px;min-width:16px;height:1px;background:linear-gradient(90deg,rgba(var(--slate-rgb),.24) 0%,rgba(var(--slate-rgb),0) 100%)}
.sec-note{font-size:var(--fs-sub);color:var(--muted);margin:-8px 0 12px 40px;line-height:1.45}
.sec .chip{margin:0}

/* ---- icon tile (30 px) and empty states ------------------------------------------------------------------------- */
.tile{flex:none;width:30px;height:30px;border-radius:var(--r-tile);display:inline-flex;align-items:center;justify-content:center;
 background:linear-gradient(180deg,var(--hover),var(--raised));box-shadow:inset 0 1px 0 rgba(255,255,255,.06),0 0 0 1px rgba(var(--slate-rgb),.12)}
.tile .msym{line-height:1}
.empty{display:flex;align-items:flex-start;gap:12px;padding:4px 2px}
.empty b{display:block;font-size:var(--fs-body);font-weight:600;color:var(--text);line-height:30px}
.empty .note{display:block;font-size:var(--fs-sub);color:var(--muted);margin-top:-4px;line-height:1.45}

/* ---- chips: the faintest glow ----------------------------------------------------------------------------------- */
.chip{display:inline-flex;align-items:center;gap:6px;min-height:22px;padding:1px 10px;border:1px solid rgba(var(--slate-rgb),.16);
 border-radius:999px;font-size:11px;font-weight:500;letter-spacing:.02em;color:var(--muted);background:rgba(22,35,58,.55);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.05);white-space:nowrap;margin:0 6px 4px 0}
.chip-active,.chip-count{border-color:rgba(var(--text-rgb),.22);color:var(--text)}
.chip-amber,.chip-UNCERTAIN{border-color:rgba(var(--uncertain-rgb),.55);color:var(--uncertain);background:rgba(var(--uncertain-rgb),.10);
 box-shadow:0 0 10px -4px rgba(var(--uncertain-rgb),.55)}
.chip-ok{border-color:rgba(var(--ok-rgb),.50);color:var(--ok);background:rgba(var(--ok-rgb),.09);box-shadow:0 0 10px -4px rgba(var(--ok-rgb),.50)}
.chip-bad,.chip-OUTAGE{border-color:rgba(var(--outage-rgb),.55);color:var(--outage);background:rgba(var(--outage-rgb),.10);
 box-shadow:0 0 10px -4px rgba(var(--outage-rgb),.55)}
.chip-COMMS_FAILURE{border-color:rgba(var(--comms-rgb),.55);color:var(--comms);background:rgba(var(--comms-rgb),.10);
 box-shadow:0 0 10px -4px rgba(var(--comms-rgb),.55)}
.chip-UNSUPPORTED,.chip-UPSTREAM{border-color:rgba(168,179,199,.6);color:var(--neutral);background:transparent}

/* ---- top bar (sticky glass) with the SIMULATED banner: amber, never toned down; the LINK chip breathes ------------ */
div[data-testid="stLayoutWrapper"]:has(>div.st-key-topbar){position:sticky;top:10px;z-index:100}
section[data-testid="stMain"]{scroll-padding-top:184px}
div.st-key-topbar{padding:10px 14px 8px;margin-bottom:4px;border-radius:var(--r-card);background:var(--glass);
 -webkit-backdrop-filter:var(--blur);backdrop-filter:var(--blur);border:1px solid var(--glass-edge);box-shadow:var(--elev-3)}
.topbar{display:flex;align-items:center;gap:6px;flex-wrap:wrap;min-height:34px}
.topbar .chip{margin-bottom:0}
.brand{display:inline-flex;align-items:center;gap:10px;margin-right:6px}
.mark{font-size:14px;font-weight:700;letter-spacing:.16em;color:var(--text)}
.clock{font-size:14px;color:var(--text);margin-right:6px}
.simline{display:flex;align-items:center;gap:8px;font-size:var(--fs-sub);font-weight:600;letter-spacing:.05em;
 color:var(--uncertain);margin-top:6px}
.simline::before{content:"";flex:none;width:7px;height:7px;border-radius:50%;background:var(--uncertain);
 box-shadow:0 0 0 3px rgba(var(--uncertain-rgb),.18),0 0 10px rgba(var(--uncertain-rgb),.75)}
div.st-key-topbar .chip-amber{font-weight:600;animation:sh-breathe 2.5s ease-in-out infinite}
@keyframes sh-breathe{0%,100%{box-shadow:0 0 0 1px rgba(var(--uncertain-rgb),.18),0 0 8px -3px rgba(var(--uncertain-rgb),.45)}
 50%{box-shadow:0 0 0 1px rgba(var(--uncertain-rgb),.40),0 0 16px -2px rgba(var(--uncertain-rgb),.65)}}
div.st-key-topbar [data-baseweb="input"]{border:1px solid rgba(var(--slate-rgb),.16);border-radius:10px;background:rgba(11,18,32,.55);
 box-shadow:inset 0 1px 2px rgba(0,0,0,.35);transition:border-color .18s ease-out,box-shadow .18s ease-out}
div.st-key-topbar [data-baseweb="input"]:focus-within{border-color:rgba(var(--accent-rgb),.6);
 box-shadow:0 0 0 1px rgba(var(--accent-rgb),.22),0 0 14px -4px rgba(var(--accent-rgb),.45)}
.avatar{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:50%;
 font-size:11px;font-weight:600;letter-spacing:.04em;color:var(--text);background:linear-gradient(180deg,var(--hover),var(--raised));
 box-shadow:inset 0 1px 0 rgba(255,255,255,.08),0 0 0 1px rgba(var(--slate-rgb),.16)}

/* ---- sidebar (glass) ---------------------------------------------------------------------------------------------- */
section[data-testid="stSidebar"]{background:var(--glass);-webkit-backdrop-filter:var(--blur);backdrop-filter:var(--blur);
 border-right:1px solid var(--glass-edge);box-shadow:var(--elev-2)}
section[data-testid="stSidebar"]>div,[data-testid="stSidebarContent"]{background:transparent}
section[data-testid="stSidebar"] [data-testid="stExpander"] details{border-radius:12px;border-color:rgba(var(--slate-rgb),.14);
 background:rgba(11,18,32,.35)}

/* ---- pop-overs, tooltips, dialogs and chart tooltips (glass) ------------------------------------------------------- */
div[data-baseweb="popover"]>div,[data-testid="stTooltipContent"],div[role="dialog"]{background:var(--glass)!important;
 -webkit-backdrop-filter:var(--blur);backdrop-filter:var(--blur);border:1px solid var(--glass-edge);border-radius:12px;box-shadow:var(--elev-3)}
div[data-baseweb="popover"] ul[role="listbox"]{background:transparent!important}
#vg-tooltip-element,.vg-tooltip{background:var(--glass)!important;-webkit-backdrop-filter:var(--blur);backdrop-filter:var(--blur);
 border:1px solid rgba(var(--accent-rgb),.35)!important;border-radius:10px!important;color:var(--text)!important;
 font-family:var(--font-sans)!important;font-size:12px!important;font-variant-numeric:tabular-nums;box-shadow:var(--elev-3)!important}
#vg-tooltip-element td.key,.vg-tooltip td.key{color:var(--muted)!important}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){
 div.st-key-topbar,section[data-testid="stSidebar"],div[data-baseweb="popover"]>div,[data-testid="stTooltipContent"],
 div[role="dialog"],#vg-tooltip-element,.vg-tooltip{background:var(--card)!important}}

/* ---- cards: translucent, no blur; the hero cards with a 1 px gradient border over an opaque fill -------------------- */
[data-testid="stVerticalBlockBorderWrapper"],div[class*="st-key-card"]{border-radius:var(--r-card)}
div[class*="st-key-card"]{background:var(--card-fill);border:1px solid var(--card-edge);padding:16px 18px;box-shadow:var(--elev-2)}
div[class*="st-key-card_hero_"]{border-color:transparent;box-shadow:var(--elev-3);transition:box-shadow .18s ease-out,border-color .18s ease-out;
 background:linear-gradient(180deg,#131f35 0%,#111a2e 100%) padding-box,
  linear-gradient(180deg,rgba(var(--text-rgb),.20) 0%,rgba(var(--text-rgb),.05) 40%,rgba(var(--slate-rgb),.12) 100%) border-box}
/* a decided verdict glows in its colour (the strongest glow on screen); a forming, unsupported or upstream card does not;
   the card's own chips do not glow on top of it */
div[class*="st-key-card_hero_OUTAGE"]:has(.chip-OUTAGE){background:linear-gradient(180deg,#131f35,#111a2e);
 border-color:rgba(var(--outage-rgb),.50);box-shadow:var(--glow-outage),var(--elev-3)}
div[class*="st-key-card_hero_OUTAGE"]:has(.chip-OUTAGE):hover{box-shadow:var(--glow-outage-2),var(--elev-3)}
div[class*="st-key-card_hero_UNCERTAIN"]:has(.chip-UNCERTAIN){background:linear-gradient(180deg,#131f35,#111a2e);
 border-color:rgba(var(--uncertain-rgb),.50);box-shadow:var(--glow-uncertain),var(--elev-3)}
div[class*="st-key-card_hero_UNCERTAIN"]:has(.chip-UNCERTAIN):hover{box-shadow:var(--glow-uncertain-2),var(--elev-3)}
div[class*="st-key-card_hero_COMMS_FAILURE"]:has(.chip-COMMS_FAILURE){background:linear-gradient(180deg,#131f35,#111a2e);
 border-color:rgba(var(--comms-rgb),.50);box-shadow:var(--glow-comms),var(--elev-3)}
div[class*="st-key-card_hero_COMMS_FAILURE"]:has(.chip-COMMS_FAILURE):hover{box-shadow:var(--glow-comms-2),var(--elev-3)}
div[class*="st-key-card_hero_"] .chip{box-shadow:none}
div[class*="st-key-card"] .stMarkdown p{font-size:var(--fs-body);line-height:1.55}
div[class*="st-key-card"] [data-testid="stAlert"]{border-radius:10px}
div[class*="st-key-card"] [data-testid="stAlert"] p{font-size:var(--fs-sub)}
.stApp svg.marks{background-color:transparent!important}
div[class*="st-key-card"] [data-testid="stSkeleton"]{border-radius:10px;
 background:linear-gradient(90deg,rgba(17,26,46,.6) 0%,rgba(28,42,66,.6) 50%,rgba(17,26,46,.6) 100%)}

/* ---- KPI tiles: a verdict left edge that glows outward, an 8% tint; the outage count is the view's one gradient numeral */
div[class*="st-key-kpi_"]{background:var(--card-fill);border:1px solid var(--card-edge);border-radius:14px;padding:12px 16px;
 gap:4px;box-shadow:var(--elev-2);scrollbar-width:none;transition:box-shadow .18s ease-out}
div[class*="st-key-kpi_"]::-webkit-scrollbar{display:none}
div.st-key-kpi_OUTAGE{border-left:3px solid var(--outage);
 background:linear-gradient(90deg,rgba(var(--outage-rgb),.08) 0%,rgba(var(--outage-rgb),0) 60%),var(--card-fill);
 box-shadow:-8px 0 24px -16px rgba(var(--outage-rgb),.95),var(--elev-2)}
div.st-key-kpi_OUTAGE:hover{box-shadow:-8px 0 28px -12px rgba(var(--outage-rgb),.95),var(--elev-2)}
div.st-key-kpi_UNCERTAIN{border-left:3px solid var(--uncertain);
 background:linear-gradient(90deg,rgba(var(--uncertain-rgb),.08) 0%,rgba(var(--uncertain-rgb),0) 60%),var(--card-fill);
 box-shadow:-8px 0 24px -16px rgba(var(--uncertain-rgb),.95),var(--elev-2)}
div.st-key-kpi_UNCERTAIN:hover{box-shadow:-8px 0 28px -12px rgba(var(--uncertain-rgb),.95),var(--elev-2)}
div.st-key-kpi_COMMS_FAILURE{border-left:3px solid var(--comms);
 background:linear-gradient(90deg,rgba(var(--comms-rgb),.08) 0%,rgba(var(--comms-rgb),0) 60%),var(--card-fill);
 box-shadow:-8px 0 24px -16px rgba(var(--comms-rgb),.95),var(--elev-2)}
div.st-key-kpi_COMMS_FAILURE:hover{box-shadow:-8px 0 28px -12px rgba(var(--comms-rgb),.95),var(--elev-2)}
div[class*="st-key-kpi_"] [data-testid="stMetric"]{padding:0;border:none;background:transparent}
div[class*="st-key-kpi_"] [data-testid="stMetricValue"]{font-size:clamp(24px,1.95vw,var(--fs-display));font-weight:650;
 letter-spacing:var(--track-tight);line-height:1.12;color:var(--text)}
div[class*="st-key-kpi_"] [data-testid="stMetricLabel"] p{font-size:var(--fs-label);font-weight:600;text-transform:uppercase;
 letter-spacing:var(--track-label);color:var(--faint)}
div.st-key-kpi_OUTAGE [data-testid="stMetricValue"] p{display:inline-block;background:linear-gradient(180deg,#ffffff 0%,var(--text) 45%,var(--muted) 100%);
 -webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 0 6px rgba(var(--text-rgb),.16))}

/* ---- primary buttons: a cyan outline that glows (white text on a cyan fill would fail contrast) -------------------- */
.stApp button[data-testid="stBaseButton-primary"]{background:rgba(var(--accent-rgb),.12);color:var(--accent);
 border:1px solid rgba(var(--accent-rgb),.50);box-shadow:0 0 12px -5px rgba(var(--accent-rgb),.55);
 transition:background-color .18s ease-out,border-color .18s ease-out,box-shadow .18s ease-out}
.stApp button[data-testid="stBaseButton-primary"]:hover,.stApp button[data-testid="stBaseButton-primary"]:focus-visible{
 background:rgba(var(--accent-rgb),.18);border-color:rgba(var(--accent-rgb),.70);color:var(--accent);box-shadow:var(--glow-accent)}
.stApp button[data-testid="stBaseButton-primary"] p{color:inherit}

/* ---- icon rail: 44 px targets; the active view in cyan with a glowing indicator; tooltips name each view ----------- */
div.st-key-rail{padding-top:2px}
div.st-key-rail button{position:relative;width:44px;height:44px;min-height:44px;padding:0;border-radius:12px;
 justify-content:center;border:1px solid transparent;transition:background-color .18s ease-out,box-shadow .18s ease-out,color .18s ease-out}
div.st-key-rail button [role="img"]{font-size:22px!important;vertical-align:middle!important}
div.st-key-rail button[kind="tertiary"]{color:var(--muted)}
div.st-key-rail button[kind="tertiary"]:hover{background:var(--hover);color:var(--text);border-color:rgba(var(--slate-rgb),.16);box-shadow:var(--elev-1)}
div.st-key-rail button[kind="primary"],div.st-key-rail button[kind="primary"]:hover,div.st-key-rail button[kind="primary"]:focus{
 background:rgba(var(--accent-rgb),.12);border:1px solid rgba(var(--accent-rgb),.45);color:var(--accent);
 box-shadow:0 0 14px -4px rgba(var(--accent-rgb),.45),var(--elev-1)}
div.st-key-rail button[kind="primary"]::before{content:"";position:absolute;left:-6px;top:12px;bottom:12px;width:3px;
 border-radius:2px;background:var(--accent);box-shadow:0 0 8px rgba(var(--accent-rgb),.8)}
div.st-key-nav_Evaluation button{opacity:.5}
div.st-key-nav_Evaluation button::after{content:"";position:absolute;top:7px;right:7px;width:6px;height:6px;border-radius:50%;
 background:var(--uncertain)}

/* ---- event feed: rows with a tinted 30 px glyph tile in the verdict colour, the route on a second line --------------- */
div[class*="st-key-feed"] button{width:100%;justify-content:flex-start;text-align:left;background:var(--ctl-fill);
 border:1px solid var(--card-edge);border-radius:var(--r-ctl);padding:8px 12px;min-height:54px;box-shadow:var(--elev-1);
 transition:background-color .18s ease-out,border-color .18s ease-out,box-shadow .18s ease-out}
div[class*="st-key-feed"] button:hover{background:var(--hover);border-color:rgba(var(--slate-rgb),.24)}
div[class*="st-key-feed"] button div{justify-content:flex-start;text-align:left;width:100%}
div[class*="st-key-feed"] button p{font-size:var(--fs-body);text-align:left;line-height:1.35}
div[class*="st-key-feed"] button p>[role="img"]:first-child{display:inline-flex!important;align-items:center;justify-content:center;
 width:30px;height:30px;margin-right:10px;border-radius:var(--r-tile);font-size:18px;vertical-align:middle!important;
 background:linear-gradient(180deg,var(--hover),var(--raised));box-shadow:inset 0 1px 0 rgba(255,255,255,.06),0 0 0 1px rgba(var(--slate-rgb),.12)}
div[class*="st-key-feed"] button p strong{font-weight:600}
div[class*="st-key-feed"] button .stMarkdownColoredText{display:block;margin:-6px 0 0 40px;font-size:var(--fs-sub);
 color:var(--muted)!important;letter-spacing:.01em}
div[class*="st-key-feed"] button p>[aria-label="power_off icon"]:first-child{color:var(--outage);
 background:rgba(var(--outage-rgb),.10);box-shadow:inset 0 0 0 1px rgba(var(--outage-rgb),.30)}
div[class*="st-key-feed"] button p>[aria-label="help icon"]:first-child{color:var(--uncertain);
 background:rgba(var(--uncertain-rgb),.10);box-shadow:inset 0 0 0 1px rgba(var(--uncertain-rgb),.30)}
div[class*="st-key-feed"] button p>[aria-label="signal_wifi_off icon"]:first-child{color:var(--comms);
 background:rgba(var(--comms-rgb),.10);box-shadow:inset 0 0 0 1px rgba(var(--comms-rgb),.30)}
div[class*="st-key-feed"] button p>[aria-label="block icon"]:first-child,
div[class*="st-key-feed"] button p>[aria-label="electric_bolt icon"]:first-child{color:var(--neutral)}
div[class*="st-key-feedsel_"] button,div[class*="st-key-feedsel_"] button:hover{background:rgba(var(--accent-rgb),.07);
 border-color:rgba(var(--accent-rgb),.50);box-shadow:0 0 0 1px rgba(var(--accent-rgb),.16),0 0 18px -6px rgba(var(--accent-rgb),.40)}

/* ---- bars, scales and strips: fills in the state colour, dim to bright, with a soft glow ------------------------------ */
.feed-row{display:flex;gap:12px;align-items:center}
.meta-strip{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid rgba(var(--slate-rgb),.12);margin-top:10px}
.meta-strip>div{padding:8px 10px;border-left:1px solid rgba(var(--slate-rgb),.12)}.meta-strip>div:first-child{border-left:none;padding-left:0}
.meta-strip b{display:block;font-size:var(--fs-body);color:var(--text);font-weight:600;margin-top:2px}
.meta-strip b.mono{font-size:var(--fs-mono);font-weight:500}
.meta-strip span{font-size:var(--fs-label);text-transform:uppercase;letter-spacing:var(--track-label);color:var(--faint)}
.tickbar{display:flex;gap:3px;align-items:flex-end;height:28px;flex-wrap:nowrap;overflow:hidden}
.tickbar i{display:block;width:3px;height:28px;border-radius:2px}
.probrow{display:grid;grid-template-columns:minmax(96px,1.1fr) 1fr 44px;gap:10px;align-items:center;font-size:var(--fs-sub);
 color:var(--muted);margin:8px 0}
.probrow .bar{height:8px;background:rgba(5,9,18,.55);border-radius:4px;box-shadow:inset 0 1px 2px rgba(0,0,0,.55),0 0 0 1px rgba(var(--slate-rgb),.10)}
.probrow .bar i{display:block;height:8px;border-radius:4px;background:var(--c,var(--muted));
 background-image:linear-gradient(90deg,rgba(11,18,32,.55) 0%,rgba(11,18,32,0) 100%);box-shadow:0 0 10px -2px var(--c,transparent)}
.probrow b{color:var(--text);font-weight:600;text-align:right}
.probrow .lead{display:inline-flex;align-items:center;gap:8px}
.vm{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:8px 4px;align-items:center;font-size:var(--fs-sub);color:var(--muted)}
.vm b{font-size:17px;color:var(--text);font-weight:650;letter-spacing:var(--track-tight)}
.vm .micro{margin:0;letter-spacing:.05em}
div.st-key-card_rail_a [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:first-child{flex:0 0 116px;width:116px;min-width:116px}
div.st-key-card_rail_a [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:last-child{flex:1 1 0;min-width:0}
.scale{position:relative;height:14px;background:rgba(5,9,18,.55);border-radius:7px;margin:8px 0 4px;
 box-shadow:inset 0 1px 2px rgba(0,0,0,.55),0 0 0 1px rgba(var(--slate-rgb),.10)}
.scale .band{position:absolute;top:0;bottom:0;background:rgba(var(--uncertain-rgb),.28)}
.scale .mk{position:absolute;top:-3px;width:4px;height:20px;border-radius:2px;background:#f8fafc;
 box-shadow:0 0 0 2px var(--card),0 0 10px rgba(var(--text-rgb),.45)}
.scale-ends{display:flex;justify-content:space-between;font-size:var(--fs-label);color:var(--faint)}

/* ---- tabs: they wrap onto a second row instead of scrolling sideways (nine queues never fit one line); each tab
   carries its own underline, the active one cyan with a glow -------------------------------------------------------- */
[data-testid="stTabs"] [role="tablist"]{flex-wrap:wrap;overflow:visible;gap:4px 2px}
[data-testid="stTabs"] [role="tablist"]::after{display:none}
[data-testid="stTab"]{border-radius:8px 8px 0 0;padding:6px 10px;box-shadow:inset 0 -2px 0 rgba(var(--slate-rgb),.14);
 transition:background-color .18s ease-out,box-shadow .18s ease-out}
[data-testid="stTab"] p{font-size:var(--fs-body)}
[data-testid="stTab"]:hover{background:rgba(var(--slate-rgb),.06)}
[data-testid="stTab"][aria-selected="true"]{color:var(--accent);
 background:linear-gradient(180deg,rgba(var(--accent-rgb),0),rgba(var(--accent-rgb),.10));
 box-shadow:inset 0 -2px 0 var(--accent),0 10px 14px -12px rgba(var(--accent-rgb),.9)}

/* ---- pills (trace group picker): the chip shape; the picked one in cyan with a glow ------------------------------- */
button[data-variant="pills"]{border-radius:999px;background:var(--ctl-fill);border-color:rgba(var(--slate-rgb),.16);
 font-variant-numeric:tabular-nums;box-shadow:var(--elev-1);transition:border-color .18s ease-out,box-shadow .18s ease-out}
button[data-variant="pills"] p{font-size:var(--fs-body)}
button[data-variant="pills"]:hover{border-color:rgba(var(--accent-rgb),.40)}
button[data-variant="pills"][data-selected="true"]{background:rgba(var(--accent-rgb),.12);border-color:rgba(var(--accent-rgb),.60);
 box-shadow:0 0 12px -4px rgba(var(--accent-rgb),.55)}

/* ---- secondary buttons, expanders, wells: the control surface; hover and focus in the interaction colour ----------- */
[data-testid="stBaseButton-secondary"]{background:var(--ctl-fill);border:1px solid rgba(var(--slate-rgb),.18);border-radius:10px;
 box-shadow:var(--elev-1);transition:border-color .18s ease-out,box-shadow .18s ease-out}
[data-testid="stBaseButton-secondary"]:hover{border-color:rgba(var(--accent-rgb),.45);color:var(--text);
 box-shadow:0 0 12px -6px rgba(var(--accent-rgb),.6),var(--elev-1)}
[data-testid="stBaseButton-secondary"]:focus-visible{box-shadow:0 0 0 2px rgba(var(--accent-rgb),.55)}
div[class*="st-key-view_"] [data-testid="stExpander"] details{background:var(--card-fill);border:1px solid var(--card-edge);
 border-radius:var(--r-card);box-shadow:var(--elev-2)}
div[class*="st-key-view_"] [data-testid="stExpander"] summary:hover{color:var(--accent)}
div[class*="st-key-card"] div[class*="st-key-card_empty_"]{background:rgba(11,18,32,.35);border-color:rgba(var(--slate-rgb),.10);
 box-shadow:inset 0 1px 2px rgba(0,0,0,.35)}

/* ---- evaluation tiles: the KPI tile without a verdict edge; coverage is the view's one gradient numeral ------------- */
div.st-key-eval_kpis [data-testid="stMetric"]{background:var(--card-fill);border:1px solid var(--card-edge);border-radius:14px;
 padding:12px 16px;box-shadow:var(--elev-2)}
div.st-key-eval_kpis [data-testid="stMetricValue"]{font-size:clamp(22px,1.8vw,30px);font-weight:650;letter-spacing:var(--track-tight)}
div.st-key-eval_kpis [data-testid="stMetricLabel"] p{font-size:var(--fs-label);font-weight:600;text-transform:uppercase;
 letter-spacing:var(--track-label);color:var(--faint)}
div.st-key-eval_kpis>div:nth-child(3) [data-testid="stMetricValue"] p{display:inline-block;
 background:linear-gradient(180deg,#ffffff 0%,var(--text) 45%,var(--muted) 100%);-webkit-background-clip:text;background-clip:text;
 color:transparent;filter:drop-shadow(0 0 6px rgba(var(--text-rgb),.16))}

/* ---- narrow windows: nothing scrolls sideways. Under 1180 px the two-column views stack (the right-hand cards go
   full width under the main one) and the KPI row goes three to a row ------------------------------------------------ */
@media (max-width:1180px){
 div.st-key-topbar [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]:nth-child(3):last-child){flex-wrap:wrap}
 div.st-key-topbar [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]:nth-child(3):last-child)>[data-testid="stColumn"]:first-child{
  flex:1 1 100%;width:100%;min-width:100%}
 div.st-key-topbar [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]:nth-child(3):last-child)>[data-testid="stColumn"]:not(:first-child){
  flex:1 1 calc(50% - 1rem);width:calc(50% - 1rem);min-width:calc(50% - 1rem)}
 div[class*="st-key-view_"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]{flex-wrap:wrap}
 div[class*="st-key-view_"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]:nth-child(2):last-child)>[data-testid="stColumn"]{
  flex:1 1 100%;width:100%;min-width:100%}
 div[class*="st-key-view_"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]:has(div[class*="st-key-kpi_"])>[data-testid="stColumn"]{
  flex:1 1 calc(33.333% - 1rem);width:calc(33.333% - 1rem);min-width:calc(33.333% - 1rem)}}

/* ---- tables, scrollbars ----------------------------------------------------------------------------------------- */
[data-testid="stDataFrame"]{border-radius:10px;box-shadow:var(--elev-1)}
::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-thumb{background:rgba(var(--slate-rgb),.18);border-radius:4px}
::-webkit-scrollbar-thumb:hover{background:rgba(var(--slate-rgb),.30)}

/* ---- motion: one fade on view switch, the breathing LINK chip; nothing else moves ---------------------------------- */
div[class*="st-key-view_"]{animation:sh-fade .24s ease-out both}
@keyframes sh-fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){div[class*="st-key-view_"],div.st-key-topbar .chip-amber{animation:none}
 .stApp *{transition:none!important}}

/* ---- presentation mode (the Present switch): larger type, no extra markup ------------------------------------------ */
.stApp:has(.st-key-presentation input:checked) .stMarkdown p,
.stApp:has(.st-key-presentation input:checked) .railcard{font-size:1.1rem}
.stApp:has(.st-key-presentation input:checked) [data-testid="stMetricValue"]{font-size:38px!important}
"""

CSS = "<style>\n" + _ROOT + _SHEET + "</style>\n"
