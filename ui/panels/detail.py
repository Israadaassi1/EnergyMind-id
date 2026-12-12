"""V3: selected-item hero card — the method at one glance (expected vs visible energy, posterior scale,
explanation verbatim from shahid.explain, meta strip, operator actions)."""
import math

import altair as alt
import pandas as pd
import streamlit as st

import state
from theme import (AXIS, COLORS, FAINT, GLYPH, ROUND, SHORT, TEXT, chart_base, chip, fmt_hm, fmt_int, fmt_kwh, fmt_num,
                   fmt_p, mono, tile)

HANDLED = {"HUMAN": "human", "AUTOMATED": "automatic", "WATCH": "watch"}
ACTION_ICON = {"HUMAN": ":material/person:", "AUTOMATED": ":material/bolt:", "WATCH": ":material/hourglass_top:"}
ACTIONS = [("Approve", "APPROVED", ":material/check:"), ("Override", "OVERRIDDEN", ":material/swap_horiz:"),
           ("Defer", "DEFERRED", ":material/schedule:"), ("Escalate to supervisor", "ESCALATED", ":material/supervisor_account:")]


def bars(g, lead=None):
    """Expected energy (spread if only data were lost) and visible energy at the transformer (spread
    if power were lost), at the decided lead or a given lead. kWh, as stored."""
    ev = g["leads"][g["decided_lead"] if lead is None else lead]
    return pd.DataFrame([
        {"what": "Expected if only data lost", "kwh": ev["M"], "lo": ev["M"] - ev["sd_C"], "hi": ev["M"] + ev["sd_C"],
         "spread": ev["sd_C"], "colour": COLORS["COMMS_FAILURE"]},
        {"what": "Visible at transformer", "kwh": ev["R"], "lo": ev["R"] - ev["sd_O"], "hi": ev["R"] + ev["sd_O"],
         "spread": ev["sd_O"], "colour": FAINT}])


def waterfall(g, thr, lead=None):
    """Log-odds of a communication failure: prior, likelihood ratio, posterior, and the band edges."""
    L = g["decided_lead"] if lead is None else lead
    post = g["leads"][L]["posterior_comms"]
    prior = math.log(thr["prior_comms"] / (1 - thr["prior_comms"]))
    edge = math.log((1 - thr["abstain_band"]) / thr["abstain_band"])
    llr = g["leads"][L]["llr"]
    return {"prior_logodds": prior, "llr": llr, "posterior": post, "lead": L,
            "posterior_logodds": None if llr is None else prior + llr, "band_edge_logodds": edge}


def accumulation(g):
    return pd.DataFrame([{"lead": x["lead"], "R": x["R"], "M": x["M"], "M_lo": x["M"] - x["sd_C"],
                          "M_hi": x["M"] + x["sd_C"], "posterior_comms": x["posterior_comms"]} for x in g["leads"]])


def whiskers(b):
    """Two whisker bars on one shared kWh scale (mean marker, one spread each side, zero rule)."""
    y = alt.Y("what:N", sort=None, axis=None)
    base = alt.Chart(b)
    ch = (alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=COLORS["OUTAGE"], strokeDash=[3, 3]).encode(x="x:Q")
          + base.mark_rule(strokeWidth=6, opacity=0.45, **ROUND).encode(
              y=y, x=alt.X("lo:Q", title=None, axis=alt.Axis(**AXIS, tickCount=4, format=".1f")),
              x2="hi:Q", color=alt.Color("colour:N", scale=None))
          + base.mark_tick(thickness=3, size=16).encode(y=y, x="kwh:Q", color=alt.value(TEXT)))
    return chart_base(ch.properties(height=64, padding={"left": 6, "right": 18, "top": 4, "bottom": 2}))


def pscale(p, band):
    if p is None:
        return '<div class="scale-ends"><span>posterior not computed: expected energy too small for the balance</span></div>'
    lo, hi = band * 100, (1 - band) * 100
    return (f'<div class="scale"><div class="band" style="left:{lo}%;width:{hi - lo}%"></div>'
            f'<div class="mk" style="left:calc({p * 100}% - 2px)"></div></div>'
            '<div class="scale-ends"><span>0 · outage</span><span>abstention band</span><span>comms failure · 1</span></div>')


def header(scn, g, c):
    final = state.status(g, c) == "decided"
    v = state.shown(g, c)
    f = state.feeder_of(scn, g)
    where = f"feeder {fmt_int(f)}" if f is not None else "several feeders"
    title = {"OUTAGE": "Outage verdict", "UNCERTAIN": "Uncertain — abstained", "COMMS_FAILURE": "Communication-failure verdict",
             "UNSUPPORTED": "Unsupported — no verdict given", "UPSTREAM": "Upstream item — no verdict given"}[v]
    if not final:
        title = "Evidence accumulating"
    st_chip = chip("decided", f"chip-{v}") if final else chip("forming", "chip-amber")
    return v, (f'<div class="feed-row">{tile(GLYPH[v], COLORS[v], 20)}<div>'
               f'<div class="card-title">{title} {st_chip}</div>'
               f'<div class="kpi-sub" style="margin-top:2px">{fmt_int(g["n_meters"])} m · {where} · {fmt_hm(g["onset"])}</div>'
               '</div></div>')


def render(ctx, g):
    """Hero card for group g, or None when nothing is selected (the caller shows grid health instead)."""
    scn, c, thr = ctx["scn"], ctx["c"], ctx["thr"]
    final = state.status(g, c) == "decided"
    lead = None if final else state.lead_at(g, c)
    L = g["decided_lead"] if final else lead
    ev = g["leads"][L]
    v, head = header(scn, g, c)
    with st.container(key=f"card_hero_{v}_{g['index']}"):
        st.html(head)
        held = state.withheld(g)  # addendum F: no figure of the evidence, whatever the lead (forming or decided)
        if not held:
            a, b = st.columns(2)
            a.html(f'<div class="micro">Expected if only data lost</div><div class="hero-num" style="color:{COLORS["COMMS_FAILURE"]}">'
                   f'{fmt_kwh(ev["M"], False)}<span class="unit">kWh ± {fmt_num(ev["sd_C"])}</span></div>')
            b.html(f'<div class="micro">Visible at transformer</div><div class="hero-num">'
                   f'{fmt_kwh(ev["R"], False)}<span class="unit">kWh ± {fmt_num(ev["sd_O"])}</span></div>')
            st.altair_chart(whiskers(bars(g, L)), alt="Expected and visible energy with one spread each")
        w = waterfall(g, thr, L)
        if not held:  # addendum F: no score for a withheld verdict
            st.html(f'<div class="micro">Evidence strength for a communication failure · {mono(fmt_p(w["posterior"]))}</div>'
                    + pscale(w["posterior"], thr["abstain_band"]))
            st.caption("a score from zero to one, not a frequency: likelihood ratio combined with the prior · "
                       f"prior {fmt_num(thr['prior_comms'])} · log-LR {fmt_num(w['llr'])} · "
                       + (f"decided at lead {fmt_int(L)}" if final else f"lead {fmt_int(L)} of {fmt_int(state.L_MAX)}, not final"))
        st.markdown(state.explanation(g) if final else "The explanation is issued when the verdict is final.")
        if held and not final:
            st.caption("The transformer meter cannot serve as the witness for this group: no figure of the evidence is shown.")
        rec = g["record"]
        if final and rec.get("runner_up") and not held:
            st.caption(f"Alternative cause considered: {SHORT[rec['runner_up']]}")
        peers = st.session_state.get("coll_summary")
        if final and not held and peers and peers.get("peer_signatures") is not None:  # after an exchange; addendum F
            from shahid import signatures  # a withheld verdict shows no evidence, so no peer counts either
            counts = {(r["cause"], r["size_class"], r["lead"]): r["count"] for r in peers["peer_signatures"]}
            st.caption(signatures.peer_note(counts, g["n_meters"], g["decided_lead"]) + " " + signatures.SIMULATED_PEERS)
        esc = g["escalation"]
        cs = state.case(scn, g, c) if final else None
        st.html('<div class="meta-strip">'
                f'<div><span>Onset</span><b class="mono">{fmt_hm(g["onset"])}</b></div>'
                f'<div><span>Decided</span><b class="{"mono" if final else ""}">{fmt_hm(g["decided_i"]) if final else "pending"}</b></div>'
                f'<div><span>Handled</span><b>{HANDLED[esc["handled_by"]] if cs is None or cs["state"] != "escalated" else "human (re-check)"}</b></div>'
                f'<div><span>Rule</span><b title="{esc["action"]}">{esc["rule"].split("-")[0]}</b></div></div>')
        if final:
            al = state.action_line(g, cs)  # what the rule does, and who acts (route text verbatim, I6)
            st.info(al["text"], icon=ACTION_ICON[al["who"]])
            for note in state.policy_notes(g, cs, c, with_route=False):  # templates only (I6)
                st.info(note, icon=":material/schedule:" if cs["state"] == "pending" else ":material/rule:")
        r = state.resolution(g, ctx["snr_limit"])
        if final and r["below"] and not held:
            st.warning(f"Signal-to-noise {fmt_num(r['snr'], 1)} is below the measured resolution limit "
                       f"({fmt_num(r['limit'], 1)}, Section VI-D): in simulation the balance gives the right cause less "
                       "than 90% of the time at this level. Treat the verdict with extra care.", icon=":material/visibility_off:")
        if final and "act" in ctx:
            last = state.acted(ctx["log"]).get(g["hash"])
            if last == "ESCALATED":
                st.info("Escalated to the supervisor lane. Nothing is dispatched and no customer is contacted from here.",
                        icon=":material/supervisor_account:")
            st.text_input("Reason", key=f"reason_{g['hash']}", label_visibility="collapsed",
                          placeholder="Reason (required to override, defer or escalate)")
            others = [k for k in ("OUTAGE", "COMMS_FAILURE", "UNCERTAIN") if k != state.shown(g)]  # a withheld group offers all three
            st.selectbox("Override: replacement cause", others, key=f"repl_{g['hash']}", format_func=lambda k: SHORT[k],
                         help="Used only by Override: the cause you judge it to be instead")
            with st.container(horizontal=True, gap="small"):
                for label, action, ic in ACTIONS:
                    st.button(label, icon=ic, key=f"{action}_{g['hash']}", on_click=ctx["act"],
                              args=(g, action), kwargs={"reason_key": f"reason_{g['hash']}",
                                                        "replacement_key": f"repl_{g['hash']}"},
                              type="primary" if action == "APPROVED" else "secondary")
            if ctx.get("act_error"):
                st.warning(ctx["act_error"])
