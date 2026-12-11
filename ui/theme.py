"""Design tokens, formatters and the one stylesheet of the operator console (ISA-101 style: grey
surfaces, saturated colour only for verdict classes, green only for a verified chain).

Every numeral on screen goes through the fmt_* functions below (checked by tests/test_ui_panels.py).
Fonts: Inter and JetBrains Mono come from .streamlit/config.toml (the only route to native widgets, tables and
charts); the stacks below repeat them with a system fallback for the console's own HTML.
"""
import math

import pandas as pd

# surfaces and text
BG, CARD, RAISED, BORDER, HOVER = "#0b1220", "#111a2e", "#16233a", "#1e293b", "#1c2a42"
TEXT, MUTED, FAINT = "#e2e8f0", "#94a3b8", "#64748b"
OK = "#34d399"  # ONLY for "chain intact" and verified states
COLORS = {"OUTAGE": "#ef4444", "UNCERTAIN": "#f59e0b", "COMMS_FAILURE": "#3b82f6",
          "UNSUPPORTED": "#a8b3c7", "UPSTREAM": "#a8b3c7",  # T29: no verdict is given; neutral, never a cause colour
          "REPORTING": FAINT, "PV": "#a3e635", "LINE": "#334155", "TRANSFORMER": TEXT, "ABSTAIN": "#475569"}
VERDICTS = ("OUTAGE", "UNCERTAIN", "COMMS_FAILURE")
GLOW = {"OUTAGE": "glow-red", "UNCERTAIN": "glow-amber", "COMMS_FAILURE": "glow-blue"}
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

# charts (Altair): axes and grid on BORDER, labels on MUTED, rounded line ends; colours per class from COLORS only
AXIS = {"gridColor": BORDER, "domainColor": BORDER, "tickColor": BORDER, "labelColor": MUTED, "titleColor": MUTED,
        "titleFontWeight": 400, "labelFontSize": 11, "titleFontSize": 11, "labelPadding": 6}
ROUND = {"strokeCap": "round", "strokeJoin": "round"}


def fade(hex_colour, alpha):
    """A palette colour at a given opacity (shades between the tokens, never a new hue)."""
    h = hex_colour.lstrip("#")
    return "rgba(" + ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + "," + str(alpha) + ")"


def gradient(colour, top=0.16, bottom=0.0):
    """Vertical Vega-Lite gradient of one palette colour, for the fill under or between lines."""
    return {"gradient": "linear", "x1": 1, "x2": 1, "y1": 0, "y2": 1,
            "stops": [{"offset": 0, "color": fade(colour, top)}, {"offset": 1, "color": fade(colour, bottom)}]}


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
_ROOT = (":root{"
         f"--bg:{BG};--card:{CARD};--raised:{RAISED};--border:{BORDER};--hover:{HOVER};"
         f"--text:{TEXT};--muted:{MUTED};--faint:{FAINT};--ok:{OK};"
         f"--outage:{COLORS['OUTAGE']};--uncertain:{COLORS['UNCERTAIN']};--comms:{COLORS['COMMS_FAILURE']};"
         f"--neutral:{COLORS['UNSUPPORTED']};--line:{COLORS['LINE']};"
         f"--font-sans:{FONT_SANS};--font-mono:{FONT_MONO};"
         # type scale
         "--fs-display:30px;--fs-h1:24px;--fs-h2:15px;--fs-label:10.5px;--fs-body:13px;--fs-micro:11px;--fs-mono:12px;"
         "--track-tight:-.022em;--track-label:.1em;"
         # surfaces: CARD to RAISED, glass over CARD
         f"--surface:linear-gradient(180deg,{CARD} 0%,{RAISED} 100%);"
         "--glass:rgba(17,26,46,.72);--glass-edge:rgba(255,255,255,.08);"
         "--r-card:14px;--r-tile:8px;"
         # elevation: 1 px top highlight, inset shade, outer shadow on the dark background
         "--elev-1:inset 0 1px 0 rgba(255,255,255,.06),inset 0 -1px 0 rgba(0,0,0,.22),0 1px 2px rgba(0,0,0,.40);"
         "--elev-2:inset 0 1px 0 rgba(255,255,255,.06),inset 0 -1px 0 rgba(0,0,0,.28),0 2px 4px rgba(0,0,0,.30),"
         "0 8px 20px -8px rgba(0,0,0,.60);"
         "--elev-3:inset 0 1px 0 rgba(255,255,255,.08),inset 0 -1px 0 rgba(0,0,0,.30),0 4px 10px rgba(0,0,0,.35),"
         "0 20px 44px -14px rgba(0,0,0,.75)}")

_SHEET = """
/* ---- base, type scale --------------------------------------------------------------------------------- */
.stApp{background:radial-gradient(1400px 560px at 64% -14%,rgba(22,35,58,.85) 0%,rgba(11,18,32,0) 70%),var(--bg)}
.stHtml{font-family:var(--font-sans)}
.block-container{padding-top:3.2rem;padding-bottom:1.5rem;max-width:100%}
header[data-testid="stHeader"]{pointer-events:none}header[data-testid="stHeader"] *{pointer-events:auto}
[data-testid="stMetricValue"],.kpi-value,.hero-num,td,.tnum,[data-testid="stMetricDelta"],.chip{font-variant-numeric:tabular-nums}
.msym{font-family:'Material Symbols Rounded';font-weight:400;line-height:1;vertical-align:middle;display:inline-block}
.mono,.clock{font-family:var(--font-mono);font-size:var(--fs-mono);font-variant-numeric:tabular-nums;letter-spacing:0}
.micro{font-size:var(--fs-label);font-weight:600;text-transform:uppercase;letter-spacing:var(--track-label);
 color:var(--muted);margin:0 0 6px 0;line-height:1.3}
.kpi-sub{font-size:var(--fs-micro);color:var(--muted);margin-top:-4px;line-height:1.4}
.kpi-value{font-size:var(--fs-display);font-weight:600;letter-spacing:var(--track-tight);color:var(--text)}
.unit{font-size:12px;color:var(--muted);font-weight:450;margin-left:4px;letter-spacing:0}
.hero-num{font-size:var(--fs-h1);font-weight:600;letter-spacing:var(--track-tight);color:var(--text);line-height:1.1;margin-top:2px}
.railcard{font-size:var(--fs-body);color:var(--text);line-height:1.45}
.card-title{font-size:var(--fs-h2);font-weight:650;color:var(--text);letter-spacing:-.005em;line-height:1.3}
.shows{margin:0 0 6px 0;padding-left:16px;font-size:12px;color:var(--muted)}.shows li{margin:2px 0}

/* ---- section header: icon tile, title, count chip, hairline rule ----------------------------------------- */
.sec{display:flex;align-items:center;gap:10px;min-height:30px;margin:0 0 10px 0}
.sec-title{flex:0 1 auto;min-width:0;font-size:var(--fs-h2);font-weight:600;color:var(--text);letter-spacing:-.005em;line-height:1.3}
.sec-rule{flex:1 1 24px;min-width:16px;height:1px;background:linear-gradient(90deg,rgba(148,163,184,.26) 0%,rgba(148,163,184,0) 100%)}
.sec-note{font-size:var(--fs-micro);color:var(--muted);margin:-6px 0 10px 40px;line-height:1.45}
.sec .chip{margin:0}

/* ---- icon tile (30 px, RAISED) and empty states ------------------------------------------------------------ */
.tile,.feed-icon{flex:none;width:30px;height:30px;border-radius:var(--r-tile);display:inline-flex;align-items:center;
 justify-content:center;background:linear-gradient(180deg,var(--hover),var(--raised));
 box-shadow:inset 0 1px 0 rgba(255,255,255,.06),0 0 0 1px var(--border),0 2px 6px -2px rgba(0,0,0,.5)}
.tile .msym,.feed-icon .msym{line-height:1}
.empty{display:flex;align-items:flex-start;gap:12px;padding:4px 2px}
.empty b{display:block;font-size:var(--fs-body);font-weight:600;color:var(--text);line-height:30px}
.empty .note{display:block;font-size:12px;color:var(--muted);margin-top:-4px;line-height:1.45}

/* ---- chips -------------------------------------------------------------------------------------------------- */
.chip{display:inline-flex;align-items:center;gap:6px;min-height:22px;padding:1px 10px;border:1px solid var(--border);
 border-radius:999px;font-size:11px;font-weight:500;letter-spacing:.02em;color:var(--muted);
 background:linear-gradient(180deg,var(--raised),var(--card));box-shadow:inset 0 1px 0 rgba(255,255,255,.05);
 white-space:nowrap;margin:0 6px 4px 0}
.chip-active,.chip-count{border-color:rgba(226,232,240,.22);color:var(--text)}
.chip-amber{border-color:rgba(245,158,11,.6);color:#f59e0b;background:rgba(245,158,11,.06)}
.chip-ok{border-color:rgba(52,211,153,.55);color:#34d399;background:rgba(52,211,153,.06)}
.chip-bad{border-color:rgba(239,68,68,.6);color:#ef4444;background:rgba(239,68,68,.06)}
.chip-OUTAGE{border-color:rgba(239,68,68,.6);color:#fca5a5;background:rgba(239,68,68,.07)}
.chip-UNCERTAIN{border-color:rgba(245,158,11,.6);color:#fcd34d;background:rgba(245,158,11,.07)}
.chip-COMMS_FAILURE{border-color:rgba(59,130,246,.6);color:#93c5fd;background:rgba(59,130,246,.07)}
.chip-UNSUPPORTED,.chip-UPSTREAM{border-color:#a8b3c7;color:#cbd5e1;background:transparent}
.delta-up{color:#34d399}.delta-down{color:#ef4444}

/* ---- top bar (sticky, glass) ------------------------------------------------------------------------------- */
div[data-testid="stLayoutWrapper"]:has(>div.st-key-topbar){position:sticky;top:10px;z-index:100}
div.st-key-topbar{padding:10px 14px 8px;margin-bottom:4px;border-radius:16px;
 background:var(--glass);-webkit-backdrop-filter:blur(12px) saturate(140%);backdrop-filter:blur(12px) saturate(140%);
 border:1px solid var(--glass-edge);box-shadow:var(--elev-2)}
.topbar{display:flex;align-items:center;gap:6px;flex-wrap:wrap;min-height:34px}
.topbar .chip{margin-bottom:0}
.brand{display:inline-flex;align-items:center;gap:10px;margin-right:6px}
.mark{font-size:14px;font-weight:700;letter-spacing:.16em;color:var(--text)}
.clock{font-size:14px;color:var(--text);margin-right:6px}
.simline{font-size:11px;color:#f59e0b;letter-spacing:.04em;margin-top:6px}
div.st-key-topbar [data-baseweb="input"]{border:1px solid var(--border);border-radius:10px;background:rgba(11,18,32,.55);
 box-shadow:inset 0 1px 2px rgba(0,0,0,.35)}
.avatar{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:50%;
 font-size:11px;font-weight:600;letter-spacing:.04em;color:var(--text);background:linear-gradient(180deg,var(--hover),var(--raised));
 box-shadow:inset 0 1px 0 rgba(255,255,255,.08),0 0 0 1px var(--border)}

/* ---- sidebar (glass) --------------------------------------------------------------------------------------- */
section[data-testid="stSidebar"]{background:var(--glass);-webkit-backdrop-filter:blur(12px) saturate(140%);
 backdrop-filter:blur(12px) saturate(140%);border-right:1px solid var(--glass-edge);box-shadow:var(--elev-2)}
section[data-testid="stSidebar"]>div,[data-testid="stSidebarContent"]{background:transparent}
section[data-testid="stSidebar"] [data-testid="stExpander"] details{border-radius:12px;border-color:var(--border);
 background:rgba(11,18,32,.35)}

/* ---- pop-overs, tooltips and dialogs (glass) ----------------------------------------------------------------- */
div[data-baseweb="popover"]>div,[data-testid="stTooltipContent"],div[role="dialog"]{background:var(--glass)!important;
 -webkit-backdrop-filter:blur(12px) saturate(140%);backdrop-filter:blur(12px) saturate(140%);
 border:1px solid var(--glass-edge);border-radius:12px;box-shadow:var(--elev-3)}
div[data-baseweb="popover"] ul[role="listbox"]{background:transparent!important}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){
 div.st-key-topbar,section[data-testid="stSidebar"],div[data-baseweb="popover"]>div,[data-testid="stTooltipContent"],
 div[role="dialog"]{background:var(--card)!important}}

/* ---- cards: elevation 2; the hero card elevation 3 with a 1 px gradient border ---------------------------------- */
[data-testid="stVerticalBlockBorderWrapper"],div[class*="st-key-card"]{border-radius:var(--r-card)}
div[class*="st-key-card"]{background:var(--surface);border:1px solid var(--border);padding:16px 18px;box-shadow:var(--elev-2)}
div[class*="st-key-card_hero"]{border-color:transparent;box-shadow:var(--elev-3);
 background:var(--surface) padding-box,
  linear-gradient(180deg,rgba(226,232,240,.18) 0%,rgba(226,232,240,.04) 40%,var(--border) 100%) border-box}
/* a decided verdict keeps its ring, softened; a forming, unsupported or upstream card gets none */
div[class*="st-key-card_hero_OUTAGE"]:has(.chip-OUTAGE){background:var(--surface);border-color:rgba(239,68,68,.55);
 box-shadow:0 0 0 1px rgba(239,68,68,.16),0 0 26px -8px rgba(239,68,68,.32),var(--elev-3)}
div[class*="st-key-card_hero_UNCERTAIN"]:has(.chip-UNCERTAIN){background:var(--surface);border-color:rgba(245,158,11,.55);
 box-shadow:0 0 0 1px rgba(245,158,11,.14),0 0 26px -8px rgba(245,158,11,.28),var(--elev-3)}
div[class*="st-key-card_hero_COMMS_FAILURE"]:has(.chip-COMMS_FAILURE){background:var(--surface);border-color:rgba(59,130,246,.55);
 box-shadow:0 0 0 1px rgba(59,130,246,.16),0 0 26px -8px rgba(59,130,246,.32),var(--elev-3)}
.glow-red{box-shadow:0 0 0 1px rgba(239,68,68,.55),0 0 22px -6px rgba(239,68,68,.30)}
.glow-amber{box-shadow:0 0 0 1px rgba(245,158,11,.55),0 0 22px -6px rgba(245,158,11,.26)}
.glow-blue{box-shadow:0 0 0 1px rgba(59,130,246,.55),0 0 22px -6px rgba(59,130,246,.30)}
div[class*="st-key-card"] .stMarkdown p{font-size:var(--fs-body);line-height:1.55}
div[class*="st-key-card"] [data-testid="stAlert"]{border-radius:10px}
div[class*="st-key-card"] [data-testid="stAlert"] p{font-size:12px}
div[class*="st-key-card"] svg.marks,div[class*="st-key-kpi_"] svg.marks{background-color:transparent!important}
div[class*="st-key-card"] [data-testid="stSkeleton"]{border-radius:10px;
 background:linear-gradient(90deg,var(--card) 0%,var(--raised) 50%,var(--card) 100%)}

/* ---- KPI tiles: elevation 1, a verdict-tinted left edge at 8% -------------------------------------------------- */
div[class*="st-key-kpi_"]{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:12px 16px;
 gap:4px;box-shadow:var(--elev-1);scrollbar-width:none}
div[class*="st-key-kpi_"]::-webkit-scrollbar{display:none}
div.st-key-kpi_OUTAGE{border-left:3px solid #ef4444;
 background:linear-gradient(90deg,rgba(239,68,68,.08) 0%,rgba(239,68,68,0) 55%),var(--surface)}
div.st-key-kpi_UNCERTAIN{border-left:3px solid #f59e0b;
 background:linear-gradient(90deg,rgba(245,158,11,.08) 0%,rgba(245,158,11,0) 55%),var(--surface)}
div.st-key-kpi_COMMS_FAILURE{border-left:3px solid #3b82f6;
 background:linear-gradient(90deg,rgba(59,130,246,.08) 0%,rgba(59,130,246,0) 55%),var(--surface)}
div[class*="st-key-kpi_"] [data-testid="stMetric"]{padding:0;border:none;background:transparent}
div[class*="st-key-kpi_"] [data-testid="stMetricValue"]{font-size:var(--fs-display);font-weight:600;
 letter-spacing:var(--track-tight);line-height:1.15}
div[class*="st-key-kpi_"] [data-testid="stMetricLabel"] p{font-size:var(--fs-label);font-weight:600;text-transform:uppercase;
 letter-spacing:var(--track-label);color:var(--muted)}

/* ---- icon rail: 44 px targets, the active view neutral (no verdict colour), tooltips name each view --------------- */
div.st-key-rail{padding-top:2px}
div.st-key-rail button{position:relative;width:44px;height:44px;min-height:44px;padding:0;border-radius:12px;
 justify-content:center;border:1px solid transparent}
div.st-key-rail button [role="img"]{font-size:22px!important;vertical-align:middle!important}
div.st-key-rail button[kind="tertiary"]{color:var(--muted)}
div.st-key-rail button[kind="tertiary"]:hover{background:var(--hover);color:var(--text);border-color:var(--border);box-shadow:var(--elev-1)}
div.st-key-rail button[kind="primary"],div.st-key-rail button[kind="primary"]:hover,div.st-key-rail button[kind="primary"]:focus{
 background:linear-gradient(180deg,var(--hover),var(--raised));border:1px solid rgba(226,232,240,.18);color:var(--text);
 box-shadow:var(--elev-2)}
div.st-key-rail button[kind="primary"]::before{content:"";position:absolute;left:-6px;top:12px;bottom:12px;width:3px;
 border-radius:2px;background:var(--text)}
div.st-key-nav_Evaluation button{opacity:.5}
div.st-key-nav_Evaluation button::after{content:"";position:absolute;top:7px;right:7px;width:6px;height:6px;border-radius:50%;background:#f59e0b}

/* ---- event feed: rows with a 30 px icon tile in the verdict colour, the route on a second line ---------------------- */
div[class*="st-key-feed"] button{width:100%;justify-content:flex-start;text-align:left;background:rgba(22,35,58,.55);
 border:1px solid var(--border);border-radius:12px;padding:8px 12px;min-height:54px;box-shadow:var(--elev-1);
 transition:background .12s ease,border-color .12s ease}
div[class*="st-key-feed"] button:hover{background:var(--hover);border-color:var(--line)}
div[class*="st-key-feed"] button div{justify-content:flex-start;text-align:left;width:100%}
div[class*="st-key-feed"] button p{font-size:var(--fs-body);text-align:left;line-height:1.35}
div[class*="st-key-feed"] button p>[role="img"]:first-child{display:inline-flex!important;align-items:center;justify-content:center;
 width:30px;height:30px;margin-right:10px;border-radius:var(--r-tile);font-size:18px;vertical-align:middle!important;
 background:linear-gradient(180deg,var(--hover),var(--raised));box-shadow:inset 0 1px 0 rgba(255,255,255,.06),0 0 0 1px var(--border)}
div[class*="st-key-feed"] button p strong{font-weight:600}
div[class*="st-key-feed"] button .stMarkdownColoredText{display:block;margin:-6px 0 0 40px;font-size:var(--fs-micro);
 color:var(--muted)!important;letter-spacing:.01em}
div[class*="st-key-feed"] [aria-label="power_off icon"]{color:#ef4444}
div[class*="st-key-feed"] [aria-label="help icon"]{color:#f59e0b}
div[class*="st-key-feed"] [aria-label="signal_wifi_off icon"]{color:#3b82f6}
div[class*="st-key-feed"] [aria-label="block icon"],div[class*="st-key-feed"] [aria-label="electric_bolt icon"]{color:#a8b3c7}
div[class*="st-key-feedsel_"] button,div[class*="st-key-feedsel_"] button:hover{background:var(--hover);
 border-color:rgba(226,232,240,.28);box-shadow:var(--elev-2)}

/* ---- bars, scales and strips ------------------------------------------------------------------------------------ */
.feed-row{display:flex;gap:12px;align-items:center}
.meta-strip{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--border);margin-top:10px}
.meta-strip>div{padding:8px 10px;border-left:1px solid var(--border)}.meta-strip>div:first-child{border-left:none;padding-left:0}
.meta-strip b{display:block;font-size:var(--fs-body);color:var(--text);font-weight:600;margin-top:2px}
.meta-strip b.mono{font-size:var(--fs-mono);font-weight:500}
.meta-strip span{font-size:10px;text-transform:uppercase;letter-spacing:var(--track-label);color:var(--faint)}
.tickbar{display:flex;gap:3px;align-items:flex-end;height:28px;flex-wrap:nowrap;overflow:hidden}
.tickbar i{display:block;width:3px;height:28px;border-radius:2px}
.probrow{display:grid;grid-template-columns:minmax(96px,1.1fr) 1fr 40px;gap:10px;align-items:center;font-size:12px;
 color:var(--muted);margin:7px 0}
.probrow .bar{height:8px;background:var(--bg);border-radius:4px;overflow:hidden;box-shadow:inset 0 1px 2px rgba(0,0,0,.55),0 0 0 1px var(--border)}
.probrow .bar i{display:block;height:8px;border-radius:4px}
.probrow b{color:var(--text);font-weight:600;text-align:right}
.probrow .lead{display:inline-flex;align-items:center;gap:8px}
.vm{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:6px 4px;align-items:center;font-size:12px;color:var(--muted)}
.vm b{font-size:16px;color:var(--text);font-weight:600;letter-spacing:var(--track-tight)}
.vm .micro{margin:0}
.scale{position:relative;height:14px;background:var(--bg);border-radius:7px;margin:8px 0 4px;
 box-shadow:inset 0 1px 2px rgba(0,0,0,.55),0 0 0 1px var(--border)}
.scale .band{position:absolute;top:0;bottom:0;background:rgba(245,158,11,.30)}
.scale .mk{position:absolute;top:-3px;width:4px;height:20px;border-radius:2px;background:#f8fafc;
 box-shadow:0 0 0 2px var(--card),0 2px 6px rgba(0,0,0,.6)}
.scale-ends{display:flex;justify-content:space-between;font-size:10px;color:var(--faint)}
.swatch{display:inline-block;width:14px;height:2px;border-radius:1px}

/* ---- tabs, tables, scrollbars ------------------------------------------------------------------------------------ */
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:2px}
[data-testid="stTabs"] [data-baseweb="tab"]{border-radius:8px 8px 0 0;padding:6px 10px}
[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"]{color:var(--text);
 background:linear-gradient(180deg,var(--raised),rgba(22,35,58,0))}
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{background-color:var(--text)}
[data-testid="stDataFrame"]{border-radius:10px;box-shadow:var(--elev-1)}
[data-testid="stDataFrame"] [role="columnheader"]{text-transform:uppercase;font-size:11px;letter-spacing:.06em}
::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-thumb{background:#1e293b;border-radius:4px}

/* ---- presentation mode (the Present switch): larger type, no extra markup ------------------------------------------ */
.stApp:has(.st-key-presentation input:checked) .stMarkdown p,
.stApp:has(.st-key-presentation input:checked) .railcard{font-size:1.1rem}
.stApp:has(.st-key-presentation input:checked) [data-testid="stMetricValue"]{font-size:34px!important}
"""

CSS = "<style>\n" + _ROOT + _SHEET + "</style>\n"
