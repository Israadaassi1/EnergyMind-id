"""Collective view (T41): one exchange of the three-node sharing protocol, run on files and shown step by step.

SIMULATED and a demonstration: shahid.collective writes the bulletins, the coordinator's hash-chained log and a
summary under ui/collective/<run> (git-ignored). It reports what this exchange did, never a rate.
"""
import pandas as pd
import streamlit as st

import state
from theme import chip, fmt_int, fmt_num, section

RUN_LABELS = {
    "honest": "All three nodes honest",
    "poisoned": "A member with a valid key sends narrowed parameters",
    "tampered": "One bulletin is altered after it was signed",
    "privacy": "One bulletin carries a meter id",
}
LEADS = 6  # per-lead positions of the shared vectors (shahid.p13_poisoning.NL)


def console_events(ctx):
    """This console's confirmed events (shahid.signatures): its operator log's last decision on each verdict of
    any scenario it names, with the class the operator was shown."""
    from shahid import signatures
    items = {}
    for name in sorted({e.get("scenario") for e in ctx["log"] if e.get("scenario")}):
        try:  # a scenario that is no longer there (an old live day) or is malformed has no items to confirm
            found = {g["hash"]: {"cause": state.shown(g), "lead": int(g["decided_lead"]),
                                 "n_meters": int(g["n_meters"])} for g in ctx["load"](name)["groups"]}
        except (OSError, ValueError, KeyError, TypeError):
            continue
        items.update({h: v for h, v in found.items() if v["n_meters"] >= 1})
    return signatures.events_from_log(ctx["log"], items)


def run_exchange(events):
    from shahid import collective  # imported on use: reads results/p13/evidence.npz
    st.session_state.coll_summary = collective.run(st.session_state.coll_run, console_events=events)


def render(ctx):
    ss = st.session_state
    st.html(section("Collective defence", "share", note="three simulated nodes · SIMULATED"))
    st.caption("Each node signs a bulletin of its noise-shape parameters and writes it to a shared folder; nothing "
               "else leaves a node (no readings, no meter ids, no verdicts). A coordinator checks every bulletin "
               "against the closed schema and the sender's key, logs each exclusion with its reason, and publishes "
               "the median only when at least three bulletins pass. Each node then takes it tighten-only: its "
               "intervals can widen, never narrow. A demonstration of docs/SHARING_PROTOCOL.md, not a measurement.")
    with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
        st.selectbox("Exchange", list(RUN_LABELS), format_func=lambda k: RUN_LABELS[k], key="coll_run")
        st.button("Run exchange", icon=":material/share:", type="primary", on_click=run_exchange,
                  args=(console_events(ctx),))
    s = ss.get("coll_summary")
    if not s or s["run"] != ss.get("coll_run"):
        st.info("Choose an exchange and press Run exchange.", icon=":material/info:")
        return

    st.html(section("1 · Bulletins received by the coordinator", "inbox"))
    cols = st.columns(len(s["received"]), gap="small")
    for col, r in zip(cols, s["received"]):
        with col, st.container(border=True, key=f"card_node_{r['node']}"):
            st.html(f"<b>{r['node']}</b> " + (chip("accepted", "chip-ok") if r["accepted"] else chip("excluded", "chip-bad")))
            st.caption(r["reason"])

    st.html(section("2 · Aggregate", "merge"))
    n_ok = sum(r["accepted"] for r in s["received"])
    if s["aggregate"] is not None:
        st.success(f"Median of {fmt_int(n_ok)} accepted bulletins published.", icon=":material/merge:")
    else:
        st.warning(f"Only {fmt_int(n_ok)} bulletins passed, fewer than {fmt_int(s['min_peers'])}: no aggregate is "
                   "published and every node keeps its local fit (the exclusion is in the log).",
                   icon=":material/block:")

    st.html(section("3 · What each node takes (tighten-only)", "compress"))
    st.dataframe(pd.DataFrame([{"node": r["node"], "kept its local fit": "yes" if r["kept_local"] else "no",
                                "coordinates widened": fmt_int(r["widened"]),
                                "coordinates narrowed": fmt_int(r["narrowed"])} for r in s["receipts"]]),
                 hide_index=True, width="stretch")
    if s["run"] == "poisoned":
        st.caption("The narrowed bulletin carries a valid signature, so the coordinator accepts it and the median is "
                   "pulled down. Tighten-only is what holds: the table shows how many coordinates each node narrowed.")
    with st.expander("Noise multipliers by lead, local fit and adopted", icon=":material/table:"):
        rows = []
        for r in s["receipts"]:
            for lead in range(LEADS):
                rows.append({"node": r["node"], "lead": fmt_int(lead),
                             "local": fmt_num(r["local"][LEADS + lead], 3), "adopted": fmt_num(r["adopted"][LEADS + lead], 3)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    st.html(section("4 · Failure signatures from peers (context only)", "group"))
    mine = s["shared_events"].get(s["console_node"], 0)
    st.caption(f"This console is node {s['console_node']}. It shared {fmt_int(mine)} confirmed events: its operator's "
               "approvals and overrides of outages and communication failures, as cause, decision lead and size class "
               "only (no time, no meter, no user). The two other nodes share fixed SIMULATED placeholders. Signatures "
               "of an excluded bulletin are not counted. They are shown to a person in the item detail and never "
               "change a verdict, a route or a re-check.")
    if s["peer_signatures"]:
        st.dataframe(pd.DataFrame([{"cause": "outage" if r["cause"] == "OUTAGE" else "communication failure",
                                    "group size": r["size_class"], "decision lead": fmt_int(r["lead"]),
                                    "confirmed by peers": fmt_int(r["count"])} for r in s["peer_signatures"]]),
                     hide_index=True, width="stretch")
    else:
        st.info("No accepted peer bulletin carries a confirmed event.", icon=":material/info:")

    st.html(section("5 · Exchange log", "link"))
    st.html(chip("exchange log verifies", "chip-ok") if s["log_ok"] else chip("exchange log broken", "chip-bad"))
    st.caption(f"Hash-chained, one entry per bulletin, the aggregate decision and each receipt: {s['log']}")
