"""V7: over-trust and under-trust instrumentation (proposal Section V-C).

Track record and override outcomes are computed from SIMULATED outcomes (results/demo/*_eval.json,
written by shahid.demo_eval). They stand in for field confirmations, which do not exist in Phase 1.
"""
import json

import altair as alt
import pandas as pd
import streamlit as st

import state
from theme import AXIS, COLORS, GLYPH, SHORT, chart_base, empty_state, fmt_int, fmt_pct, gradient, section, tile


def outcomes():
    """(scenario, group index) -> simulated true cause, from every replayed scenario."""
    out = {}
    for f in sorted(state.DEMO.glob("*_eval.json")):
        name = f.name[: -len("_eval.json")]
        for i, g in enumerate(json.loads(f.read_text(encoding="utf8"))["group_truth"]):
            out[(name, i)] = (g["verdict"], g["truth"])
    return out


def track_record(oc):
    """Share of decided verdicts of each class that the simulated outcome confirms."""
    rows = []
    for k in ("OUTAGE", "COMMS_FAILURE"):
        v = [t for (verdict, t) in oc.values() if verdict == k]
        rows.append({"verdict": k, "decided": len(v), "confirmed": sum(t == k for t in v),
                     "share_confirmed": sum(t == k for t in v) / len(v) if v else None})
    return pd.DataFrame(rows)


def override_stats(entries, groups_by_hash, oc):
    acts = [e for e in entries if e["action"] in ("APPROVED", "OVERRIDDEN")]
    ov = [e for e in acts if e["action"] == "OVERRIDDEN"]
    res = []
    for e in ov:
        g = groups_by_hash.get(e["item"])
        if g:
            verdict, truth = oc.get((g["scenario"], g["index"]), (None, None))
            res.append({"onset": g["onset"][11:16], "verdict": verdict, "simulated outcome": truth,
                        "override was right": truth is not None and truth != verdict, "reason": e["reason"]})
    return {"rate": len(ov) / len(acts) if acts else None, "n": len(acts), "overrides": pd.DataFrame(res)}


CAPTION = "simulated outcomes standing in for field confirmations (decision 0007)"


EVAL_LABEL = "evaluation only: uses simulated truth, never shown to an operator"
EVAL_KEY = "trust_eval"


def render(ctx):
    """Operator part (approval times, audit sample, override count) always; the part that reads simulated
    truth (track record, override outcomes) only behind the explicit evaluation switch (finding 9)."""
    evaluation = st.toggle("Evaluation view: " + EVAL_LABEL, key=EVAL_KEY, disabled=ctx.get("presentation", False))         and not ctx.get("presentation", False)
    groups = {g["hash"]: g for g in ctx["scn"]["groups"]}
    oc = outcomes() if evaluation else None  # the only call that opens *_eval.json in this view
    left, right = st.columns([1.4, 1], gap="small")
    with left:
        if evaluation:
            with st.container(key="card_track"):
                tr = track_record(oc)
                st.html(section("Track record per verdict class", "verified", note="all replayed scenarios · EVALUATION ONLY") + "".join(
                    f'<div class="probrow" style="grid-template-columns:150px 1fr 150px"><span class="lead">{tile(GLYPH[r.verdict], COLORS[r.verdict])} '
                    f'{SHORT[r.verdict]}</span><div class="bar"><i style="width:{0 if r.share_confirmed is None else 100 * r.share_confirmed}%;'
                    f'--c:{COLORS[r.verdict]}"></i></div><b>{fmt_int(r.confirmed)} confirmed of {fmt_int(r.decided)}</b></div>'
                    for r in tr.itertuples()))
                st.caption(EVAL_LABEL + "; " + CAPTION)
        else:
            with st.container(key="card_track"):
                st.html(section("Track record per verdict class", "verified")
                        + empty_state("lock", "Track record is hidden.",
                                      "It compares verdicts with simulated truth, which an operator never has. Switch on the "
                                      "evaluation view above to see it; " + EVAL_LABEL + "."))
        with st.container(key="card_overrides"):
            acts = [e for e in ctx["log"] if e["action"] in ("APPROVED", "OVERRIDDEN")]
            ov = [e for e in acts if e["action"] == "OVERRIDDEN"]
            st.html(section("Overrides this session", "swap_horiz")
                    + f'<div class="railcard">{fmt_pct(len(ov), len(acts)) + " of approve or override actions" if acts else "no approve or override action yet"}'
                    '</div>')
            flagged = {f: sum(e.get("flag") == f for e in ctx["log"]) for f in ("override_strong", "approved_fits_neither")}
            st.html(section("Trust flags this session", "flag", note="counted from the operator log")
                    + f'<div class="railcard">{fmt_int(flagged["override_strong"])} override(s) of strong evidence (strength '
                    '&gt;0.999 or &lt;0.001, or a balance beyond the measured resolution) · '
                    f'{fmt_int(flagged["approved_fits_neither"])} approval(s) of an item that fits neither cause</div>')
            if ov:
                st.dataframe(pd.DataFrame([{"item onset": groups[e["item"]]["onset"][11:16] if e["item"] in groups else "other scenario",
                                            "replacement": e.get("replacement", ""), "reason": e["reason"]} for e in ov]),
                             hide_index=True, alt="Overrides with their replacement cause and reason")
            if evaluation:
                o = override_stats(ctx["log"], groups, oc)
                if len(o["overrides"]):
                    st.caption(EVAL_LABEL)
                    st.dataframe(o["overrides"], hide_index=True, alt="Overrides with their simulated outcome")
    with right:
        with st.container(key="card_fast"):
            secs = pd.DataFrame([{"seconds": e["seconds"], "fast": e.get("fast", False)} for e in ctx["log"]
                                 if e["action"] == "APPROVED" and "seconds" in e], columns=["seconds", "fast"])
            st.html(section("Approval time", "timer", note=f"under {fmt_int(ctx['fast_seconds'])} s flagged"))
            if len(secs):
                st.altair_chart(chart_base(alt.Chart(secs).mark_bar(cornerRadiusEnd=4).encode(
                    x=alt.X("seconds:Q", bin=alt.Bin(maxbins=20), title="seconds from opening the item to approval",
                            axis=alt.Axis(**AXIS)),
                    y=alt.Y("count()", title=None, axis=alt.Axis(**AXIS)),
                    color=alt.condition("datum.fast", alt.value(gradient(COLORS["OUTAGE"], 0.95, 0.35)),
                                        alt.value(gradient(COLORS["REPORTING"], 0.85, 0.25)))
                ).properties(height=140)), alt="Approval-time distribution")
                st.caption(f"Fast approvals: {fmt_pct(int(secs.fast.sum()), len(secs))}")
            else:
                st.html(empty_state("timer", "No approval yet in this session."))
        with st.container(key="card_auditq"):
            q = state.queues(ctx["scn"], ctx["c"], ctx["log"])
            st.html(section("Random audit sample", "fact_check",
                            note=f"{fmt_pct(state.AUDIT_SHARE)} of automatic closures (comms verdicts handled automatically, "
                                 "re-check and watch closures)")
                    + f'<div class="railcard">{fmt_int(len(q["AUDIT"]))} pending at this replay time</div>')
            st.button("Open audit sample", icon=":material/fact_check:", on_click=ctx["goto"], args=("Queues",))
