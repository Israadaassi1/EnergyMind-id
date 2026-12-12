"""What the 3D stage must show, computed from the operator console's own code (ui/state.py, ui/panels/network.py,
ui/theme.py), never from stage/export.py: the oracle for stage/check_ui.py.

For every replay day and every replay time c = 0..96: the clock, the four KPI tiles, the class of every meter on the
map, the labels over the silent groups, and the case card of every visible group (class chip, the energy figures,
the evidence strength, the authority line and the explanation, these last two only once the verdict is final).

Also what its console pages must show (src/pages.js), from the console's panels (ui/panels/situation.py, queues.py,
trace.py, detail.py, evaluation.py, collective.py) and the stamped results file, never from stage/pages_export.py:
at sampled replay times the KPI tiles, the event feed, every queue lane with its rows, the hypothesis line of the
Trace chart and the detail of every visible group; per day the decision log and the evaluation; once the held-out
comparison, the four collective exchanges and the jump search.

    python stage/expect.py            -> stage/data/expected.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "ui")]
sys.path.append(str(ROOT / "ui" / "panels"))  # last: ui/panels/trace.py must not shadow the standard library

import state  # noqa: E402
import network  # noqa: E402
from theme import COLORS, SHORT, fmt_kwh, fmt_num, fmt_p  # noqa: E402
from shahid.world import grid_meta  # noqa: E402

OUT = ROOT / "stage" / "data" / "expected.json"
SHORT = {**SHORT, "REPORTING": "Reporting"}


def hhmm(c):
    return "24:00" if c >= 96 else f"{c * 15 // 60:02d}:{c * 15 % 60:02d}"


def card(scn, g, c, mv):
    n, decided = g["n_meters"], state.status(g, c) == "decided"
    shown = state.shown(g, c)
    silent = sum(mv[scn["meter_id"].index(m)]["lag"] >= 1 for m in g["meters"])
    out = {"chip": SHORT[shown], "title": f"Silent group #{g['index']}",
           "sub": f"{n} meter{'s' if n > 1 else ''} stopped reporting at {g['onset'][11:16]} · {silent} still silent now",
           "forming": not decided and not state.withheld(g), "auth": [], "explanation": None, "R": None, "M": None, "p": None}
    if state.withheld(g):
        out["auth"].append(["No cause given", "The route withholds the verdict for this group."] if decided else
                           ["No figure of the evidence", "The transformer meter cannot serve as the witness for this "
                            "group: no figure of the evidence is shown."])
    else:  # the evidence at the lead the console shows: the decided lead once final, else the current lead
        ev = g["leads"][g["decided_lead"] if decided else state.lead_at(g, c)]
        out["R"] = f"R = {fmt_kwh(ev['R'], False)} kWh ± {fmt_num(ev['sd_O'])}"
        out["M"] = f"M = {fmt_kwh(ev['M'], False)} kWh ± {fmt_num(ev['sd_C'])} expected"
        out["p"] = fmt_p(ev["posterior_comms"])
    if decided:
        r = g["route"]
        due = (r.get("recheck") or {}).get("due_at")
        due = f" Re-check at {due[11:16]}." if due else ""
        if shown == "OUTAGE":
            out["auth"].append(["Waits for a person", f"SHAHID never dispatches a crew. {r['action']}"])
        elif shown == "COMMS_FAILURE":
            out["auth"].append(["Provisional" + (", handled automatically" if r["handled_by"] == "AUTOMATED" else ""),
                                f"{r['action']}{due}"])
        else:
            out["auth"].append(["Watched" if r["handled_by"] == "WATCH" else "A person decides", f"{r['action']}{due}"])
        out["explanation"] = state.explanation(g)
    return out


def day(name):
    scn = state.load(name)
    meters = network.topology(grid_meta(scn["grid"]))["meters"]
    frames, seen, captions, events = [], set(), [], set()
    for c in range(state.INTERVALS + 1):
        mv = state.meter_view(scn, c)
        ms = network.meter_states(scn, c, meters)
        cls = list(ms.sort_values("meter").state)
        vis = state.visible(scn, c)
        t = state.tally(scn, c)
        k = [state.kpis(scn, c, [])["reporting"], t["counts"]["OUTAGE"], t["counts"]["UNCERTAIN"] + t["forming"],
             t["counts"]["COMMS_FAILURE"]]
        labels = []
        for g in vis:  # a label over every visible group with a meter still silent now
            if any(mv[scn["meter_id"].index(m)]["lag"] >= 1 for m in g["meters"]):
                n, s = g["n_meters"], state.shown(g, c)
                labels.append(f"#{g['index']} · {n} meter{'s' if n > 1 else ''} · {SHORT[s]}"
                              + (" · forming" if state.status(g, c) == "forming" else ""))
        for g in vis:  # captions when played forward: a final verdict, else a newly visible group (two meters or more)
            if g["n_meters"] >= 2:
                if state.status(g, c) == "decided" and g["decided_i"] == c:
                    captions.append([c, f"{hhmm(c)} · {SHORT[state.shown(g, c)]} · {g['n_meters']} meters"])
                elif g["index"] not in seen:
                    captions.append([c, f"{g['n_meters']} meters silent since {g['onset'][11:16]}"])
            seen.add(g["index"])
        for g in scn["groups"]:
            events.update({g["onset_i"] + state.K, g["decided_i"]})
        frames.append({"time": hhmm(c), "k": [str(x) for x in k], "meters": cls, "labels": sorted(labels),
                       "cards": {str(g["index"]): card(scn, g, c, mv) for g in vis}})
    return {"frames": frames, "captions": captions, "events": sorted(e for e in events if e <= state.INTERVALS),
            "withheld": [g["index"] for g in scn["groups"] if state.withheld(g)]}


PAGE_STEP = 6  # every 6th replay time, plus every onset + K and every decision


def page_times(scn):
    return sorted({*range(0, state.INTERVALS + 1, PAGE_STEP), state.INTERVALS,
                   *(g["onset_i"] + state.K for g in scn["groups"]), *(g["decided_i"] for g in scn["groups"])} & set(range(state.INTERVALS + 1)))


def detail_of(scn, g, c, thr, lim):
    """The item detail of ui/panels/detail.py as text: title, meta strip, notes, captions."""
    from panels import detail as dp
    final = state.status(g, c) == "decided"
    v, held = state.shown(g, c), state.withheld(g)
    L = g["decided_lead"] if final else state.lead_at(g, c)
    titles = {"OUTAGE": "Outage verdict", "UNCERTAIN": "Uncertain — abstained", "COMMS_FAILURE": "Communication-failure verdict",
              "UNSUPPORTED": "Unsupported — no verdict given", "UPSTREAM": "Upstream item — no verdict given"}
    cs = state.case(scn, g, c) if final else None
    esc = g["escalation"]
    handled = (dp.HANDLED[esc["handled_by"]] if cs is None or cs["state"] != "escalated" else "human (re-check)")
    res = state.resolution(g, lim)
    w = dp.waterfall(g, thr, L)
    return {"title": (titles[v] if final else "Evidence accumulating") + (" decided" if final else " forming"),
            "meta": [g["onset"][11:16], hhmm(g["decided_i"]) if final else "pending", handled, esc["rule"].split("-")[0]],
            "notes": (state.policy_notes(g, cs, c, with_route=False) if final else [])
            + ([f"Signal-to-noise {fmt_num(res['snr'], 1)} is below the measured resolution limit ({fmt_num(res['limit'], 1)}, "
                "Section VI-D): in simulation the balance gives the right cause less than 90% of the time at this level. "
                "Treat the verdict with extra care."] if final and res["below"] and not held else []),
            "action": state.action_line(g, cs)["text"].replace("`", "") if final else None,
            "llr": None if held else f"log-LR {fmt_num(w['llr'])} · " + (f"decided at lead {L}" if final else f"lead {L} of {state.L_MAX}, not final"),
            "runner_up": (f"Alternative cause considered: {SHORT[g['record']['runner_up']]}"
                          if final and g["record"].get("runner_up") and not held else None),
            "explanation": state.explanation(g) if final else "The explanation is issued when the verdict is final."}


def pages(name, scn):
    from panels import evaluation as ep
    from panels import queues as qp
    from panels import situation as sp
    from panels import trace as tp
    from theme import DELTA_BACK, fmt_int, fmt_pct
    thr, lim = state.thresholds(), state.resolution_snr()
    lanes_all = (*state.QUEUE_ORDER, *state.LANES)
    at = {}
    for c in page_times(scn):
        k, q = state.kpis(scn, c, []), state.queues(scn, c, [])
        ago = f"Δ vs {fmt_int(DELTA_BACK * 15 // 60)} h ago"
        tiles = []
        for key, sub in (("OUTAGE", f"awaiting approval · of {fmt_int(k['decided'])} decided"),
                         ("UNCERTAIN", f"abstained · accumulating {fmt_int(k['forming'])}"),
                         ("COMMS_FAILURE", f"unconfirmed · {fmt_int(k['recheck'])} provisional")):
            d = k["queue"][key] - k["queue_before"][key]
            tiles.append([fmt_int(k["queue"][key]), f"{d:+d}" if d else None, sub + (" · " + ago if d else "")])
        share = k["abstained"] / k["decided"] if k["decided"] else None
        tiles.append([fmt_pct(share), None, f"{fmt_int(k['abstained'])} of {fmt_int(k['decided'])} groups · band {fmt_num(thr['abstain_band'])}"])
        tiles.append([fmt_int(k["latency_median"], "int"), None,
                      (f"IQR {fmt_int(k['latency_q1'])}–{fmt_int(k['latency_q3'])}" if k["latency_median"] is not None else "no decisions yet")
                      + f" · window {fmt_int(state.K)}–{fmt_int(state.K + state.L_MAX)}"])
        d = k["reporting"] - k["reporting_before"]
        tiles.append([f"{k['reporting']}/{k['n_meters']}", f"{d:+d}" if d else None,
                      f"missing {k['n_meters'] - k['reporting']} · late {k['late']} · outstanding {k['outstanding']}"])
        lanes = {}
        for key in (*lanes_all, *(x for x in state.OPTIONAL_LANES if q[x])):
            if key in ("METER_HEALTH", "FLAGS"):
                cols = ("meter", "week", "rule", "class", "who", "status", "text") if key == "METER_HEALTH" else ("kind", "meters", "text")
                lanes[key] = {"n": len(q[key]), "rows": None, "other": [
                    [", ".join(f[x]) if isinstance(f[x], list) else str(f[x]) for x in cols] for f in q[key]]}
                continue
            df = qp.rows(q[key], c, scn)
            lanes[key] = {"n": len(q[key]), "rows": [[r.onset.strftime("%H:%M"), str(r.meters), r.item, r.p_comms, f"{r.waiting} int",
                                                      r.handled_by, r.status] for r in df.itertuples()]}
        dg = tp.default_group(scn, c, None)
        hyp = tp.hypothesis(scn, c, dg)
        at[str(c)] = {
            "tiles": tiles, "feed": [it["title"] for it in sp.feed_items(scn, c, [])],
            "matrix": [state.matrix(scn, c, [])[x]["awaiting"] for x in state.QUEUE_ORDER],
            "ring": fmt_pct(share), "lanes": lanes,
            "hyp": None if dg is None else {"g": dg["index"], "points": [[r.time.strftime("%H:%M"), round(float(r.kwh), 3)] for r in hyp.itertuples()]},
            "details": {str(g["index"]): detail_of(scn, g, c, thr, lim) for g in state.visible(scn, c)},
        }
    log = [x for x in (state.folder(name) / f"{name}_log.jsonl").read_text(encoding="utf8").split(chr(10)) if x]
    names = {None: "verdict", "recheck": "re-check", "meter_health": "meter health"}
    kinds = [names.get(k_, f"{k_} flag") for k_ in (json.loads(x).get("kind") for x in log)]
    ev = None
    if (state.DEMO / f"{name}_eval.json").exists():
        s_ = ep.episode_summary(ep.load_eval(name))
        ev = [str(s_["episodes"]), str(s_["decided"]), fmt_num(s_["coverage"]), str(s_["false_outage"]), str(s_["missed_outage"])]
    return {"at": at, "log": {"n": len(log), "ok": bool(scn["log_check"][0]), "kinds": kinds}, "evaluation": ev}


def project():
    """The held-out comparison straight from the results file, the four exchanges run again, the jump search."""
    import tempfile
    from panels import collective as cp
    from shahid import collective
    d = json.loads((ROOT / "results" / "studies" / "classifier_comparison" / "summary.json").read_text(encoding="utf8"))
    fz, nv = d["frozen"]["urban6"], d["baselines"]["urban6"]["naive"]
    pct = lambda x: f"{100 * x:.1f}%"
    res = [[pct(nv["coverage"]), pct(fz["coverage"]["rate"])], [pct(nv["false_outage_rate"]), pct(fz["false_outage_rate"]["rate"])],
           [pct(nv["missed_outage_rate"]), pct(fz["missed_outage_rate"]["rate"])]]
    coll = {}
    with tempfile.TemporaryDirectory() as tmp:
        for run in cp.RUN_LABELS:
            s_ = collective.run(run, out=Path(tmp) / run, console_events=None)
            coll[run] = {"accepted": [[r["node"], bool(r["accepted"])] for r in s_["received"]], "published": s_["aggregate"] is not None,
                         "narrowed": [str(r["narrowed"]) for r in s_["receipts"]]}
    scn = state.load("showcase")
    jumps = {}
    for t in ("m042", "M42", "m999", "7", "#3", "99", "10:15", "06:00", "25:00", "abc", ""):
        g, c, hint = state.jump(scn, t)
        jumps[t] = [None if g is None else g["index"], c, hint]
    return {"results": res, "collective": coll, "jump": jumps}


def main(names=None):
    names = names or [n for n in state.scenarios() if n != state.LIVE_NAME]
    days = {n: day(n) for n in names}
    for n in names:
        days[n]["pages"] = pages(n, state.load(n))
    out = {"colors": {k: COLORS[k] for k in ("OUTAGE", "UNCERTAIN", "COMMS_FAILURE", "UNSUPPORTED", "UPSTREAM")},
           "days": days, "project": project()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out), encoding="utf8")
    print(f"{OUT.relative_to(ROOT)}: {len(names)} scenarios, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1:])
