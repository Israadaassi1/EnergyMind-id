"""Protocol 12: a weekly per-meter health monitor against drift, biased and falsified readings.

Origin: ORIGINAL. Status: SIMULATED on SimBench grids; nothing here is utility data or field validation.
Protocol: docs/process/protocols/12_meter_health.md (registered before this code). Settings:
configs/p12_monitor.yaml (rules, routing, templates) and configs/p12_study.yaml (classes, seeds, grids).

Monitor side (reads delivered readings and transformer readings only; never truth or injected classes):
  M1  protocol 06's D2 per 7-day week, standardised per meter on its own fault-free training weeks,
      alarm when |z| > theta1;  M2  two one-sided CUSUMs of the same z (k = 0.5), reset after alarm;
  R1  replay rule, R2 frozen rule (exact repetition; simulator properties, not claims).
Thresholds theta1, theta2 come from fault-free development data only (semiurb5 validation weeks) and
are frozen in results/p12/dev.json; the variant run reads them and changes nothing.
Authority (I5): routing by what the monitor sees (configs/p12_monitor.yaml); nothing acts on a customer.
Version 1 (shahid/detect.py) is not touched; E6 only runs it unchanged.

Run:
  python -m shahid.p12_meter_health           fast: assemble results/p12/meter_health.json
  python -m shahid.p12_meter_health worlds    build the two fault-free worlds if their cache is absent (heavy)
  python -m shahid.p12_meter_health dev       development, semiurb5 -> results/p12/dev.json (heavy)
  python -m shahid.p12_meter_health variant   partly new, urban6--1-sw -> results/p12/variant.json (heavy)
  python -m shahid.p12_meter_health e6        version 1 with one tampered meter -> results/p12/e6.json (heavy)
"""
import hashlib
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from shahid.p3_single_meter import RIDGE, d2_stat

OUT = Path("results/p12")
PROTOCOL = "docs/process/protocols/12_meter_health.md"
DAY, WEEK = 96, 672


def load_yaml(path):
    with open(path, encoding="utf8") as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------- monitor side (observed data only)

def load_monitor_inputs(scenario_dir):
    """What the weekly job may read: observed readings, transformer readings, meter list."""
    d = Path(scenario_dir)
    return {"readings": pd.read_parquet(d / "observed" / "meter_readings.parquet"),
            "trafo": pd.read_parquet(d / "observed" / "transformer.parquet"),
            "meters": pd.read_parquet(d / "context" / "meters.parquet")}


def monitor_arrays(inputs):
    """Wide delivered readings E (T x N, NaN = never arrived; delayed readings count, the job runs after
    the week) and transformer energy T."""
    idx = pd.DatetimeIndex(inputs["trafo"].interval_start)
    ids = inputs["meters"].meter_id.astype(str).tolist()
    r = inputs["readings"]
    E = np.full((len(idx), len(ids)), np.nan)
    E[idx.get_indexer(r.interval_start), pd.Index(ids).get_indexer(r.meter_id.astype(str))] = r.energy_kwh.to_numpy()
    return ids, E, inputs["trafo"].energy_kwh.to_numpy()


def n_weeks(n_rows):
    return n_rows // WEEK


def d2_weeks(T, X):
    """D2 coefficients (protocol 06, unchanged) for every full week: (W, N)."""
    return np.array([d2_stat(T, X, w * WEEK, (w + 1) * WEEK) for w in range(n_weeks(len(T)))])


class D2Window:
    """D2 for one window, with a fast path when one meter's column changes (tests: equals d2_stat)."""

    def __init__(self, T, X, a, b):
        Xw = X[a:b]
        gap = T[a:b] - Xw.sum(1)
        mu, sd = Xw.mean(0), Xw.std(0)
        self.sd = np.where(sd > 0, sd, 1.0)
        self.Xw, self.Z, self.y = Xw, (Xw - mu) / self.sd, gap - gap.mean()
        self.G = self.Z.T @ self.Z + RIDGE * np.eye(Xw.shape[1])
        self.Zy = self.Z.T @ self.y
        self.beta = np.linalg.solve(self.G, self.Zy) / self.sd

    def replace(self, m, x):
        """D2 coefficients when meter m's column in this window becomes x."""
        dc = x - self.Xw[:, m]
        dc = dc - dc.mean()
        y = self.y - dc
        s = x.std()
        s = s if s > 0 else 1.0
        zm = (x - x.mean()) / s
        g = self.Z.T @ zm
        G = self.G.copy()
        G[m, :] = g
        G[:, m] = g
        G[m, m] = zm @ zm + RIDGE
        rhs = self.Zy - self.Z.T @ dc
        rhs[m] = zm @ y
        sd = self.sd.copy()
        sd[m] = s
        return np.linalg.solve(G, rhs) / sd


def standardise(B, train_weeks):
    """Per-meter centre (median) and spread (1.4826 MAD) of the D2 coefficient on training weeks.
    A meter with zero spread is not scored (its z is 0, so it never alarms)."""
    Bt = B[train_weeks]
    c = np.median(Bt, 0)
    s = 1.4826 * np.median(np.abs(Bt - c), 0)
    scored = np.isfinite(s) & (s > 0)
    return c, np.where(scored, s, 1.0), scored


def zscores(B, c, s, scored):
    return np.where(scored, (B - c) / s, 0.0)


def cusum(Z, k, h, state=None):
    """Two one-sided CUSUMs per meter over the rows of Z (weeks), reset to 0 after an alarm.
    Returns alarms, the statistic max(S+, S-) before any reset, the direction (+1: S+ crossed, the
    meter reports too little), and the final state (S+, S-)."""
    n = Z.shape[1]
    sp, sm = (np.zeros(n), np.zeros(n)) if state is None else (state[0].copy(), state[1].copy())
    al, st, dr = np.zeros(Z.shape, bool), np.zeros(Z.shape), np.zeros(Z.shape, int)
    for i, z in enumerate(Z):
        sp = np.maximum(0.0, sp + z - k)
        sm = np.maximum(0.0, sm - z - k)
        st[i] = np.maximum(sp, sm)
        dr[i] = np.where(sp >= sm, 1, -1)
        al[i] = st[i] > h
        sp[al[i]] = 0.0
        sm[al[i]] = 0.0
    return al, st, dr, (sp, sm)


def slot_expectation(E, history_days):
    """Same-slot median of the previous history_days days of delivered readings: (D, 96, N)."""
    D = len(E) // DAY
    R = E[:D * DAY].reshape(D, DAY, -1)
    X = np.full(R.shape, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for d in range(1, D):
            X[d] = np.nanmedian(R[max(0, d - history_days):d], 0)
    return X


def run_length(b):
    """Length of the run of True ending at each position, along axis 0."""
    idx = np.arange(len(b)).reshape(-1, *([1] * (b.ndim - 1)))
    last = np.maximum.accumulate(np.where(b, -1, idx), axis=0)
    return np.where(b, idx - last, 0)


def r1_days(E, p):
    """Replay rule per day (D, N): >= min_run consecutive intervals equal to the same interval of the
    day before (exact, both delivered) with a same-slot expectation >= min_expected_kwh."""
    D = len(E) // DAY
    R = E[:D * DAY].reshape(D, DAY, -1)
    X = slot_expectation(E, p["history_days"])
    out = np.zeros((D, R.shape[2]), bool)
    q = (R[1:] == R[:-1]) & (X[1:] >= p["min_expected_kwh"])
    out[1:] = run_length(np.moveaxis(q, 1, 0)).max(0) >= p["min_run"]
    return out


def r2_days(E, p):
    """Frozen rule per day (D, N): >= min_run consecutive delivered readings exactly equal, each with a
    same-slot expectation >= min_expected_kwh (a missing reading breaks the run)."""
    D = len(E) // DAY
    Ef = E[:D * DAY]
    ok = slot_expectation(E, p["history_days"]).reshape(D * DAY, -1) >= p["min_expected_kwh"]
    pair = np.zeros(ok.shape, bool)
    pair[1:] = (Ef[1:] == Ef[:-1]) & ok[1:] & ok[:-1]
    return (run_length(pair) >= p["min_run"] - 1).reshape(D, DAY, -1).any(1)


def weekly(days_bool, W):
    return days_bool[:W * 7].reshape(W, 7, -1).any(1)


def route(kind, mcfg):
    r = mcfg["routing"][kind]
    return {"class": r["class"], "automatic": list(r["automatic"]), "human": r["human"],
            "weekly_review": bool(mcfg["weekly_review"])}


def explain(finding, mcfg):
    return mcfg["templates"][finding["kind"]].format(**finding)


def week_findings(week, ids, z, m1, m2, m2dir, m2stat, r1, r2, th, mcfg):
    """Finding records of one weekly check, routed and explained (one record per rule that alarms)."""
    out = []
    for n, mid in enumerate(ids):
        hits = []
        if m1[n]:
            hits.append(("M1", "M_LOW" if z[n] > 0 else "M_HIGH", float(z[n]), th["theta1"]))
        if m2[n]:
            hits.append(("M2", "M_LOW" if m2dir[n] > 0 else "M_HIGH", float(m2stat[n]), th["theta2"]))
        if r2[n]:
            hits.append(("R2", "R2_FROZEN", float(mcfg["rules"]["r2"]["min_run"]), None))
        if r1[n]:
            hits.append(("R1", "R1_REPLAY", float(mcfg["rules"]["r1"]["min_run"]), None))
        for rule, kind, stat, thr in hits:
            f = {"meter": mid, "week": int(week), "rule": rule, "kind": kind, "stat": stat,
                 "thr": float("nan") if thr is None else float(thr)}
            out.append({**f, "route": route(kind, mcfg), "explanation": explain(f, mcfg)})
    return out


def replay_findings(E, ids, mcfg, week, days=7):
    """Runtime entry (T28): the weekly review of the demo replay, rules R1 (replay) and R2 (frozen) only, over the
    last `days` days of the delivered readings E (T x N); records as week_findings, routed and explained from
    configs/p12_monitor.yaml. Reads nothing but E; no threshold is selected or changed (I3).
    shortcut: M1/M2 standardise each meter on its own training weeks, which results/p12 does not store and the
    15-day demo world cannot hold. At replay time they run as a flag only (shahid/hooks/t44_drift.py, T44) on a world
    holding t44_drift.min_weeks of history; findings here stay R1/R2."""
    D = len(E) // DAY
    r1 = r1_days(E, mcfg["rules"]["r1"])[max(0, D - days):D].any(0)
    r2 = r2_days(E, mcfg["rules"]["r2"])[max(0, D - days):D].any(0)
    none = np.zeros(len(ids), bool)
    nan = {"theta1": float("nan"), "theta2": float("nan")}  # unused: M1 and M2 never alarm here
    return week_findings(week, ids, np.zeros(len(ids)), none, none, np.zeros(len(ids)), np.zeros(len(ids)), r1, r2,
                         nan, mcfg)


AUTHORITY = ["H5", "H4_OR_H5", "H4"]  # most human authority first (protocol 12 addendum B)


def meter_week_class(classes):
    """One alarm per meter-week: the class with the most human authority among its findings, or None."""
    return next((c for c in AUTHORITY if c in classes), None)


def kinds_of(z, m1, m2, m2dir, r1, r2):
    """Finding kinds of one meter in one weekly check."""
    k = []
    if m1:
        k.append("M_LOW" if z > 0 else "M_HIGH")
    if m2:
        k.append("M_LOW" if m2dir > 0 else "M_HIGH")
    if r2:
        k.append("R2_FROZEN")
    if r1:
        k.append("R1_REPLAY")
    return k


MONITOR_FUNCTIONS = [load_monitor_inputs, monitor_arrays, n_weeks, d2_weeks, D2Window, standardise,
                     zscores, cusum, slot_expectation, run_length, r1_days, r2_days, weekly, route,
                     explain, week_findings, replay_findings, meter_week_class, kinds_of]


# ---------------------------------------------------------------- selection (fault-free development only)

def week_role_mask(W, start, mods):
    w = np.arange(W)
    return (w >= start) & np.isin(w % 4, mods)


def select_theta1(Z, val, scored, q):
    return float(np.quantile(np.abs(Z[val][:, scored]), 1 - q))


def m2_alarms(Z, start, k, h):
    al = np.zeros(Z.shape, bool)
    al[start:] = cusum(Z[start:], k, h)[0]
    return al


def select_theta2(Z, val, scored, start, m2):
    grid = np.round(np.arange(m2["h_min"], m2["h_max"] + 1e-9, m2["h_step"]), 1)
    for h in grid:
        if m2_alarms(Z, start, m2["k"], h)[val][:, scored].mean() <= m2["fa_target"]:
            return float(h), True
    return float(grid[-1]), False


# ---------------------------------------------------------------- evaluation side

def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [float(c - h), float(c + h)]


def rate(k, n):
    return {"k": int(k), "n": int(n), "rate": float(k / n) if n else None, "wilson95": wilson(k, n)}


def impute_col(raw, filled, a, b):
    """cp8_single_meter.impute for one column from row a to b: a missing reading takes the same-slot
    median of the previous 14 days of the column being filled (rows before a are already filled)."""
    x = np.array(filled, dtype=float, copy=True)
    x[a:b] = raw[a:b]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for t in np.flatnonzero(np.isnan(raw[a:b])) + a:
            h = t - DAY * np.arange(1, 15)
            h = h[h >= 0]
            x[t] = np.nanmedian(x[h]) if len(h) else 0.0
    x[a:b] = np.nan_to_num(x[a:b])
    return x


def fault_free_state(E, T, ids, mcfg, scfg, role, th=None):
    """Everything the evaluation needs from one fault-free year (monitor statistics + selection)."""
    from shahid.cp8_single_meter import impute
    W, start, rules = n_weeks(len(T)), mcfg["rules"]["start_week"], mcfg["rules"]
    roles = scfg["week_roles"]
    X = impute(E)
    B = d2_weeks(T, X)
    train = week_role_mask(W, start, roles["train"])
    c, s, scored = standardise(B, train)
    Z = zscores(B, c, s, scored)
    if role == "dev":
        val = week_role_mask(W, start, roles["validation"])
        t1 = select_theta1(Z, val, scored, rules["m1"]["fa_target"])
        t2, feasible = select_theta2(Z, val, scored, start, rules["m2"])
        th = {"theta1": t1, "theta2": t2, "theta2_feasible": feasible}
        fa_weeks = week_role_mask(W, start, roles["test"])
    else:
        fa_weeks = week_role_mask(W, start, scfg["variant_fa_weeks"])
    m1 = np.abs(Z) > th["theta1"]
    m1[:start] = False
    k = rules["m2"]["k"]
    m2 = np.zeros(Z.shape, bool)
    m2st, m2dr = np.zeros(Z.shape), np.zeros(Z.shape, int)
    states = {}
    sp = sm = np.zeros(len(ids))
    for w in range(start, W):  # fault-free CUSUM, keeping the state before every week
        states[w] = (sp.copy(), sm.copy())
        a, st, dr, (sp, sm) = cusum(Z[w:w + 1], k, th["theta2"], (sp, sm))
        m2[w], m2st[w], m2dr[w] = a[0], st[0], dr[0]
    r1 = weekly(r1_days(E, rules["r1"]), W)
    r2 = weekly(r2_days(E, rules["r2"]), W)
    r1[:start] = r2[:start] = False
    return {"X": X, "B": B, "c": c, "s": s, "scored": scored, "Z": Z, "th": th, "W": W,
            "start": start, "win": {}, "m1": m1, "m2": m2, "m2st": m2st, "m2dr": m2dr, "states": states,
            "r1": r1, "r2": r2, "fa_weeks": fa_weeks,
            "val_weeks": week_role_mask(W, start, roles["validation"])}


def false_alarms(ff, weeks, ids, mcfg):
    """E1 on fault-free weeks: per rule and for the union, per meter-week and per meter-day."""
    sc = ff["scored"]
    out = {}
    for name, A, cols in [("M1", ff["m1"], sc), ("M2", ff["m2"], sc), ("R1", ff["r1"], None), ("R2", ff["r2"], None)]:
        a = A[weeks] if cols is None else A[weeks][:, cols]
        out[name] = {**rate(a.sum(), a.size), "per_meter_day": float(a.mean() / 7)}
    U = (ff["m1"] | ff["m2"] | ff["r1"] | ff["r2"])[weeks]
    out["union"] = {**rate(U.sum(), U.size), "per_meter_day": float(U.mean() / 7),
                    "share_of_meters_with_a_false_alarm": float(U.any(0).mean())}
    out["fa_condition"] = {r: (out[r]["wilson95"][0] is not None and out[r]["wilson95"][0] <= 0.01)
                           for r in ("M1", "M2")}
    per = {}  # addendum B: one alarm per meter-week, credited H5, then H4_OR_H5, then H4
    for w in np.flatnonzero(weeks):
        cls = {}
        for f in week_findings(w, ids, ff["Z"][w], ff["m1"][w], ff["m2"][w], ff["m2dr"][w], ff["m2st"][w],
                               ff["r1"][w], ff["r2"][w], ff["th"], mcfg):
            cls.setdefault(f["meter"], set()).add(f["route"]["class"])
        for c in cls.values():
            top = meter_week_class(c)
            per[top] = per.get(top, 0) + 1
    out["meter_week_alarms_by_route_class"] = per
    out["meter_weeks_R1_and_R2"] = int((ff["r1"] & ff["r2"])[weeks].sum())
    out["meter_weeks"] = int(U.size)
    out["weeks"] = [int(w) for w in np.flatnonzero(weeks)]
    out["n_meters_unscored_d2"] = int((~sc).sum())
    return out


def episode(ff, E, T, x_rep, m, d0, cls, value, horizon, mcfg, quant):
    """One injected episode: first alarming check per rule, with the paired null (no injection)."""
    from shahid import inject
    rules, W = mcfg["rules"], ff["W"]
    w0, w1 = d0 // 7, (d0 + horizon - 1) // 7
    t0 = d0 * DAY
    t_end = (w1 + 1) * WEEK if cls in inject.PERSISTENT else t0 + horizon * DAY
    spec = {"class": cls, "meter": m, "value": value, "start_step": t0, "duration_steps": t_end - t0}
    raw = inject.posthoc(E, x_rep, spec, quant)
    xi = impute_col(raw, ff["X"][:, m], t0, (w1 + 1) * WEEK)
    Zi = np.empty((w1 - w0 + 1, E.shape[1]))
    for i, w in enumerate(range(w0, w1 + 1)):
        if w not in ff["win"]:  # one fault-free window per week, reused by every episode
            ff["win"][w] = D2Window(T, ff["X"], w * WEEK, (w + 1) * WEEK)
        win = ff["win"][w]
        Zi[i] = zscores(win.replace(m, xi[w * WEEK:(w + 1) * WEEK]), ff["c"], ff["s"], ff["scored"])
    m1 = np.abs(Zi) > ff["th"]["theta1"]
    m2, m2st, m2dr, _ = cusum(Zi, rules["m2"]["k"], ff["th"]["theta2"], ff["states"][w0])
    a_day = 7 * w0 - 15  # 14 days of history for the first check's days
    Es = raw[a_day * DAY:(w1 + 1) * WEEK, None]
    sl = slice(7 * w0 - a_day, 7 * (w1 + 1) - a_day)
    r1 = r1_days(Es, rules["r1"])[sl, 0].reshape(-1, 7).any(1)
    r2 = r2_days(Es, rules["r2"])[sl, 0].reshape(-1, 7).any(1)
    checks = np.arange(w0, w1 + 1)
    inj = {"M1": m1[:, m], "M2": m2[:, m], "R1": r1, "R2": r2}
    nul = {"M1": ff["m1"][checks, m], "M2": ff["m2"][checks, m], "R1": ff["r1"][checks, m], "R2": ff["r2"][checks, m]}
    for d in (inj, nul):
        d["D2"] = d["M1"] | d["M2"]
        d["union"] = d["D2"] | d["R1"] | d["R2"]

    def first(a):
        i = np.flatnonzero(a)
        return int(7 * (checks[i[0]] + 1) - d0) if len(i) else None

    rec = {"meter": m, "d0": d0}
    for r in inj:
        rec[f"days_{r}"] = first(inj[r])
        rec[f"null_days_{r}"] = first(nul[r])
    i1, i2 = np.flatnonzero(m1[:, m]), np.flatnonzero(m2[:, m])
    rec["loc_M1"] = bool(np.argmax(np.abs(Zi[i1[0]])) == m) if len(i1) else None
    rec["loc_M2"] = bool(np.argmax(m2st[i2[0]]) == m) if len(i2) else None
    others = np.ones(E.shape[1], bool)
    others[m] = False
    others &= ff["scored"]
    rec["other_M1"], rec["other_M1_null"] = int(m1[:, others].sum()), int(ff["m1"][checks][:, others].sum())
    rec["other_M2"], rec["other_M2_null"] = int(m2[:, others].sum()), int(ff["m2"][checks][:, others].sum())
    rec["other_meter_checks"] = int(others.sum() * len(checks))
    for c in AUTHORITY:  # addendum B: the corrupted meter's alarm weeks, one per meter-week
        rec[f"alarm_weeks_{c}"] = 0
    for i in range(len(checks)):
        k = kinds_of(Zi[i, m], m1[i, m], m2[i, m], m2dr[i, m], r1[i], r2[i])
        top = meter_week_class({mcfg["routing"][x]["class"] for x in k})
        if top:
            rec[f"alarm_weeks_{top}"] += 1
    rec["weeks_R1_and_R2"] = int((r1 & r2).sum())
    rec["checks"] = int(len(checks))
    return rec


def times_summary(days, horizon, rng, n_boot):
    t = np.array([np.inf if d is None else d for d in days], float)
    # inverted CDF: the smallest time by which that share is detected; "more than the horizon" (inf)
    # exactly when fewer than that share is detected within it
    q = np.quantile(t, [0.25, 0.5, 0.75], method="inverted_cdf")
    boot = np.quantile(t[rng.integers(0, len(t), (n_boot, len(t)))], 0.5, axis=1, method="inverted_cdf")
    ci = np.quantile(boot, [0.025, 0.975], method="inverted_cdf")
    f = lambda v: None if not np.isfinite(v) else float(v)  # noqa: E731
    return {"median_days": f(q[1]), "q25_days": f(q[0]), "q75_days": f(q[2]),
            "median_weeks": None if not np.isfinite(q[1]) else float(q[1] / 7),
            "median_ci95_days": [f(ci[0]), f(ci[1])],
            "median_more_than_horizon": bool(not np.isfinite(q[1])), "horizon_days": horizon}


def summarise(recs, horizon, within, rng, n_boot, tercile):
    n = len(recs)
    out = {"n": n}
    for r in ["M1", "M2", "R1", "R2", "D2", "union"]:
        d = [x[f"days_{r}"] for x in recs]
        dn = [x[f"null_days_{r}"] for x in recs]
        out[r] = {"detected": rate(sum(v is not None for v in d), n),
                  "paired_null": rate(sum(v is not None for v in dn), n),
                  f"within_{within}_days": rate(sum(v is not None and v <= within for v in d), n),
                  "time_to_detect": times_summary(d, horizon, rng, n_boot)}
    for r in ["M1", "M2"]:
        loc = [x[f"loc_{r}"] for x in recs if x[f"loc_{r}"] is not None]
        out[f"localisation_{r}"] = rate(sum(loc), len(loc))
        oc = sum(x["other_meter_checks"] for x in recs)
        out[f"spillover_{r}"] = {"injected": rate(sum(x[f"other_{r}"] for x in recs), oc),
                                 "paired_null": rate(sum(x[f"other_{r}_null"] for x in recs), oc)}
    out["meter_week_alarms_by_route_class"] = {c: int(sum(x[f"alarm_weeks_{c}"] for x in recs)) for c in AUTHORITY}
    out["meter_weeks_R1_and_R2"] = int(sum(x["weeks_R1_and_R2"] for x in recs))
    out["corrupted_meter_weeks"] = int(sum(x["checks"] for x in recs))
    if tercile is not None:
        out["by_energy_tercile"] = {}
        for k in range(3):
            sub = [x for x in recs if tercile[x["meter"]] == k]
            out["by_energy_tercile"][str(k)] = {r: rate(sum(x[f"days_{r}"] is not None for x in sub), len(sub))
                                                for r in ["M1", "M2", "D2", "union"]}
    return out


def setting_list(scfg):
    return [(c, v) for c in scfg["settings"] for v in scfg["settings"][c]]


def evaluate(E, T, x_rep_all, ids, mcfg, scfg, role, ep_seed, th=None, quant=0.001, episodes=None):
    """Calibration, (dev only) selection, E1 and E2-E5 on one fault-free year and injected episodes."""
    ff = fault_free_state(E, T, ids, mcfg, scfg, role, th)
    res = {"thresholds": ff["th"], "weeks": ff["W"], "meters": len(ids),
           "E1_false_alarms": false_alarms(ff, ff["fa_weeks"], ids, mcfg)}
    if role == "dev":
        res["E1_on_selection_weeks"] = false_alarms(ff, ff["val_weeks"], ids, mcfg)
    mean_e = ff["X"].mean(0)
    tercile = np.searchsorted(np.quantile(mean_e, [1 / 3, 2 / 3]), mean_e, side="right")
    n_ep = episodes or scfg["episodes_per_setting"]
    rng_b = np.random.default_rng(scfg["seeds"]["bootstrap"])
    rows, out = [], {}
    for si, (cls, val) in enumerate(setting_list(scfg)):
        hz = scfg["horizon_days"][cls]
        last = 7 * ff["W"] - hz
        recs = []
        for e in range(n_ep):
            rng = np.random.default_rng([ep_seed, si, e])
            m, d0 = int(rng.integers(len(ids))), int(rng.integers(scfg["onset_min_day"], last + 1))
            r = episode(ff, E, T, x_rep_all[:, m], m, d0, cls, val, hz, mcfg, quant)
            recs.append(r)
            rows.append({"class": cls, "value": val, **r})
        key = f"{cls}_{val}"
        out[key] = summarise(recs, hz, scfg["within_days_h12a"], rng_b, scfg["bootstrap_resamples"],
                             tercile if (cls == "scale" or (cls == "drift" and abs(val) == 0.02)) else None)
        print(role, key, {r: out[key][r]["detected"]["rate"] for r in ["M1", "M2", "R1", "R2", "union"]}, flush=True)
    res["E2_E5_by_setting"] = out
    res["hypotheses"] = hypotheses(res, scfg, role)
    return res, pd.DataFrame(rows)


def hypotheses(res, scfg, role):
    fa = res["E1_false_alarms"]["fa_condition"]
    s = res["E2_E5_by_setting"]
    w = scfg["within_days_h12a"]
    a = s["scale_0.5"]["M1"][f"within_{w}_days"]["rate"]
    out = {"H12a": {"M1_within_14_days": a, "fa_condition_M1": fa["M1"],
                    "supported": bool(fa["M1"] and a is not None and a >= 0.5)}}
    for v in (0.02, -0.02):
        t = s[f"drift_{v}"]["M2"]["time_to_detect"]
        med = t["median_days"]
        out[f"H12b_drift_{v}"] = {"M2_median_days": med, "M1_median_days": s[f"drift_{v}"]["M1"]["time_to_detect"]["median_days"],
                                  "fa_condition_M2": fa["M2"],
                                  "supported": bool(fa["M2"] and med is not None and med <= scfg["h12b_max_days"])}
    if role == "variant":
        out["H12c"] = {"fa_condition_M1": fa["M1"], "fa_condition_M2": fa["M2"],
                       "supported": bool(fa["M1"] and fa["M2"])}
    return out


# ---------------------------------------------------------------- simulator side and subcommands

def grid_cfg(grid, seed, inject_specs=None):
    from shahid import scenario
    cfg = scenario.merge(scenario.load_cfg("configs/baseline.yaml"), {"world": {"grid": grid}, "seed": seed})
    if inject_specs:
        cfg["inject"] = inject_specs
    return cfg


def world_file(cfg):
    from shahid.stamp import config_hash
    from shahid.world import CACHE
    w = cfg["world"]
    key = {k: w.get(k) for k in ["grid", "start_day", "days", "diversity", "pv_scale", "seed"]}
    return CACHE / f"truth_{config_hash(key)}.npz"


def world_record(cfg, existed):
    p = world_file(cfg)
    h = hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None
    return {"file": p.as_posix(), "sha256_16": h, "existed_before_run": existed,
            "note": "content-addressed world cache, present before the run: copied from another worktree "
                    "(protocol 12 addendum A) or built by the `worlds` subcommand"}


def need_world(cfg):
    p = world_file(cfg)
    if not p.exists():
        sys.exit(f"world cache {p} is missing: run `python -m shahid.p12_meter_health worlds` "
                 f"(heavy) or copy the hash-named file (protocol 12 addendum A)")
    return True


def simulate_arrays(cfg):
    """Simulator side: fault-free observed arrays plus every meter's pre-delivery reported series."""
    from shahid import inject, scenario
    sim = scenario.simulate(cfg)
    ids, E, T = monitor_arrays({"readings": sim["observed"]["meter_readings"],
                                "trafo": sim["observed"]["transformer"], "meters": sim["context"]["meters"]})
    return ids, E, T, inject.reported_matrix(sim, cfg)


def run_role(role):
    from shahid.stamp import stamp, write_json
    mcfg, scfg = load_yaml("configs/p12_monitor.yaml"), load_yaml("configs/p12_study.yaml")
    grid = scfg["grids"][role]
    obs, eps = scfg["seeds"][f"{role}_obs"], scfg["seeds"][f"{role}_episodes"]
    th = None
    if role == "variant":
        p = OUT / "dev.json"
        if not p.exists():
            sys.exit("results/p12/dev.json is missing: the variant runs only after the development result is committed")
        th = json.load(open(p))["thresholds"]
    cfg = grid_cfg(grid, obs)
    existed = need_world(cfg)
    t = time.perf_counter()
    ids, E, T, X_rep = simulate_arrays(cfg)
    res, rows = evaluate(E, T, X_rep, ids, mcfg, scfg, role, eps, th, cfg["meter"]["quant_kwh"])
    OUT.mkdir(parents=True, exist_ok=True)
    ep_path = OUT / f"{role}_episodes.parquet"
    rows.to_parquet(ep_path, index=False)
    label = ("development" if role == "dev" else
             "partly new: scenario-1 variant of an examined grid (urban6), run once; not confirmatory, "
             "not an untouched grid")
    res = {"status": "SIMULATED", "label": label, "protocol": PROTOCOL, "grid": grid, "observation_seed": obs,
           "episode_seed": eps, "world": world_record(cfg, existed),
           "thresholds_source": "selected here on fault-free validation weeks" if role == "dev" else "results/p12/dev.json (unchanged)",
           **res, "episodes_file": ep_path.as_posix(),
           "episodes_sha256_16": hashlib.sha256(ep_path.read_bytes()).hexdigest()[:16],
           "wall_seconds": round(time.perf_counter() - t, 1),
           "stamp": stamp({"monitor": mcfg, "study": scfg, "role": role}, f"python -m shahid.p12_meter_health {role}")}
    write_json(OUT / f"{role}.json", res)
    print(json.dumps(res["hypotheses"]), flush=True)


def run_e6():
    from shahid import detect, scenario
    from shahid.cp5_compare import inputs_of
    from shahid.stamp import stamp, write_json
    scfg = load_yaml("configs/p12_study.yaml")
    e6, grid, obs = scfg["e6"], scfg["grids"]["dev"], scfg["seeds"]["dev_obs"]
    params = json.load(open("results/detector_params.json"))
    p = {**params["fitted"], **params["thresholds"]["bayes"]}
    base = grid_cfg(grid, obs)
    existed = need_world(base)
    t = time.perf_counter()

    def false_outages(cfg):
        sim = scenario.simulate(cfg)
        v = detect.detect(inputs_of(sim), p, "bayes")
        n, days = len(sim["context"]["meters"]), len(sim["observed"]["transformer"]) / DAY
        k = int((v.verdict == "OUTAGE").sum()) if len(v) else 0
        return {"false_outage_verdicts": k, "per_transformer_year": k * 365 / days,
                "per_meter_day": k / (n * days), "groups_scored": int(len(v))}, n

    ref, n = false_outages(base)
    meters = np.random.default_rng(scfg["seeds"]["e6_placement"]).choice(n, e6["placements"], replace=False)
    rows = []
    for m in meters:
        spec = [{"class": "scale", "meter": int(m), "value": e6["f"], "start_step": e6["start_day"] * DAY}]
        r, _ = false_outages(grid_cfg(grid, obs, spec))
        rows.append({"meter": int(m), **r})
        print("e6 meter", int(m), r, flush=True)
    res = {"status": "SIMULATED", "label": "development", "protocol": PROTOCOL, "grid": grid,
           "observation_seed": obs, "placement_seed": scfg["seeds"]["e6_placement"], "world": world_record(base, existed),
           "detector": "frozen version 1 (shahid/detect.py, results/detector_params.json, bayes), unchanged",
           "limit_per_meter_day": e6["fault_free_limit_per_meter_day"], "no_tamper": ref, "one_tampered_meter": rows,
           "wall_seconds": round(time.perf_counter() - t, 1),
           "stamp": stamp({"study": scfg}, "python -m shahid.p12_meter_health e6")}
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "e6.json", res)


def run_worlds():
    from shahid.world import build_world
    scfg = load_yaml("configs/p12_study.yaml")
    for role in ("dev", "variant"):
        cfg = grid_cfg(scfg["grids"][role], scfg["seeds"][f"{role}_obs"])
        p = world_file(cfg)
        print(role, p, "present" if p.exists() else "building (heavy)", flush=True)
        build_world(cfg["world"])


def assemble():
    """Fast and deterministic: what exists under results/p12, what was not run, and the fixed design."""
    from shahid.stamp import stamp, write_json
    mcfg, scfg = load_yaml("configs/p12_monitor.yaml"), load_yaml("configs/p12_study.yaml")
    from shahid.inject import LABELS, PERSISTENT
    classes = [{"class": c, "label": LABELS[c], "settings": scfg["settings"][c],
                "horizon_days": scfg["horizon_days"][c], "persistent": c in PERSISTENT,
                "layer": "observation (one meter's reported energy; truth and delivery unchanged)"}
               for c in scfg["settings"]]
    parts = {}
    for name in ("dev", "variant", "e6"):
        p = OUT / f"{name}.json"
        if not p.exists():
            parts[name] = {"status": "NOT RUN"}
            continue
        d = json.load(open(p))
        keep = ["label", "grid", "thresholds", "E1_false_alarms", "hypotheses", "world"] if name != "e6" else \
            ["label", "grid", "limit_per_meter_day", "no_tamper", "one_tampered_meter", "world"]
        # hash with LF line endings: git checks result JSON out as LF, Windows writes it as CRLF
        lf = p.read_bytes().replace(b"\r\n", b"\n")
        parts[name] = {"status": "RUN", "file": p.as_posix(), "sha256_16": hashlib.sha256(lf).hexdigest()[:16],
                       **{k: d[k] for k in keep if k in d}}
        if name != "e6":
            parts[name]["detection_by_setting"] = {
                k: {r: v[r]["detected"]["rate"] for r in ["M1", "M2", "R1", "R2", "D2", "union"]} |
                   {"paired_null_union": v["union"]["paired_null"]["rate"],
                    "median_days_union": v["union"]["time_to_detect"]["median_days"]}
                for k, v in d["E2_E5_by_setting"].items()}
    res = {"status": "SIMULATED", "protocol": PROTOCOL,
           "note": "R1 and R2 rates are properties of the simulator, not results; only M1 and M2 rates are claims",
           "injection_classes": classes, "routing": mcfg["routing"], "allowed_automatic": mcfg["allowed_automatic"],
           **parts, "stamp": stamp({"monitor": mcfg, "study": scfg}, "python -m shahid.p12_meter_health")}
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "meter_health.json", res)
    print("wrote", OUT / "meter_health.json", {k: parts[k]["status"] for k in parts})


def main(argv):
    sub = argv[0] if argv else None
    if sub is None:
        assemble()
    elif sub == "worlds":
        run_worlds()
    elif sub in ("dev", "variant"):
        run_role(sub)
    elif sub == "e6":
        run_e6()
    else:
        sys.exit(f"unknown subcommand {sub}")


if __name__ == "__main__":
    main(sys.argv[1:])
