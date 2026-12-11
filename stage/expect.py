"""What the 3D stage must show, computed from the operator console's own code (ui/state.py, ui/panels/network.py,
ui/theme.py), never from stage/export.py: the oracle for stage/check_ui.py.

For every replay day and every replay time c = 0..96: the clock, the four KPI tiles, the class of every meter on the
map, the labels over the silent groups, and the case card of every visible group (class chip, the energy figures,
the evidence strength, the authority line and the explanation, these last two only once the verdict is final).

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


def main(names=None):
    names = names or list(state.scenarios())
    out = {"colors": {k: COLORS[k] for k in ("OUTAGE", "UNCERTAIN", "COMMS_FAILURE", "UNSUPPORTED", "UPSTREAM")},
           "days": {n: day(n) for n in names}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out), encoding="utf8")
    print(f"{OUT.relative_to(ROOT)}: {len(names)} scenarios, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1:])
