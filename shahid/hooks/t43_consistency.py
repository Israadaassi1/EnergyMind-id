"""T43 runtime hook: range and consistency rules on reading values (audit D-VIII-corr) and the planned-work mask
(RM-K24, action catalogue H2). SIMULATED. Built and tested; no rate is measured and nothing here is a claim.

Triggers (both opt-in, read from the day's runtime config, shahid.runtime_hooks.context):
  "consistency": true      the day hook runs the value rules below and returns flags of kind "consistency"
  "planned_work": {"meters": [ids], "from_interval": int, "to_interval": int, "source": str}
                           the record hook marks a silent group as announced planned work
Each rule fires only on its own key: another track's runtime key triggers nothing here.

A. Value rules (day hook). A flag is never a verdict and never changes a route; a person reads it. Every bound is the
declared measurement model of configs/defaults.yaml (A-METERERR, A-TMETERERR; keys meter.noise_abs_kwh,
meter.noise_rel_sd, meter.gain_sd, meter.quant_kwh, tmeter.noise_rel_sd, tmeter.gain_sd, tmeter.quant_kwh,
tmeter.noise_abs_kwh when given), read from that file only; nothing is fitted on any grid (I3). Only rows of the
replayed day (row >= day0) whose readings arrived by the console's last cursor are checked; a flag becomes visible at
the arrival of the latest reading it uses (at_interval), never earlier. A rule abstains (emits nothing) when an
input is missing.
  V1 negative energy on a meter without PV: a meter whose context pv_kw is 0 cannot export, so a reading
     E < -(meter.noise_abs_kwh + meter.quant_kwh) is flagged. A PV meter is skipped (export is legal); a meter whose
     PV information is missing (no pv_kw column, or NaN) abstains. One flag per run of consecutive flagged intervals
     of one meter, naming the first interval of the run; a run ends at the first interval that is not flagged.
  V2 customer energy above the transformer energy: line losses are never negative, so the reported customer energy
     cannot exceed the transformer energy by more than the declared error of every meter involved. The bound adds the
     declared one-sigma terms linearly (no multiplier; not a worst case: an error beyond one sigma, such as a
     transformer gain error, can flag a correct interval): sum over meters of (noise_abs_kwh + quant_kwh + (noise_rel_sd + gain_sd) |E_i|) plus
     (tmeter.noise_rel_sd + tmeter.gain_sd) |T| + tmeter.quant_kwh + tmeter.noise_abs_kwh, the sum over the meters
     that reported. Checked on intervals where the transformer reading exists and every meter that did not report
     has no PV (context pv_kw 0, SURGEDAY): such a meter cannot export, so its energy can only add to the customer
     total, and the reported readings alone still cannot exceed the transformer energy beyond their own declared
     error. A missing meter with PV, or with no PV information, makes the interval abstain (before SURGEDAY every
     meter had to report). One flag per interval, meters = the meters that reported.
     Physical assumption: no unmetered generation and no storage discharging behind the transformer. The data contract
     balance (docs/data_contract.md) has a storage term; the context files carry no storage information, so on a grid
     with storage this rule could flag a correct day. The demo grid has none.
  V3 energy above a physical bound per interval: not checkable on this data: the context files carry no connection
     rating with a stated unit (context/meters holds meter_id, concentrator_id, pv_kw only); the rule always abstains.
  V4 register going backwards: not checkable on this data: readings carry interval energy only, no cumulative
     register (schemas/reading.schema.json); the rule always abstains.

B. Planned-work mask. record: a silent group whose meters are ALL inside the announced set and whose onset interval
(group row t0 - day0, intervals of the replayed day) lies in the announced window, both ends included
(from_interval <= onset <= to_interval), gets rec["planned_work"] = {"source", "from_interval", "to_interval"}.
A group only partly inside the set, or with its onset outside the window, keeps its normal route. route: a record
with the marker goes to rule P-planned-work of configs/runtime_routes.yaml (inform only, handled by a person), unless
the detector calls the group a communication failure (power on: the announcement does not explain the silence, and
I5 keeps that verdict provisional with its re-check); the seam also never replaces A1-integrity, the G1 fits-neither
guard, a U- route or a route with the communication re-check. explain: one template sentence naming the announcement source and the
rule's action, only when the route is P-planned-work. I5: nothing here dispatches a crew or acts on a customer;
I6: every text is a template filled from the record or the readings.

Inputs: the observed readings and transformer series and the context meter table only (what the detector sees).
"""
import math
from pathlib import Path

import numpy as np
import yaml

from shahid import runtime_hooks

ROOT = Path(__file__).resolve().parents[2]
DEFAULTS = ROOT / "configs" / "defaults.yaml"
KIND = "consistency"
RULE = "P-planned-work"
NOT_CHECKABLE = {
    "V3": "Not checkable on this data: no connection rating with a stated unit in the context files.",
    "V4": "Not checkable on this data: readings carry interval energy only, no cumulative register.",
}
PLANNED_KEYS = ("meters", "from_interval", "to_interval", "source")


def model():
    """The declared measurement model: meter.* and tmeter.* of configs/defaults.yaml, nothing else."""
    d = yaml.safe_load(open(DEFAULTS, encoding="utf8"))
    return d["meter"], d["tmeter"]


def tol_negative(m):
    """V1 bound: absolute noise plus register resolution (meter.noise_abs_kwh + meter.quant_kwh), one sigma of the
    noise, so a correct low reading of a meter without PV can be flagged."""
    return float(m["noise_abs_kwh"]) + float(m["quant_kwh"])


def tol_balance(E_row, T_t, m, tm):
    """V2 bound for one interval: the declared one-sigma errors of every meter and the transformer meter, added
    linearly (not a worst case)."""
    per = float(m["noise_abs_kwh"]) + float(m["quant_kwh"])
    rel = float(m["noise_rel_sd"]) + float(m["gain_sd"])
    t_rel = float(tm["noise_rel_sd"]) + float(tm["gain_sd"])
    return (len(E_row) * per + rel * float(np.abs(E_row).sum()) + t_rel * abs(float(T_t))
            + float(tm["quant_kwh"]) + float(tm.get("noise_abs_kwh", 0.0)))


def _hm(i):
    return f"{(i * 15) // 60:02d}:{(i * 15) % 60:02d}"


def _known(A, day0):
    """Rows of the replayed day and, per cell, whether the reading arrived by the console's last cursor."""
    last = A.shape[0] - 1
    rows = np.arange(day0, A.shape[0])
    return rows, np.isfinite(A[rows]) & (A[rows] <= last)


def _at(a, day0):
    return int(math.ceil(float(a) - day0))


def rule_negative(E, A, meters, pv, day0, m):
    """V1 flags. pv: {meter id: pv_kw or None}; a meter without PV information abstains."""
    tol = tol_negative(m)
    rows, known = _known(A, day0)
    out = []
    for j, mid in enumerate(meters):
        p = pv.get(mid)
        if p is None or not np.isfinite(p) or p != 0:
            continue
        prev = False
        for k, t in enumerate(rows):
            hit = bool(known[k, j]) and float(E[t, j]) < -tol
            if hit and not prev:
                i = int(t - day0)
                out.append({"kind": KIND, "meters": [mid], "at_interval": _at(A[t, j], day0),
                            "text": (f"Consistency rule V1 (SIMULATED): meter {mid} has no PV (context pv_kw 0) but "
                                     f"reported {float(E[t, j]):.3f} kWh for the interval starting {_hm(i)} "
                                     f"(interval {i}), below minus the declared tolerance {tol:.4f} kWh "
                                     f"(meter.noise_abs_kwh + meter.quant_kwh, configs/defaults.yaml). Later "
                                     f"intervals of the same run are not flagged again. A flag, not a verdict: "
                                     f"a person checks the meter; no automatic action.")})
            prev = hit
    return out


def rule_balance(E, A, T, meters, day0, m, tm, pv=None):
    """V2 flags: intervals where the transformer reading exists and every meter that did not report has no PV.
    pv: {meter id: pv_kw or None}; without it every meter must report (a missing meter could be exporting)."""
    rows, known = _known(A, day0)
    no_pv = np.array([pv is not None and pv.get(mid) == 0 for mid in meters], dtype=bool)
    out = []
    for k, t in enumerate(rows):
        rep = known[k] & np.isfinite(E[t])
        if not np.isfinite(T[t]) or not rep.any() or not (rep | no_pv).all():
            continue
        s, tol = float(E[t][rep].sum()), tol_balance(E[t][rep], T[t], m, tm)
        if s - float(T[t]) > tol:
            i, n_rep, n_miss = int(t - day0), int(rep.sum()), int((~rep).sum())
            who = (f"every one of the {len(meters)} meters under the transformer reported; their readings" if not n_miss
                   else f"{n_rep} of the {len(meters)} meters under the transformer reported and the {n_miss} that did "
                        f"not have no PV (context pv_kw 0), so their energy could only add to the total; the reported "
                        f"readings")
            out.append({"kind": KIND, "meters": [mid for mid, r in zip(meters, rep) if r],
                        "at_interval": _at(A[t][rep].max(), day0),
                        "text": (f"Consistency rule V2 (SIMULATED): for the interval starting {_hm(i)} (interval {i}) "
                                 f"{who} add up to {s:.3f} kWh, above the transformer reading {float(T[t]):.3f} kWh by "
                                 f"more than the declared tolerance {tol:.3f} kWh (line losses are never negative; "
                                 f"tolerance from meter.* and tmeter.* in configs/defaults.yaml). A meter or the "
                                 f"transformer meter reads wrongly. A flag, not a verdict: a person checks; no "
                                 f"automatic action.")})
    return out


def rule_rating(*_):
    """V3: always abstains (NOT_CHECKABLE['V3'])."""
    return []


def rule_register(*_):
    """V4: always abstains (NOT_CHECKABLE['V4'])."""
    return []


def _runtime(ctx):
    return (ctx or {}).get("runtime") or {}


def day(E, A, T, meters, inputs, day0, ctx):
    if _runtime(ctx).get("consistency") is not True:
        return None
    m, tm = model()
    mt = inputs["meters"]
    ids = mt.meter_id.astype(str).tolist()
    vals = mt["pv_kw"].tolist() if "pv_kw" in mt.columns else [None] * len(ids)
    pv = {i: (None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v)) for i, v in zip(ids, vals)}
    flags = (rule_negative(E, A, meters, pv, day0, m) + rule_balance(E, A, T, meters, day0, m, tm, pv)
             + rule_rating() + rule_register())
    return sorted(flags, key=lambda f: (f["at_interval"], f["text"]))


def announcement(ctx):
    """The day's planned-work announcement, checked; None without one. A malformed announcement raises."""
    pw = _runtime(ctx).get("planned_work")
    if pw is None:
        return None
    if not isinstance(pw, dict) or set(PLANNED_KEYS) - set(pw):
        raise ValueError(f"planned_work needs the keys {PLANNED_KEYS}")
    a, b, src = pw["from_interval"], pw["to_interval"], pw["source"]
    if not (isinstance(pw["meters"], list) and pw["meters"] and all(isinstance(x, str) for x in pw["meters"])):
        raise ValueError("planned_work.meters must be a non-empty list of meter ids")
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in (a, b)) or not 0 <= a <= b:
        raise ValueError("planned_work needs integer intervals 0 <= from_interval <= to_interval")
    if not isinstance(src, str) or not src.strip():
        raise ValueError("planned_work.source must name who announced the work")
    return pw


def record(rec, group, ctx):
    pw = announcement(ctx)
    if pw is None:
        return None
    onset = int(group["t0"]) - int(ctx["day0"])
    if set(group["meters"]) <= set(pw["meters"]) and pw["from_interval"] <= onset <= pw["to_interval"]:
        return {**rec, "planned_work": {"source": pw["source"], "from_interval": int(pw["from_interval"]),
                                        "to_interval": int(pw["to_interval"])}}
    return None


def route(rec, route):
    """P-planned-work for an announced group, never for a communication-failure verdict (power on; I5 re-check)."""
    if not isinstance(rec.get("planned_work"), dict) or rec.get("cause") == "COMMS_FAILURE":
        return None
    return runtime_hooks.load_runtime_route(RULE)


def explain(rec, route, text):
    pw = rec.get("planned_work")
    if route.get("rule") != RULE or not isinstance(pw, dict):
        return None
    a, b = pw["from_interval"], pw["to_interval"]
    return (f"{text} Planned work was announced by {pw['source']} for intervals {a} to {b} of the day (from "
            f"{_hm(a)}, up to the interval starting {_hm(b)}) and covers every meter of this group, so rule {RULE} "
            f"applies: {route['action']}")


HOOK = {"record": record, "route": route, "explain": explain, "day": day, "kinds": (KIND,),
        "lanes": ("PLANNED", "FLAGS")}
