"""Export the committed replays (results/demo/<name>.json and their logs) for the 3D stage.

Reads only what the operator console reads: the observed replay and its verdict records, through ui/state.py, so
the stage shows exactly what the console shows at every replay time (nothing re-implemented). The event
configuration (the replay's `stamp`) is not exported; the day's description and `shows` text are, as in the console.
The detector is not run here; every verdict, number and sentence comes from the committed files (I6, I7).

    python stage/export.py            -> stage/data/scenarios.js
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "ui"), str(ROOT / "stage")]
sys.path.append(str(ROOT / "ui" / "panels"))  # last: ui/panels/trace.py must not shadow the standard library

import state  # noqa: E402  (ui/state.py: the console's display logic)
import network  # noqa: E402  (ui/panels/network.py: grid topology)
from theme import fmt_kwh, fmt_num, fmt_p  # noqa: E402  (ui/theme.py: the console's number formats)
from shahid.world import grid_meta  # noqa: E402
import pages_export  # noqa: E402  (stage/pages_export.py: the console pages, through the same code)

CODES = ["REPORTING", "UNCERTAIN", "OUTAGE", "COMMS_FAILURE", "UNSUPPORTED", "UPSTREAM"]
OUT = ROOT / "stage" / "data" / "scenarios.js"


def local_metres(lon, lat, lon0, lat0):
    """Longitude/latitude to metres east and north of the transformer (equirectangular, enough at this scale)."""
    return ((lon - lon0) * 111320.0 * math.cos(math.radians(lat0)), (lat - lat0) * 110540.0)


def topo(grid, scn):
    t = network.topology(grid_meta(grid))
    lon0, lat0 = t["transformer"]
    xy = lambda lon, lat: [round(v, 2) for v in local_metres(lon, lat, lon0, lat0)]
    edges = [xy(r.x, r.y) + xy(r.x2, r.y2) for r in t["edges"].itertuples()]
    meters = []
    for r in t["meters"].itertuples():
        m = int(r.meter)
        meters.append({"id": scn["meter_id"][m], "bus": int(r.bus), "xy": xy(r.x, r.y), "feeder": int(scn["feeder"][m]),
                       "conc": int(scn["concentrator_id"][m]), "pv": round(float(scn["pv_kw"][m]), 2)})
    return {"edges": edges, "meters": meters, "tx": [0.0, 0.0]}


def r3(x):
    return None if x is None else round(float(x), 3)


def r6(x):  # geometry only (gauge positions); every number a person reads is exported as the console's text
    return None if x is None else round(float(x), 6)


def group_static(scn, g):
    ids = scn["meter_id"]
    rec = g["route"].get("recheck") or {}
    return {
        "index": g["index"], "onset": g["onset"][11:16], "onset_i": g["onset_i"], "decided_i": g["decided_i"],
        "decided_lead": g["decided_lead"],
        "n": g["n_meters"], "meters": [ids.index(m) for m in g["meters"]],
        "final": state.shown(g), "withheld": state.withheld(g),
        "handled_by": g["route"].get("handled_by"), "queue": g["route"].get("queue"),
        "urgency": g["route"].get("urgency"), "action": g["route"].get("action"), "rule": g["route"].get("rule"),
        "recheck_due": (rec.get("due_at") or "")[11:16] or None,
        "decided_at": (g["record"].get("decided_at") or "")[11:16] or None,
        "explanation": state.explanation(g),
        "leads": [] if state.withheld(g) else [
            {"R": r6(e["R"]), "M": r6(e["M"]), "sdO": r6(e["sd_O"]), "sdC": r6(e["sd_C"]), "p": r6(e["posterior_comms"]),
             "Rt": fmt_kwh(e["R"], False), "Mt": fmt_kwh(e["M"], False), "sdOt": fmt_num(e["sd_O"]),
             "sdCt": fmt_num(e["sd_C"]), "pt": fmt_p(e["posterior_comms"])} for e in g["leads"]],
    }


def frames(scn):
    """Per replay time c = 0..96: the class shown for each meter (console network view) and each visible group."""
    out = []
    for c in range(state.INTERVALS + 1):
        mv = state.meter_view(scn, c)
        code = [0] * scn["n_meters"]
        groups = []
        for g in state.visible(scn, c):  # later groups overwrite earlier ones, as in the console map
            shown = state.shown(g, c)
            for m in g["meters"]:
                i = scn["meter_id"].index(m)
                if mv[i]["lag"] >= 1:
                    code[i] = CODES.index(shown)
            groups.append({"g": g["index"], "status": state.status(g, c), "shown": shown,
                           "lead": state.lead_at(g, c), "strength": r3(state.strength(g, c))})
        arrived = "".join("1" if v["lag"] == 0 else "0" for v in mv)  # reading of the last interval arrived
        t = state.tally(scn, c)  # the console's tallies: reporting meters, outage, uncertain or forming, comms failure
        k = [state.kpis(scn, c, [])["reporting"], t["counts"]["OUTAGE"], t["counts"]["UNCERTAIN"] + t["forming"],
             t["counts"]["COMMS_FAILURE"]]
        out.append({"m": code, "a": arrived, "g": groups, "k": k})
    return out


def export(name):
    scn = state.load(name)
    sp = state.spec(name)
    tr = [{"t": x["interval_start"][11:16], "tx": r3(x["transformer_kwh"]), "rep": r3(x["reporting_meters_kwh"]),
           "gap": r3(x["gap_kwh"]), "n": x["n_reporting"]} for x in scn["trace"]]
    return {
        "name": name, "note": scn["note"], "description": sp["description"], "shows": sp["shows"],
        "default_cursor": sp["default_cursor"], "grid": scn["grid"], "date": scn["trace"][0]["interval_start"][:10],
        "log_ok": bool(scn["log_check"][0]), "band": state.thresholds()["abstain_band"], "codes": CODES,
        "topo": topo(scn["grid"], scn), "trace": tr,
        "groups": [group_static(scn, g) for g in scn["groups"]], "frames": frames(scn),
        "pages": pages_export.day_pages(name, scn),
    }


def main(names=None):
    names = names or [n for n in state.scenarios() if n != state.LIVE_NAME]  # an injected day is never built into the page
    data = {n: export(n) for n in names}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("// generated by stage/export.py from results/demo (SIMULATED replays); do not edit\n"
                   "export const SCENARIOS = " + json.dumps(data, separators=(",", ":")) + ";\n"
                   "export const PROJECT = " + json.dumps(pages_export.project(), separators=(",", ":")) + ";\n", encoding="utf8")
    print(f"{OUT.relative_to(ROOT)}: {len(names)} scenarios, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1:])
