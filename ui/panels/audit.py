"""V6: the hash-chained operator log, chain verification and a tamper test."""
import json
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

import oplog
from shahid.explain import anchor_path
from theme import chip, empty_state, fmt_hm, fmt_int, mono, section


NL = chr(10)


def verify_text(text, anchor=None):
    """Verify a log given as text (the tamper test edits a copy, never the log file). With the anchor of
    the real log, truncation and a rewrite of the copy are caught too. Always returns (ok, reason, line)."""
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "log.jsonl"
        p.write_text(text if text.endswith(NL) or not text else text + NL, encoding="utf8")
        if anchor:
            anchor_path(p).write_text(json.dumps(anchor, sort_keys=True), encoding="utf8")
        return oplog.verify_log_ex(p)


def table(entries):
    rows = [{"time": fmt_hm(pd.Timestamp(e["timestamp"]).tz_convert(None)), "action": e["action"].lower(),
             "user": e["user"], "hash": e["hash"][:10] + "…", "reason": e.get("reason", ""),
             "fast": "fast approval" if e.get("fast") else ""} for e in entries]
    return pd.DataFrame(rows, columns=["time", "action", "user", "hash", "reason", "fast"])


ANCHOR_NOTE = ("The chain proves that no entry was edited in place. Only the head anchor (entry count and head hash, "
               "kept next to the log and shown here) also reveals a deleted tail, a deleted log or a log rewritten from "
               "the start. Write the head down: a copy outside this machine is the strongest check.")


def render(ctx):
    entries = ctx["log"]
    ok, reason, bad = ctx["chain"]
    anchor = ctx["anchor"]
    head = entries[-1]["hash"][:10] + "…" if entries else "genesis"
    st.html(section("Operator log", "receipt_long") + '<div class="topbar">'
            + (chip(f"chain intact · {fmt_int(len(entries))}", "chip-ok") if ok
               else chip("chain broken" + ("" if bad is None else f" at line {fmt_int(bad)}"), "chip-bad"))
            + chip(f"head {mono(head)}")
            + (chip(f"anchor: {fmt_int(anchor['count'])} entries, head {mono(anchor['head'][:10] + '…')}", "chip-ok") if anchor
               else chip("no anchor yet", "chip-amber"))
            + chip("append-only · SHA-256, same chaining as the decision log") + "</div>")
    st.caption(f"{reason}. {ANCHOR_NOTE}")
    arch = oplog.archives(ctx["oplog_path"])
    if arch:
        st.caption(f"{fmt_int(len(arch))} archived earlier session log(s); the first entry of this session records the "
                   "head of the newest one (archived_head).")
    with st.container(key="card_audit"):
        if entries:
            st.dataframe(table(entries), hide_index=True, alt="Operator log", width="stretch")
        else:
            st.html(empty_state("receipt_long", "No operator action yet in this session.",
                                "Approve, override, defer or escalate an item; each action is appended here with the time it took."))
        if st.button("Verify chain", icon=":material/verified:"):
            ok2, reason2, bad2 = oplog.verify_log_ex(ctx["oplog_path"])
            (st.success if ok2 else st.error)(f"Chain intact: {reason2}" if ok2 else
                                              f"Chain broken: {reason2}" + ("" if bad2 is None else f" (line {fmt_int(bad2)})"))
    with st.expander("Tamper test — edit a copy of the log, then verify", icon=":material/gpp_maybe:"):
        text = NL.join(json.dumps(e, sort_keys=True) for e in entries)
        edited = st.text_area("Copy of the operator log", text, height=160, key="tamper")
        if st.button("Verify edited copy", icon=":material/gpp_maybe:"):
            ok3, reason3, bad3 = verify_text(edited, anchor) if edited.strip() else (True, "empty", None)
            (st.success if ok3 else st.error)(f"Copy verifies: no change detected ({reason3})" if ok3
                                              else f"Verification fails: the edit is detected. {reason3}"
                                              + ("" if bad3 is None else f" (line {fmt_int(bad3)})"))
