"""Tooling: replay one simulated day through the real, frozen pipeline for the operator UI preview.

Run: python -m shahid.demo_day [scenario ...]   (default: every scenario in configs/demo_scenarios.yaml)

scenario -> observe -> detect (frozen bayes parameters, results/detector_params.json) -> explain.
Only the observed and context tables reach the detector (cp5_compare.inputs_of). Writes, per scenario:
  results/demo/<scenario>.json        stamped: per-interval trace (balance, gap, reporting counts as
                                      known at that replay time), arrival and voltage per meter,
                                      every silent group with its evidence and posterior at each
                                      lead, expected energy per interval, verdict, explanation, policy v1.2
                                      route (explain.DEMO_PROFILE), the split note (shahid.split, protocol 16,
                                      development-only; not logged); arrival and delivered energy per meter
  results/demo/<scenario>_log.jsonl   hash-chained decision log, same format as shahid.explain.demo: one entry
                                      per silent group, then one kind "recheck" entry per re-check that closed
                                      or escalated by the end of the replayed day, then one kind "meter_health"
                                      entry per finding of the weekly meter-health review (T28); a runtime hook
                                      (shahid.runtime_hooks) may chain flags of its own kinds after those
Simulation outcomes for the evaluation view are written separately by shahid.demo_eval.
SIMULATED. Not real-time: the day is computed offline and replayed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from shahid import detect, explain, p12_meter_health, policy, runtime_hooks, scenario, split, witness
from shahid.cp5_compare import inputs_of
from shahid.stamp import git_commit, stamp, write_json
from shahid.world import grid_meta

CFG = "configs/demo_scenarios.yaml"
MONITOR = "configs/p12_monitor.yaml"
OUT = Path("results/demo")


def scenario_cfg(name, path=CFG, extra_events=()):
    """Scenario config: defaults + demo world + events placed on the last (replayed) day.
    extra_events: more events in the scenario's own form (hour on the replayed day), appended after its events
    (shahid.live: events injected from the console)."""
    d = yaml.safe_load(open(path, encoding="utf8"))
    s = d["scenarios"][name]
    world = {**d["world"], **s.get("world", {})}
    day0 = (world["days"] - 1) * 96
    events = []
    for ev in [*s["events"], *extra_events]:
        e = {k: v for k, v in ev.items() if k != "hour"}
        e["start_step"] = day0 + round(ev["hour"] * 4)  # hours on the 15-minute grid (6.25 = 06:15)
        events.append(e)
    over = {"world": world, "seed": d["seed"], "events": events}
    at = lambda spec: {**{k: v for k, v in spec.items() if k != "hour"}, "start_step": day0 + round(spec["hour"] * 4)}
    if s.get("inject"):  # meter faults (protocol 12 injectors); hour counts from the start of the replayed day, may be negative
        over["inject"] = [at(x) for x in s["inject"]]
    if s.get("witness_fault"):  # faulty transformer meter, observed series only (T29); a list, applied in order
        over["witness_fault"] = [at(x) for x in s["witness_fault"]]
    if s.get("runtime"):  # runtime-hook config (shahid.runtime_hooks), read by hooks only, never by the detector
        over["runtime"] = s["runtime"]
    cfg = scenario.merge(yaml.safe_load(open("configs/defaults.yaml", encoding="utf8")), over)
    return cfg, s["description"], day0


def frozen_params():
    fp = json.load(open("results/detector_params.json", encoding="utf8"))
    return {**fp["fitted"], **fp["thresholds"]["bayes"]}


EXPECTED_SPAN = 16  # intervals of expected energy stored per group (ponytail: covers the decision window + 2.5 h)


def expected_series(E, A, T, t0, group, p):
    """Expected energy of the group per interval from onset (comms-failure hypothesis), as the detector's
    own window evidence differenced over growing windows: M(t0..t) - M(t0..t-1), each as known at t+1."""
    M = [detect.evidence(E, A, T, t0, group, tau, p)["M"] for tau in range(t0 + 1, min(t0 + EXPECTED_SPAN, len(T)) + 1)]
    return [M[0]] + [b - a for a, b in zip(M, M[1:])]


def cursor_stats(A, T, E, day0):
    """Per replay time c (end of interval c): what is known from arrivals A <= c.
    reporting: meters whose reading of interval c-1 has arrived; late: readings of the day that arrived
    after their usual delivery; outstanding: readings of the day not yet arrived (lost or still stored)."""
    out = []
    for c in range(day0, len(T)):
        rows = slice(day0, c)
        late = ((A[rows] > np.arange(day0, c)[:, None] + 1) & (A[rows] <= c)).sum() if c > day0 else 0
        out.append({"n_reporting": int((A[c - 1] <= c).sum()), "n_late": int(late),
                    "n_outstanding": int((A[rows] > c).sum()) if c > day0 else 0})
    return out


END = 95  # last replay cursor of the console (ui.state.INTERVALS - 1): the re-check outcomes are taken there


def delivered_readings(doc, meters, onset_i, W):
    """Readings of `meters` in the re-check window (intervals onset_i .. onset_i + W - 1) as the replay delivered
    them (arrival >= 0), in the columns policy.backlog reads. The console and the logged outcomes both call this.
    shortcut: only the replayed day is stored, so a window running past its end is clipped there; the re-check
    windows of the demo scenarios close inside the day, upgrade if a scenario places an onset after 16:00."""
    day0 = pd.Timestamp(doc["trace"][0]["interval_start"])
    ids, rows = doc["meter_id"], []
    for m in meters:
        j = ids.index(m)
        for t in range(onset_i, min(onset_i + W, len(doc["arrival"]))):
            a = doc["arrival"][t][j]
            if a >= 0:
                rows.append({"meter_id": m, "interval_start": day0 + pd.Timedelta(minutes=15 * t),
                             "energy_kwh": doc["energy"][t][j], "arrival_ts": day0 + pd.Timedelta(minutes=15 * a)})
    return pd.DataFrame(rows, columns=["meter_id", "interval_start", "energy_kwh", "arrival_ts"])


def recheck_outcomes(doc, cfg):
    """{group index: policy.recheck result} for every group whose route has a re-check that is closed or escalated
    at the console's last cursor; the same calls as ui.state.case (policy.backlog, then policy.recheck)."""
    day0 = pd.Timestamp(doc["trace"][0]["interval_start"])
    now, out = day0 + pd.Timedelta(minutes=15 * END), {}
    for i, g in enumerate(doc["groups"]):
        route = g["escalation"]
        rc = route["recheck"]
        if rc is None:
            continue
        onset_i = int((pd.Timestamp(g["onset"]) - day0) / pd.Timedelta(minutes=15))
        b = policy.backlog(delivered_readings(doc, rc["meters"], onset_i, cfg["recheck"]["after_intervals"]),
                           rc["meters"], rc["onset"], now, cfg)
        r = policy.recheck(route, b, now, cfg)
        if r["state"] != "pending":
            out[i] = r
    return out


def meter_health(E, ids, day0):
    """Weekly meter-health review of the replay (protocol 12 rules R1 and R2, shahid.p12_meter_health.replay_findings).
    DESIGN CHOICE (A-MH-REVIEW): the review of the previous week, available from 00:00 of the replayed day (at_interval 0):
    it reads the 7 full days before the replayed day (rows day0 - 7*96 .. day0), so its findings are known before any group
    of the day forms and a static route is correct. They are stored here and chained in the log as kind "meter_health".
    shortcut: M1 and M2 need per-meter training weeks the 15-day demo world cannot hold (see replay_findings); on a
    longer world they run at replay time as a flag only (shahid/hooks/t44_drift.py, T44), never as a finding."""
    mcfg = yaml.safe_load(open(MONITOR, encoding="utf8"))
    fs = p12_meter_health.replay_findings(E[:day0], ids, mcfg, day0 // 96 // 7 - 1)
    for f in fs:
        f["thr"] = None if np.isnan(f["thr"]) else f["thr"]
    return {"at_interval": 0, "week": day0 // 96 // 7 - 1, "days": 7, "rules": ["R1", "R2"], "findings": fs}


def stamp_cfg(cfg, runtime):
    """The configuration a day is stamped with: the runtime the hooks ran with (runtime_hooks.context lets an
    argument override cfg["runtime"]), so the day is rebuildable from its stamp; without one, cfg unchanged."""
    if runtime:
        return {**cfg, "runtime": runtime}
    return {**cfg, "runtime": None} if cfg.get("runtime") else cfg  # an empty argument switched cfg's off


def integrity_marked(findings):
    """Meters with an H5 finding (R1_REPLAY): they mark every silent group that contains them."""
    return {f["meter"] for f in findings if f["route"]["class"] == "H5"}


def mark_integrity(rec, marked, meters):
    """Policy record with integrity_violation set when the group contains a marked meter, so policy.route gives
    A1-integrity (a person only, I5). One rule for the logged route (replay) and the console route (ui.state)."""
    return {**rec, "integrity_violation": True} if marked & set(meters) else rec


def health_entry(f, at):
    """The chained log entry of one meter-health finding (record of p12_meter_health.week_findings)."""
    return {"kind": "meter_health", "meter": f["meter"], "week": f["week"], "rule": f["rule"], "finding": f["kind"],
            "class": f["route"]["class"], "at": at, "route": f["route"], "explanation": f["explanation"]}


def replay(inputs, params, day0, version="bayes", ctx=None):
    """Evidence, verdict, explanation and escalation for every silent group with onset on or after
    row day0, plus the per-interval trace. inputs: observed + context tables only. ctx: runtime-hook context
    (shahid.runtime_hooks.context); without hooks or a trigger nothing changes."""
    p = {**detect.DEFAULTS, **params}
    index, meters, E, A, T = detect.arrays(inputs)
    mh = meter_health(E, meters, day0)
    marked = integrity_marked(mh["findings"])
    flags = runtime_hooks.day_flags(E, A, T, meters, inputs, day0, ctx)
    table = [g for g in detect.evidence_table(inputs, p) if g["t0"] >= day0]
    verdicts = detect.decide_table(table, "bayes", p)
    prior = np.log(p["prior_comms"] / (1 - p["prior_comms"]))
    w = np.arange(day0, len(T))  # replayed rows; the witness check reads these series, the same ones the trace stores
    ontime = np.where(A[w] <= w[:, None] + 1, E[w], np.nan)  # readings arrived by the end of the next interval
    reporting = np.nansum(ontime, 1)
    pcfg = policy.load_config(profile=explain.DEMO_PROFILE)
    wcfg = pcfg["witness"]
    sctx = split.context(inputs, meters)  # F1 SPLIT (protocol 16): blocks from the context tables only
    groups, log = [], []
    for g, (_, row) in zip(table, verdicts.iterrows()):
        leads = []
        for L, ev in enumerate(g["evs"]):
            verdict, post, _ = detect.score(ev, "bayes", p)
            llr = float(np.log(post / (1 - post)) - prior) if post is not None and 0 < post < 1 else None
            leads.append({"lead": L, "R": ev["R"], "M": ev["M"], "sd_O": ev["sd_O"], "sd_C": ev["sd_C"],
                          "posterior_comms": post, "llr": llr, "verdict": verdict})
        rec = mark_integrity(explain.routed_record(row, version), marked, g["meters"])
        # witness check (protocol 11 addendum F, T29): before the route, on series that run through the decision row
        rec["witness"] = witness.check(T[w], reporting, row["gap0"], p["gap_sd"], g["t0"] - day0, int(row.latency_intervals), wcfg)
        rec = runtime_hooks.record(rec, g, ctx)
        rule = runtime_hooks.reroute(rec, explain.policy_route(rec))  # policy v1.2 under the console profile, not the version 1 table
        text = runtime_hooks.explain(rec, rule, explain.explain_policy(rec, rule))
        log.append((rec, text, rule))
        idx = [meters.index(m) for m in g["meters"]]
        L = int(row.latency_intervals) - p["K"]  # F1 SPLIT (protocol 16, development-only): a note at the decided lead,
        note = split.note(E, A, T, g["t0"], idx, L, g["evs"][L], sctx, p, pcfg["guard"]["k"])  # not a route, never logged
        groups.append({"onset": str(g["onset"]), "t0": int(g["t0"]), "n_meters": g["n_meters"],
                       "expected_kwh": expected_series(E, A, T, g["t0"], idx, p),
                       "meters": g["meters"], "leads": leads, "decided_lead": int(row.latency_intervals) - p["K"],
                       "verdict": row.verdict, "posterior_comms": row.p_comms, "gap0": float(row["gap0"]), "record": rec,
                       "explanation": text, "escalation": rule, "split": note})
    trace = [{"interval_start": str(index[t]), "transformer_kwh": float(T[t]),
              "reporting_meters_kwh": float(reporting[i]), "meters_reporting": int(np.isfinite(ontime[i]).sum()),
              "gap_kwh": float(T[t] - reporting[i]), **s}
             for i, (t, s) in enumerate(zip(w, cursor_stats(A, T, E, day0)))]
    # gap baseline as the detector forms it: median gap of fully reported intervals of the previous day
    prev = np.arange(day0 - 96, day0)
    full = (A[prev] <= day0).all(1)  # fully known by the start of the replayed day
    gap0 = float(np.median(T[prev][full] - E[prev][full].sum(1))) if full.any() else None
    rel = np.where(np.isfinite(A[w]), A[w] - day0, -1).astype(int)  # arrival interval within the day, -1 never
    V = inputs["readings"].pivot_table(index="interval_start", columns="meter_id", values="voltage_v")
    V = V.reindex(index=index[w], columns=meters)
    res = {"trace": trace, "groups": groups, "n_meters": len(meters),
            "gap_baseline_kwh": gap0, "gap_sd_kwh": float(p["gap_sd"]),
            "arrival": rel.tolist(),
            "energy": [[round(float(x), 4) if a >= 0 else None for x, a in zip(er, ar)]  # delivered E, None if never
                       for er, ar in zip(E[w], rel)],
            "voltage_v": [[None if np.isnan(x) else round(float(x), 1) for x in r] for r in V.to_numpy()],
            "prev_day_kwh": np.round(np.nansum(E[day0 - 96:day0], 0), 3).tolist(),
            "meter_health": mh}
    if flags:
        res["runtime_flags"] = flags
    return res, log


def finite(o):
    """The stored replay with every non-finite number as null: a transformer meter that stops leaves NaN rows (T29)."""
    if isinstance(o, dict):
        return {k: finite(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [finite(v) for v in o]
    return None if isinstance(o, float) and not np.isfinite(o) else o


def run(name):
    cfg, desc, day0 = scenario_cfg(name)
    write_day(name, cfg, desc, day0, OUT, f"python -m shahid.demo_day {name}")


def write_day(name, cfg, desc, day0, out, command, extra=None, outbox=None, runtime=None):
    """Simulate one scenario config, replay it and write <out>/<name>.json and <out>/<name>_log.jsonl.
    extra: more top-level keys of the stored replay (shahid.live: the injection as the presenter entered it; the
    detector never sees it). outbox, runtime: the runtime-hook trigger (shahid.runtime_hooks.context; defaults:
    env SHAHID_OUTBOX, cfg["runtime"]). Returns the path of the stored replay."""
    out = Path(out)
    ctx = runtime_hooks.context(cfg, day0, out, outbox, runtime)
    sim = scenario.simulate(cfg)
    inputs = inputs_of(sim)  # the detector sees observed + context only
    res, log = replay(inputs, frozen_params(), day0, f"bayes@{git_commit()}", ctx=ctx)
    topo = grid_meta(cfg["world"]["grid"])  # network topology (feeder membership), as an operator holds it
    feeder = [-1] * topo["n_meters"]
    for k, f in enumerate(topo["feeders"]):
        for m in topo["zones"][f]:
            feeder[m] = k
    out.mkdir(parents=True, exist_ok=True)
    meta = {"scenario": name, "description": desc, "grid": cfg["world"]["grid"],
            "pv_kw": inputs["meters"].pv_kw.round(3).tolist(),
            "concentrator_id": inputs["meters"].concentrator_id.tolist(), "feeder": feeder,
            "meter_id": inputs["meters"].meter_id.tolist(),
            "zones": inputs["zones"].groupby("zone_id").meter_id.apply(list).to_dict()}
    write_json(out / f"{name}.json", {"stamp": stamp(stamp_cfg(cfg, ctx["runtime"]), command),
                                      "note": "SIMULATED replay; frozen detector; not real-time",
                                      **finite({**meta, **res, **(extra or {})})})
    lp = out / f"{name}_log.jsonl"
    lp.unlink(missing_ok=True)
    at = str(pd.Timestamp(res["trace"][0]["interval_start"]) + pd.Timedelta(minutes=15 * res["meter_health"]["at_interval"]))
    for f in res["meter_health"]["findings"]:  # first: known before any group forms; never an outbox write or a route change
        explain.append_entry(lp, health_entry(f, at))
    for fl in res.get("runtime_flags", []):  # runtime-hook flags, each of its hook's own kind: a flag, never a verdict
        explain.append_entry(lp, fl)
    for rec, text, rule in log:
        h = explain.append_log(lp, rec, text, rule)
        runtime_hooks.sink("verdict", rec, rule, text, h, ctx)
    doc = json.loads((out / f"{name}.json").read_text(encoding="utf8"))
    for i, r in recheck_outcomes(doc, policy.load_config(profile=explain.DEMO_PROFILE)).items():
        g = doc["groups"][i]
        text = explain.explain_recheck(g["record"], r)
        e = explain.append_entry(lp, {"kind": "recheck", "group": i, "onset": g["onset"], "state": r["state"],
                                      "rule": r["rule"], "at": r["at"], "result": r, "explanation": text})
        runtime_hooks.sink("recheck", g["record"], r, text, e["hash"], ctx)
    mh = doc["meter_health"]
    print(name, "groups:", len(res["groups"]), "meter-health findings:", len(mh["findings"]), "log valid:", explain.verify_log(lp), flush=True)
    return out / f"{name}.json"


def main(names):
    names = names or list(yaml.safe_load(open(CFG, encoding="utf8"))["scenarios"])
    for n in names:
        run(n)


if __name__ == "__main__":
    main(sys.argv[1:])
