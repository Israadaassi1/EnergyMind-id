"""Data of the stage's console pages (Situation, Queues, Trace, item detail, Audit, Trust, Collective, Evaluation)
and its two story pages (How it works, Results), for stage/export.py.

Everything is computed by the console's own code (ui/state.py, ui/panels/*.py, ui/theme.py formats) or read from a
stamped results file; the stage only places the text. Operator actions are not part of a replay: every page is
exported as the console shows it before anyone acts (an empty operator log), which is how each day starts.
"""
import json
import shutil
import tempfile
from pathlib import Path

import state
from panels import collective as cpanel
from panels import detail as dpanel
from panels import evaluation as epanel
from panels import queues as qpanel
from panels import situation as spanel
from panels import trace as tpanel
from panels import trust as trpanel
from theme import DELTA_BACK, SHORT, TABS, VERDICTS, fmt_int, fmt_kwh, fmt_num, fmt_p, fmt_pct

ROOT = Path(__file__).resolve().parents[1]
LOG = []  # the operator log of a fresh session: empty (see the module docstring)
LANE_KEYS = (*state.QUEUE_ORDER, *state.LANES, *state.OPTIONAL_LANES)
SUMMARY = ROOT / "results" / "studies" / "classifier_comparison" / "summary.json"


class Strings:
    """One table of the day's sentences; pages refer to them by index (the same note repeats at many replay times)."""

    def __init__(self):
        self.items, self.at = [], {}

    def __call__(self, s):
        if s not in self.at:
            self.at[s] = len(self.items)
            self.items.append(s)
        return self.at[s]


def r3(x):
    return None if x is None else round(float(x), 3)


TILES = [["OUTAGE", "Outages", "inverse", None], ["UNCERTAIN", "Uncertain", "inverse", None],
         ["COMMS_FAILURE", "Comms", "inverse", None], ["ABSTAIN", "Abstention", None, "area"],
         ["LATENCY", "Latency", None, "bar"], ["REPORTING", "Reporting", "normal", "line"]]  # key, label, delta colour, sparkline
STRENGTH = ["Outage · outage strength", "Uncertain · comms strength", "Comms · comms strength"]


def tiles(scn, c, k, thr, S):
    """The six KPI tiles of the Situation view (ui/panels/situation.py kpi_strip) as [value, delta, sub]. The
    reporting sparkline is the trace's last 24 reporting counts (state.kpis reporting_series), drawn from the trace."""
    ago = f"Δ vs {fmt_int(DELTA_BACK * 15 // 60)} h ago"
    subs = {"OUTAGE": f"awaiting approval · of {fmt_int(k['decided'])} decided",
            "UNCERTAIN": f"abstained · accumulating {fmt_int(k['forming'])}",
            "COMMS_FAILURE": f"unconfirmed · {fmt_int(k['recheck'])} provisional"}
    out = []
    for key in VERDICTS:
        d, _ = spanel._delta(k["queue"][key], k["queue_before"][key], key)
        out.append([fmt_int(k["queue"][key]), d, S(subs[key] + (" · " + ago if d else ""))])
    share = k["abstained"] / k["decided"] if k["decided"] else None
    out.append([fmt_pct(share), None, S(f"{fmt_int(k['abstained'])} of {fmt_int(k['decided'])} groups · band {fmt_num(thr['abstain_band'])}")])
    iqr = (f"IQR {fmt_int(k['latency_q1'])}–{fmt_int(k['latency_q3'])}" if k["latency_median"] is not None else "no decisions yet")
    out.append([fmt_int(k["latency_median"], "int"), None, S(f"{iqr} · window {fmt_int(state.K)}–{fmt_int(state.K + state.L_MAX)}")])
    d, _ = spanel._delta(k["reporting"], k["reporting_before"], "reporting")
    out.append([f"{fmt_int(k['reporting'])}/{fmt_int(k['n_meters'])}", d,
                S(f"missing {fmt_int(k['n_meters'] - k['reporting'])} · late {fmt_int(k['late'])} · outstanding {fmt_int(k['outstanding'])}")])
    return out, {"a": [r3(x) for x in k["share_series"]], "l": k["latency_series"]}


def strength_rows(q, c):
    """Open-item evidence strength per class (situation.confidence_html): the mean over the open items, [width, text]."""
    out = []
    for key in VERDICTS:
        ps = [p for p in (state.strength(g, c) for g in q[key]) if p is not None]
        m = sum(ps) / len(ps) if ps else None
        out.append([None if m is None else r3(100 * m), fmt_pct(m) if m is not None else "—"])
    return out


def lane_rows(scn, c, key, items, S):
    if key == "METER_HEALTH":
        return [[S(f["meter"]), S(str(f["week"])), S(f["rule"]), S(f["class"]), S(f["who"]), S(f["status"]), S(f["text"])]
                for f in items]
    if key == "FLAGS":
        return [[S(f["kind"]), S(", ".join(f["meters"])), S(f["text"])] for f in items]
    df = qpanel.rows(items, c, scn)
    return [[g["index"], S(r.item), S(r.p_comms), int(r.waiting), S(r.handled_by), S(r.status)]
            for g, r in zip(items, df.itertuples())]


def at_cursor(scn, c, thr, S):
    k = state.kpis(scn, c, LOG)
    q = state.queues(scn, c, LOG)
    m = state.matrix(scn, c, LOG)
    dec = sorted((g for g in state.visible(scn, c) if state.status(g, c) == "decided"), key=lambda g: g["decided_i"])
    share = k["abstained"] / k["decided"] if k["decided"] else None
    notes, handled, action = {}, {}, {}
    for g in dec:
        cs = state.case(scn, g, c)
        notes[g["index"]] = [S(n) for n in state.policy_notes(g, cs, c, with_route=False)]
        handled[g["index"]] = (S(dpanel.HANDLED[g["escalation"]["handled_by"]]) if cs["state"] != "escalated"
                               else S("human (re-check)"))
        al = state.action_line(g, cs)  # who acts and what the rule does, the console's line (ui/panels/detail.py)
        action[g["index"]] = [al["who"], S(al["text"])]
    dg = tpanel.default_group(scn, c, None)
    st_ = state.stats_at(scn, c)  # grid health (situation.health), shown when nothing is selected
    gap = scn["trace"][c - 1]["gap_kwh"] if c > 0 else None
    health = [f"{fmt_kwh(gap)} ± {fmt_num(scn.get('gap_sd_kwh'), 3)}", fmt_kwh(scn.get("gap_baseline_kwh")),
              fmt_int(st_["n_outstanding"]), fmt_int(st_["n_late"]), fmt_int(k["decided"]), fmt_int(k["audit"])]
    t, spark = tiles(scn, c, k, thr, S)
    return {
        "tiles": t, "spark": spark, "health": health,
        "ring": {"share": None if share is None else r3(share), "text": fmt_pct(share),
                 "of": f"{fmt_int(k['abstained'])} of {fmt_int(k['decided'])} decided groups"},
        "matrix": [[key, m[key]["awaiting"], m[key]["resolved"]] for key in VERDICTS],
        "strength": strength_rows(q, c),
        "ticks": [g["index"] for g in dec],
        "feed": [[it["g"]["index"], S(it["title"]), S(it["sub"]), it["v"]] for it in spanel.feed_items(scn, c, LOG)],
        "lanes": {key: lane_rows(scn, c, key, q[key], S) for key in LANE_KEYS},
        "notes": notes, "handled": handled, "action": action,
        "default_group": None if dg is None else dg["index"],
    }


def group_extra(scn, g, thr, lim, S):
    """What the item detail (ui/panels/detail.py) shows of a group beyond stage/export.py group_static."""
    held = state.withheld(g)
    f = state.feeder_of(scn, g)
    w = [dpanel.waterfall(g, thr, L) for L in range(len(g["leads"]))]
    res = state.resolution(g, lim)
    rec, esc = g["record"], g["escalation"]
    hyp = tpanel.hypothesis(scn, state.INTERVALS, g)  # the whole line; the page draws the points before the replay time
    return {
        "where": f"feeder {fmt_int(f)}" if f is not None else "several feeders",
        "runner_up": None if held or not rec.get("runner_up") else SHORT[rec["runner_up"]],
        "rule": esc["rule"].split("-")[0], "rule_action": S(esc["action"]),
        "llr": [S(fmt_num(x["llr"])) for x in w],
        "resolution": (S(f"Signal-to-noise {fmt_num(res['snr'], 1)} is below the measured resolution limit "
                         f"({fmt_num(res['limit'], 1)}, Section VI-D): in simulation the balance gives the right cause less "
                         "than 90% of the time at this level. Treat the verdict with extra care.")
                       if res["below"] and not held else None),
        "hyp": [[g["onset_i"] + i, r3(v)] for i, v in enumerate(hyp.kwh)],
        "evidence": [] if held else [r3(x["R"]) for x in g["leads"]],
        "pcomms": "—" if held else fmt_p(g["posterior_comms"]),
    }


def decision_log(name, scn):
    """The day's committed decision log, the verifier's verdict on it, and a tamper test run here on an edited
    copy (shahid.explain.verify_log_ex, the verifier the console uses)."""
    from shahid.explain import anchor_path, verify_log_ex
    src = state.folder(name) / f"{name}_log.jsonl"
    lines = [x for x in src.read_text(encoding="utf8").split("\n") if x]
    rows = []
    for x in lines:
        e = json.loads(x)
        if e.get("kind") == "recheck":
            rows.append([e["seq"], "re-check", (e.get("onset") or "")[11:16], (e.get("at") or "")[11:16],
                         e.get("state", ""), e.get("rule", ""), e["hash"][:12], e["prev"][:12]])
        elif e.get("kind") == "meter_health":
            rows.append([e["seq"], "meter health", "", e["at"][11:16], e["finding"], e["rule"], e["hash"][:12], e["prev"][:12]])
        elif "record" not in e:  # a runtime-hook flag: never a verdict
            i = int(e["at_interval"])
            rows.append([e["seq"], f"{e['kind']} flag", "", f"{i * 15 // 60:02d}:{i * 15 % 60:02d}", "a person checks", "",
                         e["hash"][:12], e["prev"][:12]])
        else:
            r = e.get("record", {})
            rows.append([e["seq"], "verdict", (r.get("onset") or "")[11:16], (r.get("decided_at") or "")[11:16],
                         SHORT.get(r.get("cause"), r.get("cause") or ""), e.get("escalation", {}).get("rule", ""),
                         e["hash"][:12], e["prev"][:12]])
    ok, reason, line = scn["log_check"]
    anchor = json.loads(anchor_path(src).read_text(encoding="utf8")) if anchor_path(src).exists() else None
    tamper = None
    if lines:
        k = len(lines) // 2
        e = json.loads(lines[k])
        edited = dict(e)
        target = "verdict" if "record" in e else "re-check state"
        if "record" in e:
            rec = dict(e["record"])
            rec["cause"] = "COMMS_FAILURE" if rec.get("cause") != "COMMS_FAILURE" else "OUTAGE"
            edited["record"] = rec
            change = f"the cause of entry {k} changed to {SHORT[rec['cause']]}"
        else:
            edited["state"] = "escalated" if e.get("state") != "escalated" else "closed"
            change = f"the state of entry {k} changed to {edited['state']}"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / src.name
            p.write_text("\n".join(lines[:k] + [json.dumps(edited, sort_keys=True)] + lines[k + 1:]) + "\n", encoding="utf8")
            if anchor_path(src).exists():
                shutil.copy(anchor_path(src), anchor_path(p))
            ok2, reason2, line2 = verify_log_ex(p)
        tamper = {"change": change, "target": target, "ok": ok2, "reason": reason2, "line": line2}
    return {"file": f"{'ui/live' if name == state.LIVE_NAME else 'results/demo'}/{name}_log.jsonl", "rows": rows, "ok": bool(ok), "reason": reason, "line": line,
            "anchor": None if anchor is None else {"count": anchor.get("count"), "head": str(anchor.get("head", ""))[:12]},
            "tamper": tamper}


def evaluation(name):
    if not (state.DEMO / f"{name}_eval.json").exists():
        return None
    ev = epanel.load_eval(name)
    s = epanel.episode_summary(ev)
    cm = epanel.confusion(ev)
    return {"episodes": s["episodes"], "decided": s["decided"], "coverage": fmt_num(s["coverage"]),
            "false_outage": s["false_outage"], "missed_outage": s["missed_outage"],
            "table": [[r.cause, (r.start or "")[11:16] if isinstance(r.start, str) else str(r.start), int(r.n_meters), r.verdict]
                      for r in s["table"].itertuples()],
            "confusion": {"rows": [str(i) for i in cm.index], "cols": [str(c) for c in cm.columns],
                          "cells": [[int(v) for v in row] for row in cm.values]}}


def day_pages(name, scn):
    S = Strings()
    thr, lim = state.thresholds(), state.resolution_snr()
    return {
        "cursor": [at_cursor(scn, c, thr, S) for c in range(state.INTERVALS + 1)],
        "groups": [group_extra(scn, g, thr, lim, S) for g in scn["groups"]],
        "log": decision_log(name, scn),
        "evaluation": evaluation(name),
        "strings": S.items,
    }


# ---------------------------------------------------------------- project-wide pages
def pct1(x):
    return f"{100 * x:.1f}%"


def results():
    """Held-out urban test weeks: the frozen method against the naive share rule (ledger CLF-03, CLF-07)."""
    d = json.loads(SUMMARY.read_text(encoding="utf8"))
    fz, nv = d["frozen"]["urban6"], d["baselines"]["urban6"]["naive"]
    rows = [("Decides on its own", "share of events", fz["coverage"]["rate"], nv["coverage"], 1.0),
            ("False-outage rate", "a crew sent for lost data", fz["false_outage_rate"]["rate"], nv["false_outage_rate"], 0.1),
            ("Missed-outage rate", "an outage called lost data", fz["missed_outage_rate"]["rate"], nv["missed_outage_rate"], 0.1)]
    return {"file": "results/studies/classifier_comparison/summary.json", "ledger": "CLF-03, CLF-07",
            "label": d.get("label", ""), "commit": d["stamp"]["commit"],
            "episodes": f"{fmt_int(fz['n_outage'])} outage and {fmt_int(fz['n_comms'])} communication-failure episodes",
            "rows": [{"title": t, "sub": s, "shahid": r3(a), "naive": r3(b), "scale": m, "shahid_t": pct1(a), "naive_t": pct1(b),
                      "scale_t": f"{100 * m:.0f}%"} for t, s, a, b, m in rows],
            "accuracy": pct1(fz["accuracy_when_decided"]["rate"]),
            "ci": {"coverage": [pct1(x) for x in fz["coverage"]["ci95"]],
                   "missed": [pct1(x) for x in fz["missed_outage_rate"]["ci95"]],
                   "false": [pct1(x) for x in fz["false_outage_rate"]["ci95"]]},
            "latency": fmt_int(fz["latency_median_intervals"]),
            "fault_free": f"{fmt_int(fz['fault_free']['false_outages'])} false outages in "
                          f"{fmt_int(fz['fault_free']['transformer_days'])} fault-free transformer-days"}


def collective():
    """The four exchanges of ui/panels/collective.py, run here as the console runs them before any operator action
    (no console events): shahid.collective writes to a temporary folder, the summary is kept."""
    from shahid import collective as coll
    out = {}
    with tempfile.TemporaryDirectory() as d:
        for run in cpanel.RUN_LABELS:
            s = coll.run(run, out=Path(d) / run, console_events=None)
            leads = cpanel.LEADS
            out[run] = {
                "label": cpanel.RUN_LABELS[run],
                "received": [{"node": r["node"], "accepted": bool(r["accepted"]), "reason": r["reason"]} for r in s["received"]],
                "published": s["aggregate"] is not None, "min_peers": s["min_peers"],
                "receipts": [{"node": r["node"], "kept_local": bool(r["kept_local"]), "widened": fmt_int(r["widened"]),
                              "narrowed": fmt_int(r["narrowed"]),
                              "mult": [[fmt_num(r["local"][leads + i], 3), fmt_num(r["adopted"][leads + i], 3)] for i in range(leads)]}
                             for r in s["receipts"]],
                "console_node": s["console_node"], "shared": fmt_int(s["shared_events"].get(s["console_node"], 0)),
                "peers": [{"cause": "outage" if r["cause"] == "OUTAGE" else "communication failure", "size": r["size_class"],
                           "lead": fmt_int(r["lead"]), "count": fmt_int(r["count"])} for r in s["peer_signatures"]],
                "log_ok": bool(s["log_ok"]),
            }
    return out


def trust():
    """Track record per verdict class over every replayed day (ui/panels/trust.py, evaluation only)."""
    tr = trpanel.track_record(trpanel.outcomes())
    return {"label": trpanel.EVAL_LABEL, "caption": trpanel.CAPTION,
            "rows": [{"verdict": r.verdict, "short": SHORT[r.verdict], "decided": int(r.decided), "confirmed": int(r.confirmed),
                      "w": None if r.share_confirmed is None else r3(100 * r.share_confirmed)} for r in tr.itertuples()],
            "audit_share": fmt_pct(state.AUDIT_SHARE)}


def project():
    import oplog
    thr = state.thresholds()
    g0 = next(g for g in state.load("showcase")["groups"])
    return {"prior": fmt_num(thr["prior_comms"]), "band": fmt_num(thr["abstain_band"]), "band_hi": fmt_num(1 - thr["abstain_band"]),
            "K": state.K, "L_MAX": state.L_MAX, "fast_s": fmt_int(oplog.FAST_SECONDS),
            "recheck_h": fmt_int(state.policy_cfg()["recheck"]["after_intervals"] * 15 // 60),
            "policy_version": g0["escalation"]["policy_version"],"results": results(), "collective": collective(), "trust": trust(), "policy": state.POLICY_LABEL,
            "tiles": TILES, "strength": STRENGTH, "ago": f"Δ vs {fmt_int(DELTA_BACK * 15 // 60)} h ago",
            "tabs": TABS, "queue_captions": {  # verbatim from ui/panels/queues.py render (inline there)
                "AUDIT": f"A random {fmt_pct(state.AUDIT_SHARE)} of automatic closures (communication verdicts handled "
                         "automatically, groups the re-check or the watch closed), kept apart from the three queues (over-trust check).",
                "PROVISIONAL": "Automatic or watched items with an open re-check, counted from the silence onset. They are not "
                               "human work: if the re-check fails the item moves to a person's queue with its reason.",
                "SUPERVISOR": "Items an operator escalated, with the reason in the Audit view. A supervisor lane is a "
                              "hand-over: it does not dispatch a crew or contact a customer.",
                "METER_HEALTH": "Weekly meter-health review (protocol 12, rules R1 replay and R2 frozen; M1/M2 need a longer history "
                                "than this 15-day demo world holds; on a longer world they appear as runtime flags, never as "
                                "findings). Read-only: it proposes, it never dispatches a crew, "
                                "disconnects or bills a customer. A replay finding (H5) is for the integrity investigator only.",
                "PLANNED": "Groups a runtime rule sent to a person as announced planned work: inform the operator only. "
                           "Nothing is dispatched and nothing is closed automatically.",
                "FLAGS": "Flags raised by a runtime check. A flag is never a verdict and never changes a route: "
                         "a person reads it and decides. A drift flag (protocol 12 M1/M2) is a prompt to look: drift "
                         "was measured not detectable (P12-03, P12-05).",
            }, "empty": qpanel.EMPTY, "trace_caption": tpanel.CAPTION}
