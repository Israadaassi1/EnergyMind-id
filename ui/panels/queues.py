"""V2: the three queues, never merged, and the separate audit sample."""
import pandas as pd
import streamlit as st

import state
from theme import ICONS, SHORT, TABS, empty_state, fmt_int, fmt_p, fmt_pct, section

HANDLED = {"HUMAN": "human", "AUTOMATED": "automatic (provisional)", "WATCH": "watch (provisional)"}
EMPTY = {"OUTAGE": "No outage verdict is waiting for approval.",
         "UNCERTAIN": "No abstained group is waiting for a person.",
         "COMMS_FAILURE": "No communication-failure verdict is waiting for confirmation.",
         "PROVISIONAL": "No provisional item is waiting for its re-check.",
         "SUPERVISOR": "Nothing has been escalated to a supervisor in this session.",
         "METER_HEALTH": "The weekly meter-health review found nothing at this replay time.",
         "AUDIT": "No automatic closure fell into the random audit sample."}  # PLANNED and FLAGS show only when non-empty


def _status(scn, g, c):
    cs = state.case(scn, g, c)
    if cs["state"] == "pending":
        return f"provisional, re-check due {g['route']['recheck']['due_at'][11:16]}"
    return "escalated by re-check" if cs["state"] == "escalated" else "open"


def rows(items, c, scn):
    return pd.DataFrame([{"onset": pd.Timestamp(g["onset"]).to_pydatetime(), "meters": g["n_meters"],
                          "item": SHORT[state.shown(g)],
                          "p_comms": "—" if state.withheld(g) else fmt_p(g["posterior_comms"]),
                          "evidence": [] if state.withheld(g) else [x["R"] for x in g["leads"]],
                          "waiting": c - state.case(scn, g, c)["entered_i"],
                          "handled_by": HANDLED[g["route"]["handled_by"]],
                          "status": _status(scn, g, c)}
                         for g in items],
                        columns=["onset", "meters", "item", "p_comms", "evidence", "waiting", "handled_by", "status"])


COLUMNS = {
    "onset": st.column_config.DatetimeColumn("Onset", format="HH:mm"),
    "meters": st.column_config.NumberColumn("Meters", format="%d"),
    "item": st.column_config.TextColumn("Item"),
    "p_comms": st.column_config.TextColumn("Comms strength"),  # fmt_p text: never a rounded 1.000
    "evidence": st.column_config.LineChartColumn("Visible energy by lead"),
    "waiting": st.column_config.NumberColumn("Waiting", format="%d int"),
    "handled_by": st.column_config.TextColumn("Handled by"),
    "status": st.column_config.TextColumn("Status"),
}


def render(ctx):
    scn, c = ctx["scn"], ctx["c"]
    q = state.queues(scn, c, ctx["log"])
    decided = sum(state.status(g, c) == "decided" for g in scn["groups"])
    keys = (*state.QUEUE_ORDER, *state.LANES, *(k for k in state.OPTIONAL_LANES if q[k]))  # runtime-hook lanes
    picked = ctx.get("selected")
    box = st.container(key="card_queues")  # the queue tabs sit in one card like every other block
    box.html(section("Queues", "inbox", note=state.POLICY_LABEL))
    tabs = box.tabs([f"{ICONS[k]} {TABS[k]} · {fmt_int(len(q[k]))}" for k in keys])
    for tab, key in zip(tabs, keys):
        with tab:
            if key == "AUDIT":
                st.caption(f"A random {fmt_pct(state.AUDIT_SHARE)} of automatic closures (communication verdicts handled automatically, groups the re-check or the watch closed), "
                           "kept apart from the three queues (over-trust check).")
            if key == "PROVISIONAL":
                st.caption("Automatic or watched items with an open re-check, counted from the silence onset. They are not "
                           "human work: if the re-check fails the item moves to a person's queue with its reason.")
            if key == "SUPERVISOR":
                st.caption("Items an operator escalated, with the reason in the Audit view. A supervisor lane is a "
                           "hand-over: it does not dispatch a crew or contact a customer.")
            if key == "METER_HEALTH":
                st.caption("Weekly meter-health review (protocol 12, rules R1 replay and R2 frozen; M1/M2 need a longer history "
                           "than this 15-day demo world holds; on a longer world they appear as runtime flags, never as "
                           "findings). Read-only: it proposes, it never dispatches a crew, "
                           "disconnects or bills a customer. A replay finding (H5) is for the integrity investigator only.")
            if key == "PLANNED":
                st.caption("Groups a runtime rule sent to a person as announced planned work: inform the operator only. "
                           "Nothing is dispatched and nothing is closed automatically.")
            if key == "FLAGS":
                st.caption("Flags raised by a runtime check. A flag is never a verdict and never changes a route: "
                           "a person reads it and decides. A drift flag (protocol 12 M1/M2) is a prompt to look: drift "
                           "was measured not detectable (P12-03, P12-05).")
            if not q[key]:
                with st.container(key=f"card_empty_{key}"):
                    st.html(empty_state("inbox", EMPTY[key], f"{fmt_int(decided)} groups decided by this replay time; "
                                        f"{fmt_int(len(q[key]))} of them open here. Items leave a queue when approved, "
                                        "overridden or escalated."))
                continue
            if key == "METER_HEALTH":
                st.dataframe(pd.DataFrame([{"meter": f["meter"], "week": f["week"], "rule": f["rule"], "class": f["class"],
                                            "who decides": f["who"], "status": f["status"], "explanation": f["text"]}
                                           for f in q[key]]), hide_index=True, key=f"q_{key}_{ctx['name']}")
                continue
            if key == "FLAGS":
                st.dataframe(pd.DataFrame([{"kind": f["kind"], "meters": ", ".join(f["meters"]), "text": f["text"]}
                                           for f in q[key]]), hide_index=True, key=f"q_{key}_{ctx['name']}")
                continue
            sel = st.dataframe(rows(q[key], c, scn), hide_index=True, column_config=COLUMNS,
                               on_select="rerun", selection_mode="single-row", key=f"q_{key}_{ctx['name']}",
                               alt=f"{TABS[key]} queue")
            # the grid keeps its old row index after the selected item leaves the queue: ignore it then
            if sel.selection.rows and sel.selection.rows[0] < len(q[key]):
                picked = q[key][sel.selection.rows[0]]
                ctx["select"](picked)
    from panels import trace  # the balance behind the selected item, below the queue
    with st.container(key="card_queue_trace"):
        st.html(section("Grid balance — selected item", "show_chart"))
        ch, shown = trace.chart(scn, c, picked, height=260)
        st.html(trace.legend(shown))
        st.altair_chart(ch, alt="Grid balance behind the selected queue item")
        st.caption(trace.CAPTION)
