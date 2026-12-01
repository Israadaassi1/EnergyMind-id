"""Escalation policy v1.2 (protocol 11): routing on top of the frozen version 1 verdicts.

Origin: ORIGINAL. Status: IMPLEMENTED; DESIGN CHOICE, not validated with operators; measured on SIMULATED
data only. The detector, its parameters and its verdicts are unchanged: this module only decides who
handles a verdict and when an open case is re-checked.

Pure functions. The only I/O is reading the two configs (`configs/policy_v1_2.yaml`,
`configs/escalation.yaml`). It never reads the simulator's answer key or result files, and it never dispatches,
disconnects or contacts anyone: every route is a queue entry for a person, a provisional automatic
data-quality ticket, or a watch.

Time inside a case is counted in 15-minute intervals after the silence onset ("relative time"); an
arrival at relative time a means the reading was known from replay clock onset + a intervals on.
"""
import math

import numpy as np
import pandas as pd
import yaml

from shahid import explain

STEP = pd.Timedelta(minutes=15)
CAUSES = ("OUTAGE", "COMMS_FAILURE", "UNCERTAIN")
INF = math.inf
R3 = "R3-confident-comms-provisional"

_TOP = {"version", "default_profile", "guard", "gate", "recheck", "content", "profiles", "rules",
        "urgency_v1", "queue_v1", "witness"}
_SUB = {"guard": {"k", "k_source"}, "gate": {"min_meters_not_gated", "watch_intervals"},
        "recheck": {"after_intervals"}, "content": {"min_readings", "min_share", "max_abs_kwh"},
        "witness": {"frozen_intervals", "k", "pre_intervals"}}
_PROFILE = {"guard": (True, False), "gate": ("off", "close", "escalate"),
            "gate_outage": ("off", "same", "evidence"), "recheck": ("off", "decision", "onset"),
            "recheck_rules": None, "content": (True, False)}
_OPTIONAL = {"recheck_after_intervals": None, "watch_intervals": None, "content_rule": ("any", "majority")}
_RULE = {"handled_by", "urgency", "queue", "action"}
_HANDLERS = {"HUMAN", "AUTOMATED", "WATCH"}
NEW_RULES = {"A1-integrity", "A2-incomplete", "G1-fits-neither", "W-watch", "W-outage-watch", "W-closed",
             "W-escalated", "W-timeout", "W-closed-no-verdict", "W-outage-closed", "W-outage-escalated",
             "E-closed", "E1-backlog-missing", "E2-backlog-shows-no-power", "U-witness-unsupported", "U-upstream"}
_TABLE_TOP, _TABLE_RULE = {"rules", "default"}, {"id", "when", "action", "handled_by", "recheck_after_intervals"}
_TABLE_WHEN, _TABLE_DEFAULT = {"cause", "min_probability", "max_meters", "min_meters"}, {"action", "handled_by"}

# outcome of a case -> rule id of the route that carries it (names follow shahid/cp12.py where they exist)
OUTCOME_RULE = {"watch_resolved_comms": "W-closed", "watch_escalated": "W-escalated",
                "watch_timeout": "W-timeout", "watch_closed_no_verdict": "W-closed-no-verdict",
                "watch_outage_closed": "W-outage-closed", "watch_outage_escalated": "W-outage-escalated",
                "comms_confirmed": "E-closed", "comms_unconfirmed_timeout": "E1-backlog-missing",
                "e2_no_power": "E2-backlog-shows-no-power"}
INITIAL_OUTCOME = {"R1-large-outage": "outage_verdict", "R2-confident-outage": "outage_verdict",
                   "R3-confident-comms-provisional": "comms_auto_closed", "R4-comms-other": "comms_review",
                   "R5-uncertain": "uncertain", "default": "default_human", "A1-integrity": "integrity",
                   "A2-incomplete": "default_human", "G1-fits-neither": "guard_fits_neither",
                   "U-witness-unsupported": "witness_unsupported", "U-upstream": "upstream"}


def _keys(d, allowed, where):
    if not isinstance(d, dict):
        raise ValueError(f"{where}: expected a mapping")
    bad = set(d) - set(allowed)
    if bad:
        raise ValueError(f"{where}: unknown keys {sorted(bad)}")


# ------------------------------------------------------------------ configs
def load_config(path="configs/policy_v1_2.yaml", profile=None):
    """Policy config with the selected profile resolved under cfg['profile']; unknown keys raise."""
    with open(path, encoding="utf8") as f:
        cfg = yaml.safe_load(f)
    _keys(cfg, _TOP, path)
    missing = _TOP - set(cfg)
    if missing:
        raise ValueError(f"{path}: missing keys {sorted(missing)}")
    for k, allowed in _SUB.items():
        _keys(cfg[k], allowed, f"{path}:{k}")
    w = cfg["witness"]  # addendum F
    ints_ok = all(isinstance(w.get(x), int) and w[x] > 0 for x in ("frozen_intervals", "pre_intervals"))
    if set(w) != _SUB["witness"] or not ints_ok or not (isinstance(w["k"], (int, float)) and w["k"] > 0):
        raise ValueError(f"{path}: witness = {w!r}")
    for name, p in cfg["profiles"].items():
        _keys(p, {**_PROFILE, **_OPTIONAL}, f"{path}:profiles.{name}")
        for k in ("recheck_after_intervals", "watch_intervals"):  # optional curves (addenda B, D)
            h = p.get(k)
            if h is not None and (not isinstance(h, int) or h <= 0):
                raise ValueError(f"{path}: profile {name}: {k} = {h!r}")
        if p.get("content_rule", "any") not in _OPTIONAL["content_rule"]:
            raise ValueError(f"{path}: profile {name}: content_rule = {p['content_rule']!r}")
        for k, allowed in _PROFILE.items():
            if k not in p:
                raise ValueError(f"{path}: profile {name} lacks {k}")
            if allowed is not None and p[k] not in allowed:
                raise ValueError(f"{path}: profile {name}: {k} = {p[k]!r} not in {allowed}")
    _keys(cfg["rules"], NEW_RULES, f"{path}:rules")
    for rid, r in cfg["rules"].items():
        _keys(r, _RULE, f"{path}:rules.{rid}")
        if r["handled_by"] not in _HANDLERS:
            raise ValueError(f"{path}: rule {rid}: handled_by {r['handled_by']!r}")
    name = profile or cfg["default_profile"]
    if name not in cfg["profiles"]:
        raise ValueError(f"{path}: unknown profile {name!r}")
    return {**cfg, "profile_name": name, "profile": cfg["profiles"][name]}


def with_profile(cfg, name):
    if name not in cfg["profiles"]:
        raise ValueError(f"unknown profile {name!r}")
    return {**cfg, "profile_name": name, "profile": cfg["profiles"][name]}


def load_table(path="configs/escalation.yaml"):
    """The version 1 escalation table, unchanged, with its keys checked (unknown keys raise)."""
    with open(path, encoding="utf8") as f:
        t = yaml.safe_load(f)
    _keys(t, _TABLE_TOP, path)
    for r in t["rules"]:
        _keys(r, _TABLE_RULE, f"{path}:{r.get('id')}")
        _keys(r["when"], _TABLE_WHEN, f"{path}:{r.get('id')}.when")
    _keys(t["default"], _TABLE_DEFAULT, f"{path}:default")
    return t


# ------------------------------------------------------------------ records
def record(row, detector_version):
    """Version 1 verdict record plus the unrounded evidence the guard needs."""
    rec = explain.verdict_record(row, detector_version)
    rec["evidence_raw"] = {k: float(row[k]) for k in ("R", "M", "sd_O", "sd_C")}
    return rec


def record_from_values(cause, p_comms, n_meters, latency, R, M, sd_O, sd_C, onset=None, meters=None):
    """Minimal record (the fields `route` reads), built like `explain.verdict_record`."""
    p = None if p_comms is None or (isinstance(p_comms, float) and math.isnan(p_comms)) else float(p_comms)
    prob = (None if p is None else round(1 - p, 3)) if cause == "OUTAGE" else \
        (None if p is None else round(p, 3)) if cause == "COMMS_FAILURE" else None
    return {"cause": cause, "probability": prob, "onset": None if onset is None else str(onset),
            "latency_intervals": None if latency is None else int(latency),
            "evidence": {"n_meters": int(n_meters), "meters": list(meters or [])},
            "evidence_raw": {"R": R, "M": M, "sd_O": sd_O, "sd_C": sd_C}}


def _evidence(rec):
    raw = rec.get("evidence_raw") or {}
    vals = [raw.get(k) for k in ("R", "M", "sd_O", "sd_C")]
    if all(v is not None and np.isfinite(v) for v in vals):
        return [float(v) for v in vals], "raw"
    e = rec.get("evidence") or {}
    vals = [e.get(k) for k in ("visible_kwh", "expected_kwh", "sd_if_outage_kwh", "sd_if_comms_kwh")]
    if all(v is not None and np.isfinite(v) for v in vals):
        return [float(v) for v in vals], "rounded"
    return None, None


def fits_neither(R, M, sd_O, sd_C, k):
    """G1: the residual lies beyond the outage mean (away from M) by more than k sd_O, or beyond the
    comms mean (away from 0) by more than k sd_C. u = sign(M) R, sign(0) = +1."""
    u = R if M >= 0 else -R
    return bool(u < -k * sd_O or u > abs(M) + k * sd_C)


# ------------------------------------------------------------------ routing
def _new_rule(cfg, rid, **extra):
    r = cfg["rules"][rid]
    return {"rule": rid, "action": r["action"], "handled_by": r["handled_by"], "urgency": r["urgency"],
            "queue": r["queue"], **extra}


def _due_at(rec, rel):
    if rec.get("onset") in (None, "None"):
        return None
    return str(pd.Timestamp(rec["onset"]) + STEP * rel)


def route(rec, table, cfg):
    """Initial route of one verdict record under cfg['profile']. First match wins (protocol 11)."""
    prof, name = cfg["profile"], cfg["profile_name"]
    base = {"policy_version": "v1.2", "profile": name, "fits_neither": False, "reason": None,
            "recheck": None, "evidence_precision": None, "v1_rule": None}
    if rec.get("integrity_violation"):
        return {**base, **_new_rule(cfg, "A1-integrity"), "reason": "integrity violation (H5)"}
    w = rec.get("witness")  # addendum F: a record without this key routes as before
    if w is not None and not (isinstance(w, dict) and w.get("status") == "ok"):
        status = w.get("status") if isinstance(w, dict) else None
        reason = (w.get("reason") if isinstance(w, dict) else None) or f"witness status {status!r}"
        r = _new_rule(cfg, "U-upstream" if status == "silent_with_meters" else "U-witness-unsupported")
        return {**base, **r, "action": r["action"].replace("{reason}", reason), "reason": reason,
                "verdict_withheld": True}  # the verdict stays in the record, the operator is not shown it
    try:
        v1 = explain.escalate(rec, table)
        cause, n = rec["cause"], int(rec["evidence"]["n_meters"])
    except (KeyError, TypeError, ValueError):
        return {**base, **_new_rule(cfg, "A2-incomplete"), "reason": "record incomplete"}
    out = {**base, **v1, "v1_rule": v1["rule"], "urgency": cfg["urgency_v1"].get(v1["rule"], "immediate"),
           "queue": cfg["queue_v1"].get(v1["rule"], "uncertain")}
    if cause not in CAUSES:  # unknown cause: version 1's default (HUMAN), unchanged
        out["reason"] = "unknown cause"
        return out
    ev, precision = _evidence(rec)
    out["evidence_precision"] = precision
    if ev is not None:
        out["fits_neither"] = fits_neither(*ev, cfg["guard"]["k"])
    lat = rec.get("latency_intervals")
    meters = list((rec.get("evidence") or {}).get("meters") or [])
    gated = prof["gate"] != "off" and n < cfg["gate"]["min_meters_not_gated"]
    if gated and (cause != "OUTAGE" or prof["gate_outage"] != "off"):
        if lat is None:
            return {**base, **_new_rule(cfg, "A2-incomplete"), "v1_rule": v1["rule"],
                    "reason": "decision time missing"}
        outage_ev = cause == "OUTAGE" and prof["gate_outage"] == "evidence"
        due = int(lat) + (prof.get("watch_intervals") or cfg["gate"]["watch_intervals"])
        rid = "W-outage-watch" if outage_ev else "W-watch"
        mode = "escalate" if outage_ev else prof["gate"]
        return {**out, **_new_rule(cfg, rid), "reason": "small silent group: watched",
                "recheck": {"kind": "watch_outage" if outage_ev else "watch", "mode": mode,
                            "anchor": "decision", "due_rel": due, "content": bool(prof["content"]),
                            "content_rule": prof.get("content_rule", "any"),
                            "onset": rec.get("onset"), "due_at": _due_at(rec, due), "meters": meters}}
    if v1["handled_by"] == "AUTOMATED" and prof["guard"]:
        if ev is None:
            return {**out, **_new_rule(cfg, "A2-incomplete"), "reason": "evidence missing for the guard"}
        if out["fits_neither"]:
            return {**out, **_new_rule(cfg, "G1-fits-neither"), "reason": "evidence fits neither cause"}
    if prof["recheck"] != "off" and v1["rule"] in prof["recheck_rules"]:
        if prof["recheck"] == "onset":
            horizon = prof.get("recheck_after_intervals") or cfg["recheck"]["after_intervals"]
            due, anchor = max(horizon, int(lat or 0)), "onset"  # never due before the decision
        else:  # CP11: re-check one watch length after the decision
            if lat is None:
                return {**base, **_new_rule(cfg, "A2-incomplete"), "v1_rule": v1["rule"],
                        "reason": "decision time missing"}
            due, anchor = int(lat) + cfg["gate"]["watch_intervals"], "decision"
        out.update(handled_by="AUTOMATED", urgency="provisional", queue="provisional",
                   recheck={"kind": "backlog", "mode": prof["recheck"], "anchor": anchor, "due_rel": due,
                            "content": bool(prof["content"]), "content_rule": prof.get("content_rule", "any"),
                            "onset": rec.get("onset"),
                            "due_at": _due_at(rec, due), "meters": meters})
    return out


# ------------------------------------------------------------------ re-check
def backlog_times(arrival, energy, cfg, power_fail=None):
    """Event times of one silent group from its delivered readings (relative time, inf = not arrived).

    arrival, energy: arrays (W, n) for intervals onset + 0 .. W-1 of the n silent meters.
    Returns t_major (more than half delivered the onset-interval reading), t_all_power (every meter
    delivered it with |energy| above the no-energy level), t_e2 (first meter whose delivered backlog, i.e.
    readings that arrived after the end of their own interval, shows no power), t_resume (median over
    meters of the first arrival of any reading), delivered (count)."""
    arrival = np.asarray(arrival, float)
    energy = np.asarray(energy, float)
    W, n = arrival.shape
    c = cfg["content"]
    a0 = arrival[0]
    t_major = float(np.sort(a0)[n // 2]) if n else INF
    pos = np.isfinite(a0) & (np.abs(np.nan_to_num(energy[0], nan=0.0)) > c["max_abs_kwh"])
    t_all_power = float(a0.max()) if n and pos.all() else INF
    t_e2 = INF
    late = arrival > (np.arange(W) + 1)[:, None]  # backlog: delivered after the end of its own interval
    for j in range(n):
        a = arrival[:, j]
        ok = np.isfinite(a) & late[:, j]
        if power_fail is not None:
            pf = ok & np.asarray(power_fail)[:, j].astype(bool)
            if pf.any():
                t_e2 = min(t_e2, float(a[pf].min()))
        if ok.sum() < c["min_readings"]:
            continue
        order = np.argsort(a[ok], kind="stable")
        ts = a[ok][order]
        zero = (np.abs(energy[:, j][ok][order]) <= c["max_abs_kwh"]).astype(float)
        cnt, zc = np.arange(1, len(ts) + 1), np.cumsum(zero)
        last = np.r_[ts[1:] != ts[:-1], True]  # decide after every reading of the same arrival time
        hit = last & (cnt >= c["min_readings"]) & (zc >= c["min_share"] * cnt)
        if hit.any():
            t_e2 = min(t_e2, float(ts[hit][0]))
    first = np.where(np.isfinite(arrival).any(0), np.min(arrival, 0), INF) if W else np.full(n, INF)
    t_resume = float(np.median(first)) if n else INF
    return {"n": int(n), "delivered": int(np.isfinite(a0).sum()), "t_major": t_major,
            "t_all_power": t_all_power, "t_e2": t_e2, "t_e2m": _e2_majority(arrival, energy, late, c, power_fail),
            "t_resume": t_resume, "t_clear": _t_clear(arrival, energy, late, c, t_major)}


def _t_clear(arrival, energy, late, c, t_major):
    """Addendum E: first time >= t_major at which no meter is pending (inf if never). A meter is pending from
    its first late reading, if near zero, until its min_readings-th late reading arrives or a late reading with
    power arrives. NaN energy is not near zero (console arrival-only replay: never pending, as before)."""
    spans = []
    for j in range(arrival.shape[1]):
        ok = np.isfinite(arrival[:, j]) & late[:, j]
        if not ok.any():
            continue
        order = np.argsort(arrival[:, j][ok], kind="stable")
        ts = arrival[:, j][ok][order]
        zero = np.abs(energy[:, j][ok][order]) <= c["max_abs_kwh"]
        if not zero[0]:
            continue
        end = ts[c["min_readings"] - 1] if len(ts) >= c["min_readings"] else INF
        if not zero.all():
            end = min(end, ts[np.argmin(zero)])
        spans.append((ts[0], float(end)))
    t = t_major
    while t < INF:
        ends = [e for a, e in spans if a <= t < e]
        if not ends:
            return float(t)
        t = max(ends)
    return INF


def _e2_majority(arrival, energy, late, c, power_fail=None):
    """Addendum D (profile v1_2m): first arrival time at which at least half of the meters whose backlog can
    be tested (at least min_readings late readings, or a power-fail reading) show no power; tie -> person."""
    W, n = arrival.shape
    ok = np.isfinite(arrival) & late
    T = np.unique(arrival[ok])
    if not len(T):
        return INF
    D, Pn = np.zeros(len(T)), np.zeros(len(T))
    for j in range(n):
        a = arrival[:, j][ok[:, j]]
        if not len(a):
            continue
        order = np.argsort(a, kind="stable")
        ts = a[order]
        zero = (np.abs(energy[:, j][ok[:, j]][order]) <= c["max_abs_kwh"]).astype(float)
        k = np.searchsorted(ts, T, side="right")
        zc = np.r_[0.0, np.cumsum(zero)][k]
        pf_t = INF
        if power_fail is not None:
            pf = np.asarray(power_fail)[:, j][ok[:, j]].astype(bool)
            pf_t = float(a[pf].min()) if pf.any() else INF
        by_count = k >= c["min_readings"]
        tested = by_count | (T >= pf_t)
        nopower = (T >= pf_t) | (by_count & (zc >= c["min_share"] * k))
        D += tested
        Pn += nopower
    hit = (D >= 1) & (2 * Pn >= D)
    return float(T[hit][0]) if hit.any() else INF


def resolve(rc, t):
    """Outcome of an open case (route['recheck']) from its event times: (outcome, relative time, human)."""
    due = rc["due_rel"]
    key = "t_e2m" if rc.get("content_rule") == "majority" else "t_e2"
    e2 = t.get(key, INF) if rc.get("content") else INF
    e2 = e2 if e2 <= due else INF
    kind, mode = rc["kind"], rc.get("mode")
    if kind == "watch_outage":
        if e2 < INF:
            return "e2_no_power", e2, True
        if t["t_all_power"] <= due:
            return "watch_outage_closed", due, False
        return "watch_outage_escalated", due, True
    close = max(t["t_major"], t.get("t_clear", 0.0)) if rc.get("content") else t["t_major"]  # addendum E
    close = close if close <= due else INF
    if kind == "watch" and mode == "close":  # CP11 study gate (no content rule)
        if close < INF:
            return "watch_resolved_comms", close, False
        if t["t_resume"] > due:
            return "watch_timeout", due, True
        return "watch_closed_no_verdict", due, False
    if e2 < INF and e2 <= close:  # a tie goes to the person
        return "e2_no_power", e2, True
    if close < INF:
        return ("watch_resolved_comms" if kind == "watch" else "comms_confirmed"), close, False
    return ("watch_escalated" if kind == "watch" else "comms_unconfirmed_timeout"), due, True


def outcome(r, times, latency):
    """Final outcome of a route: (outcome, relative time of the human item, or None if no person).
    `latency` is the decision time after the onset (the time of an immediate human item)."""
    if r["recheck"] is None:
        o = INITIAL_OUTCOME.get(r["rule"], "default_human")
        return o, (None if r["handled_by"] == "AUTOMATED" else float(latency or 0))
    o, at, human = resolve(r["recheck"], times)
    return o, (float(at) if human else None)


def backlog(readings, meters, onset, now, cfg):
    """Delivery state of the silent meters from the readings that arrived by `now` (observed data only).

    readings: meter_id, interval_start, energy_kwh, arrival_ts (optional `status`, "power_fail")."""
    onset, now = pd.Timestamp(onset), pd.Timestamp(now)
    W, n = cfg["recheck"]["after_intervals"], len(meters)
    col = {m: j for j, m in enumerate(map(str, meters))}
    arr, en = np.full((W, n), INF), np.full((W, n), np.nan)
    pf = np.zeros((W, n), bool)
    r = readings[readings.meter_id.astype(str).isin(col) & (pd.to_datetime(readings.arrival_ts) <= now)]
    i = np.rint((pd.to_datetime(r.interval_start) - onset) / STEP).astype(int).to_numpy()
    keep = (i >= 0) & (i < W)
    r, i = r[keep], i[keep]
    j = r.meter_id.astype(str).map(col).to_numpy()
    arr[i, j] = ((pd.to_datetime(r.arrival_ts) - onset) / STEP).to_numpy(float)
    en[i, j] = r.energy_kwh.to_numpy(float)
    if "status" in r:
        pf[i, j] = (r.status.astype(str) == "power_fail").to_numpy()
    out = backlog_times(arr, en, cfg, pf)
    out["now_rel"] = float((now - onset) / STEP)
    return out


def recheck(r, b, now, cfg):
    """State of an open case at `now` given `b = backlog(...)` built from data arrived by `now`."""
    rc = r["recheck"]
    if rc is None:
        return {"state": "final", "rule": r["rule"], "handled_by": r["handled_by"]}
    o, at, human = resolve(rc, b)
    now_rel = float((pd.Timestamp(now) - pd.Timestamp(rc["onset"])) / STEP)
    if at > now_rel:
        return {"state": "pending", "rule": r["rule"], "due_at": rc["due_at"], "delivered": b["delivered"],
                "n": b["n"], "outcome": None}
    rid = OUTCOME_RULE[o]
    return {"state": "escalated" if human else "closed", "outcome": o,
            **_new_rule(cfg, rid), "at": str(pd.Timestamp(rc["onset"]) + STEP * at),
            "delivered": b["delivered"], "n": b["n"]}
