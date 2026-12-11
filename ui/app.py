"""SHAHID operator console — preview (decisions 0006 and 0007). Run from the repository root:

    streamlit run ui/app.py

Replays stored simulations (results/demo, shahid.demo_day) through the operator views. SIMULATED;
not a deployed or real-time system; not validated with operators.
"""
import os
import sys
import time
import traceback
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "ui"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import oplog  # noqa: E402
import state  # noqa: E402
from panels import audit, collective, detail, network, queues, situation, trace, trust  # noqa: E402
from theme import BANNER, CSS, TEXT, VIEWS, chip, fmt_hm, fmt_int, fmt_num, tile  # noqa: E402

OPLOG = Path(os.environ.get("SHAHID_OPLOG") or ROOT / "ui" / "operator_log.jsonl")  # the variable is for tests
# SHAHID Stage, the 3D view of the same replays (stage/README.md): `node stage/build.mjs` writes it here, untracked;
# Streamlit serves ui/static/ at app/static/ (server.enableStaticServing). No file, no button.
STAGE_PAGE = Path(os.environ.get("SHAHID_STAGE_PAGE") or ROOT / "ui" / "static" / "shahid-stage.html")  # variable: tests
SPEEDS = [0.5, 1.0, 2.0, 4.0]  # seconds per interval (A-UI-SPEED)
LIVE_FAILED = ("The live day could not be computed. The stored days are unchanged: pick another event, "
               "or open a stored day.")

st.set_page_config(page_title="SHAHID console", page_icon=":material/bolt:", layout="wide")
st.html(CSS)
ss = st.session_state
ss.setdefault("sel", None)
ss.setdefault("opened_at", None)
ss.setdefault("act_error", None)
ss.setdefault("live_events", [])
ss.setdefault("live_error", None)
if "view" not in ss:
    ss.view = st.query_params.get("view", "Situation")


@st.cache_data(max_entries=16)
def _load_scenario(name, version):
    return state.load(name)


def load_scenario(name):
    """The replay of a scenario, cached per written file: a new live injection is read anew (T40)."""
    return _load_scenario(name, state.version(name))


@st.cache_resource
def load_topology(grid):
    from shahid.world import grid_meta
    return network.topology(grid_meta(grid))


def select(g):
    if ss.sel != (g["scenario"], g["index"]):
        ss.sel, ss.opened_at = (g["scenario"], g["index"]), time.time()
        try:  # opening is logged, so approval time is measured from a logged event; no reason needed
            oplog.append_action(OPLOG, g["hash"], "OPENED", ss.get("operator", "operator"), scenario=g["scenario"])
        except (ValueError, OSError) as err:
            ss.act_error = str(err)


def goto(view):
    ss.view = view
    st.query_params["view"] = view


def step():
    ss.cursor = min(ss.cursor + 1, state.INTERVALS - 1)


def scenario_changed():
    ss.cursor = state.spec(ss.scenario)["default_cursor"]
    ss.sel = None


def next_event():
    n = state.next_event(load_scenario(ss.scenario), ss.cursor)
    if n is not None:
        ss.cursor = min(n, state.INTERVALS - 1)


def jump():
    g, c, hint = state.jump(load_scenario(ss.scenario), ss.get("jump", ""))
    ss.jump_hint = hint
    if c is not None:
        ss.cursor = min(c, state.INTERVALS - 1)
    if g is not None:
        select(g)


LIVE_KINDS = {"Outage of a feeder": "outage", "Data concentrator fails": "concentrator", "One meter stops": "meter"}


def live_event():
    """The event of the injection form, in the form shahid.live.validate reads."""
    kind = LIVE_KINDS[ss.live_kind]
    n = int(ss[f"live_target_{kind}"])
    ev = {"type": "outage" if kind == "outage" else "comms_failure", "hour": ss.live_time / 4,
          "duration_steps": int(ss.live_dur)}
    ev.update({"outage": {"feeder": n}, "concentrator": {"concentrator": n}, "meter": {"meters": [n]}}[kind])
    return ev


def live_text(ev):
    what = (f"outage of feeder {ev['feeder']}" if ev["type"] == "outage" else
            f"data concentrator {ev['concentrator']} fails" if "concentrator" in ev else f"meter {ev['meters'][0]} stops")
    return f"{fmt_hm(int(ev['hour'] * 4))} {what}, {fmt_int(ev['duration_steps'] * 15)} min"


def live_add():
    ss.live_error = None
    if len(ss.live_events) >= 4:
        ss.live_error = "At most 4 injected events per day."
        return
    ss.live_events = ss.live_events + [live_event()]


def live_clear():
    ss.live_events, ss.live_error = [], None


def live_inject():
    """Recompute the base day with the injected events (shahid.live: the stored pipeline, SIMULATED), then open it.
    Runs in the callback, before the widgets of the next run exist, so the bound scenario and cursor can be set."""
    events = ss.live_events or [live_event()]
    try:
        from shahid import live as live_mod  # imported on first use: it loads the simulator
        live_mod.validate(ss.live_base, events)  # a plain sentence a presenter can act on
    except ValueError as err:
        ss.live_error = str(err)[:1].upper() + str(err)[1:].rstrip(".") + "."
        return
    except Exception:  # an unreadable parameter file or a failed import: the same boundary as the run below
        traceback.print_exc()
        ss.live_error = LIVE_FAILED
        return
    try:
        with st.spinner("Recomputing the simulated day with the injected events: a few seconds once warm, "
                        "the first run after start takes longer"):
            live_mod.run(ss.live_base, events, out=state.LIVE)
    except Exception:  # the console boundary: no traceback on the projector; the stored days stay usable (D11)
        traceback.print_exc()  # catching everything may hide a bug, so the traceback goes to stderr, never lost
        ss.live_error = LIVE_FAILED
        return
    ss.live_error, ss.live_events = None, list(events)
    ss.scenario = state.LIVE_NAME
    ss.cursor = state.spec(state.LIVE_NAME)["default_cursor"]
    ss.sel = None


def act(g, action, reason_key, replacement_key=None):
    """Record an operator action. Override, Defer and Escalate need a reason; Override also the replacement cause.
    The console records the decision only: it never dispatches a crew or contacts a customer (I5)."""
    reason = ss.get(reason_key, "")
    repl = ss.get(replacement_key) if action == "OVERRIDDEN" else None
    try:
        oplog.require(action, reason, repl)
        oplog.append_action(OPLOG, g["hash"], action, ss.get("operator", "operator"), reason,
                            seconds=time.time() - (ss.opened_at or time.time()), scenario=g["scenario"],
                            replacement=repl, flag=state.trust_flag(g, ss.cursor, action))
        ss.sel, ss.act_error = None, None
    except (ValueError, OSError) as err:
        ss.act_error = str(err)


# ---- needed files: a plain message, not a traceback ------------------------------------------------------
_missing = state.missing_files()
if _missing:
    st.error("The console cannot start: missing " + ", ".join(_missing) + ". Run `python -m shahid.demo_day` from "
             "the repository root (the other files come with the repository), then reload.")
    st.stop()

# ---- sidebar: scenario, replay, session, evaluation, about, export ------------------------------------------
names = list(state.scenarios())
with st.sidebar:
    st.html('<div class="micro">Scenario</div>')
    name = st.selectbox("Scenario", names, key="scenario", bind="query-params", on_change=scenario_changed,
                        label_visibility="collapsed")
    sp = state.spec(name)
    st.caption(sp["description"])
    st.caption(state.POLICY_LABEL)
    st.html('<ul class="shows">' + "".join(f"<li>{s}</li>" for s in sp["shows"]) + "</ul>")
    st.html('<div class="micro">Replay</div>')
    st.select_slider("Replay time", list(range(state.INTERVALS)), value=sp["default_cursor"], format_func=fmt_hm,
                     key="cursor", bind="query-params")
    with st.container(horizontal=True, gap="small"):
        st.button("Step", icon=":material/skip_next:", on_click=step)
        st.button("Next event", icon=":material/fast_forward:", on_click=next_event, help="Jump to the next silent group")
    playing = st.toggle("Play", key="playing")
    speed = st.select_slider("Seconds per interval", SPEEDS, value=1.0, key="speed")
    if name != state.LIVE_NAME and STAGE_PAGE.is_file():  # a live injection is recomputed here only: not in the stage
        st.link_button("Open in the 3D stage", f"app/static/shahid-stage.html?s={name}&t={ss.cursor}",
                       icon=":material/view_in_ar:", width="stretch",
                       help="SHAHID Stage: the same replay in 3D, paused at this day and replay time (a new tab)")
    st.html('<div class="micro">Session</div>')
    st.text_input("Operator", "operator", key="operator")
    if st.button("Reset session", icon=":material/restart_alt:"):
        oplog.reset(OPLOG)
        ss.sel = None
        st.rerun()
    with st.expander("Evaluation", icon=":material/science:"):
        evaluate = st.toggle("SIMULATION EVALUATION — labels are not available to the detector",
                             disabled=ss.get("presentation", False), key="evaluation")
        st.caption("Decision 0007: an evaluation tool, not part of the operator path.")
    with st.expander("About", icon=":material/info:"):
        st.caption("Preview of the operator screen of proposal Section V-C (decisions 0006, 0007). See ui/README.md and "
                   "docs/LIMITATIONS.md.")

scn = load_scenario(name)
c = ss.cursor
log = oplog.read(OPLOG)
chain = oplog.verify_log_ex(OPLOG)  # total: (ok, reason, line), never raises
ok_chain, chain_reason, bad_line = chain
anchor = oplog.read_anchor(OPLOG)
ss.chain_anchor = anchor  # also kept in the session, where the Audit view reads it
ctx = {"name": name, "scn": scn, "c": c, "log": log, "thr": state.thresholds(),
       "snr_limit": state.resolution_snr(), "select": select, "goto": goto, "oplog_path": OPLOG,
       "fast_seconds": oplog.FAST_SECONDS, "act": act, "act_error": ss.act_error, "chain": chain, "anchor": anchor,
       "presentation": ss.get("presentation", False), "load": load_scenario}

with st.sidebar:
    with st.expander("Live injection", icon=":material/bolt:", expanded=name == state.LIVE_NAME):
        st.caption("SIMULATED. Injects events into the last simulated day and recomputes it with the frozen detector "
                   "and the same policy; not real-time data, and nothing is measured.")
        bases = [k for k in names if k != state.LIVE_NAME]
        st.selectbox("Base day", bases, index=bases.index("calm") if "calm" in bases else 0, key="live_base")
        st.radio("Event", list(LIVE_KINDS), key="live_kind")
        n_max = (len(scn["meter_id"]) if LIVE_KINDS[ss.live_kind] == "meter" else max(scn["feeder"]) + 1) - 1
        st.number_input("Feeder, concentrator or meter", min_value=0, max_value=n_max, value=min(3, n_max), step=1,
                        key=f"live_target_{LIVE_KINDS[ss.live_kind]}")
        st.select_slider("Start", list(range(96)), value=40, format_func=fmt_hm, key="live_time")
        st.select_slider("Duration", list(range(1, 17)), value=8, format_func=lambda n: f"{fmt_int(n * 15)} min",
                         key="live_dur")
        with st.container(horizontal=True, gap="small"):
            st.button("Add", icon=":material/add:", on_click=live_add, help="Add this event to the day (up to 4)")
            st.button("Inject and decide", icon=":material/bolt:", type="primary", on_click=live_inject,
                      help="Recompute the day with the added events, or with this one event if none was added")
            st.button("Clear", icon=":material/clear_all:", on_click=live_clear)
        if ss.live_events:
            st.html('<ul class="shows">' + "".join(f"<li>{live_text(e)}</li>" for e in ss.live_events) + "</ul>")
        if ss.live_error:
            st.error(ss.live_error, icon=":material/error:")
    st.download_button("Export shift report", state.shift_report(name, scn, c, log), file_name=f"shift_report_{name}.md",
                       mime="text/markdown", icon=":material/download:", type="primary", width="stretch")

presentation = ss.get("presentation", False)  # its larger type is a rule of the one stylesheet (ui/theme.py)


def selected():
    """The selected group, resolved when needed (a click in the main panel can change it)."""
    if not (ss.sel and ss.sel[0] == name):
        return None
    g = next((x for x in scn["groups"] if x["index"] == ss.sel[1]), None)
    return None if g is None or state.status(g, c) == "hidden" else g  # hidden: replay moved before detection


# ---- top bar (sticky, glass: the topbar key carries the style) ---------------------------------------------------
with st.container(key="topbar"):
    tl, tj, tp = st.columns([6.6, 1.8, 1.6], vertical_alignment="center", gap="small")
tl.html('<div class="topbar" style="justify-content:space-between">'
        '<div class="topbar"><span class="brand">' + tile("bolt", TEXT) + '<span class="mark">SHAHID</span></span>'
        + chip(scn["grid"]) + chip("detector v1 (frozen)") + "</div>"
        '<div class="topbar">' + chip(f"scenario · {name}", "chip-active") + chip(f"window 00:00–{fmt_hm(c)}")
        + chip(f"{fmt_num(speed, 1)} s / interval" + (" · playing" if playing else "")) + "</div>"
        f'<div class="topbar"><span class="clock">{scn["day0"]:%Y-%m-%d} {fmt_hm(c)}</span>'
        + chip("LINK: SIMULATED REPLAY", "chip-amber")
        + (chip(f"chain intact · {fmt_int(len(log))}" + ("" if anchor else " · no anchor"), "chip-ok", chain_reason)
           if ok_chain else chip("chain broken" + ("" if bad_line is None else f" · line {fmt_int(bad_line)}"), "chip-bad", chain_reason))
        + f'</div></div><div class="simline">{BANNER}</div>')
with tj:
    st.text_input("Jump", key="jump", on_change=jump, placeholder="m042 · 7 · 10:15", label_visibility="collapsed",
                  icon=":material/search:")
    if ss.get("jump_hint"):
        st.caption(ss.jump_hint)
with tp:
    initials = "".join(w[0] for w in ss.get("operator", "operator").split()[:2]).upper() or "OP"
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.html(f'<span class="avatar">{initials}</span>')
        st.toggle("Present", key="presentation")  # recording aid: larger type; evaluation toggle disabled

if not ok_chain:
    st.error(f"Operator log: the chain does not verify. {chain_reason}"
             + ("" if bad_line is None else f" (line {fmt_int(bad_line)})")
             + ". Readable entries are still shown; do not rely on this log. Reset session archives it.",
             icon=":material/gpp_bad:")
if name == state.LIVE_NAME:
    st.warning("LIVE INJECTION · SIMULATED — the day was recomputed just now with the events entered in the sidebar; "
               "the detector sees only the simulated meter and transformer readings, never the injection itself. "
               "Not real-time data and not a measurement.", icon=":material/bolt:")
if not scn["log_check"][0]:
    st.warning(f"Decision log of this scenario does not verify: {scn['log_check'][1]}. The replay is shown, "
               "but its chain of evidence is not intact.", icon=":material/gpp_maybe:")

# ---- icon rail + main ----------------------------------------------------------------------------------------
rail, main = st.columns([0.045, 1], gap="small")
with rail, st.container(key="rail", gap="small"):
    for v, ic in VIEWS.items():
        st.button(ic, key=f"nav_{v}", help=v, on_click=goto, args=(v,),
                  type="primary" if ss.view == v and not (evaluate and not presentation) else "tertiary")
    st.button(":material/science:", key="nav_Evaluation", disabled=not evaluate or presentation,
              help="Simulation evaluation — enable the toggle under Evaluation in the sidebar (decision 0007)",
              type="primary" if evaluate and not presentation else "tertiary")

view = ss.view if ss.view in VIEWS else "Situation"
with main, st.container(key="view_" + ("Evaluation" if evaluate and not presentation else view)):
    g = selected()
    ctx["selected"] = g
    if evaluate and not presentation:
        from panels import evaluation  # only reachable through the explicit toggle (decision 0007)
        evaluation.render(ctx)
    elif view == "Situation":
        situation.render(ctx, g)
    elif view in ("Queues", "Network", "Trace"):
        left, right = st.columns([2.3, 1], gap="small")
        with left:
            if view == "Queues":
                queues.render(ctx)
            elif view == "Network":
                network.render(ctx, load_topology(scn["grid"]), g)
            else:
                trace.render(ctx, g)
        with right:
            g = selected()
            if g is not None:
                detail.render(ctx, g)
            else:
                situation.health(ctx, state.kpis(scn, c, log))
    elif view == "Audit":
        audit.render(ctx)
    elif view == "Trust":
        trust.render(ctx)
    elif view == "Collective":
        collective.render(ctx)


@st.fragment(run_every=speed if playing else None)
def ticker():
    if ss.get("playing") and ss.cursor < state.INTERVALS - 1:
        ss.cursor += 1
        st.rerun(scope="app")


ticker()
