"""Run SHAHID on your own files: the frozen pipeline behind the integration guard, one day at a time.

Run: python -m shahid.run <input_dir> --out <out_dir> [--day YYYY-MM-DD ...] [--outbox <dir>] [--max-drop-share 0.01]
     python -m shahid.run dataset/episodes_semiurb5_seed101 --day 2016-03-15 --out results/local/run   # an example

Input: the folder layout of docs/INTEGRATION.md and docs/data_contract.md, each table as .parquet or .csv:
  observed/meter_readings   meter_id, interval_start, energy_kwh, arrival_ts (voltage_v optional)
  observed/transformer      interval_start, energy_kwh (one row per 15-minute interval)
  context/meters            meter_id, concentrator_id, pv_kw
  context/zones             zone_id, meter_id
Output, per day, in <out_dir>/<day>/: verdicts.json (each silent group with onset that day: verdict, evidence
strength, record, route, template explanation), log.jsonl and its anchor (hash-chained decision log, verified after
writing), guard.json (what the guard dropped and why). With --outbox, one JSON ticket per routed item
(schemas/ticket.schema.json), written exactly as the replay's outbox hook writes them (shahid/hooks/t42_outbox.py).

The guard (docs/INTEGRATION.md, "Guard before detect.arrays"; LIMITATIONS item 36, CR-01). The frozen detector
(shahid/detect.py, I1) files an unknown meter or timestamp into the last row or column without an error, so it must
never see one. Before any scoring this module:
  1. stops on a missing column, an unreadable value, or a transformer series that is not one strictly increasing
     row per 15 minutes (the detector reads positions as time);
  2. drops, and reports, every reading whose meter_id is not in the meter context, whose interval_start is not in
     the transformer series, whose energy is not a finite number, whose arrival is missing or precedes its interval start, or that
     repeats a (meter_id, interval_start) pair (the earliest arrival is kept);
  3. stops, scoring nothing, when the dropped share of the day's window exceeds --max-drop-share: a mapping error,
     not noise (DESIGN CHOICE A-RUN-GUARD: 1 %; the threshold is the integrator's to set).

The pipeline itself is not re-implemented: each day is cut to the shape of the committed replay days (15 days of
history, the day, and the 6 intervals after it when they exist, so a silence that starts late is still decided) and
passed to shahid.demo_day.replay, the function that wrote results/demo/ (frozen detector v1, witness check, policy
v1.2 under the console profile, template explanations). The weekly meter-health review runs as in the replay.

Origin: ORIGINAL. Status: IMPLEMENTED; tested on SIMULATED data only (tests/test_run.py: identical verdicts to the
frozen detector on the committed dataset, and every guard case). No utility feed has been run through it; it
reports no rate and adds no ledger row. The AI never dispatches (I5): no ticket kind sends a crew. No LLM text (I6).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from shahid import demo_day, detect, explain, outbox
from shahid.stamp import git_commit, stamp, write_json

STEP = detect.STEP
PER_DAY = 96
HISTORY_DAYS = 15        # detector history (14 days) + the gap baseline day, as in every committed replay day
TAIL = 6                 # K + L_max intervals after the day: a silence starting by 23:45 can still be decided
MAX_DROP_SHARE = 0.01    # DESIGN CHOICE (A-RUN-GUARD), see the module docstring
TABLES = {"readings": ("observed", "meter_readings", ["meter_id", "interval_start", "energy_kwh", "arrival_ts"]),
          "trafo": ("observed", "transformer", ["interval_start", "energy_kwh"]),
          "meters": ("context", "meters", ["meter_id", "concentrator_id", "pv_kw"]),
          "zones": ("context", "zones", ["zone_id", "meter_id"])}
TIMES = {"readings": ["interval_start", "arrival_ts"], "trafo": ["interval_start"]}


class GuardStop(Exception):
    """The input cannot be scored safely; nothing is written."""


def read_table(root, key):
    area, name, cols = TABLES[key]
    for ext in (".parquet", ".csv"):
        p = Path(root) / area / (name + ext)
        if p.exists():
            df = pd.read_parquet(p) if ext == ".parquet" else pd.read_csv(p, dtype={"meter_id": str})
            break
    else:
        raise GuardStop(f"missing input table {area}/{name}.parquet or .csv")
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise GuardStop(f"{area}/{name}: missing column(s) {', '.join(missing)}")
    for c in TIMES.get(key, []):
        try:
            df[c] = pd.to_datetime(df[c])
        except (ValueError, TypeError) as e:
            raise GuardStop(f"{area}/{name}: column {c} is not a timestamp ({e})") from None
        if getattr(df[c].dt, "tz", None) is not None:
            raise GuardStop(f"{area}/{name}: column {c} carries a timezone; the contract is timezone-naive local time")
    if "meter_id" in df.columns:
        df["meter_id"] = df["meter_id"].astype(str)
    return df


def load(root):
    """The four input tables, read and type-checked (guard step 1 for columns and types)."""
    t = {k: read_table(root, k) for k in TABLES}
    if "voltage_v" not in t["readings"].columns:  # optional in the contract; the replay stores it when present
        t["readings"]["voltage_v"] = np.nan
    m = t["meters"]
    if m.meter_id.duplicated().any():
        raise GuardStop("context/meters: a meter_id appears more than once")
    tr = t["trafo"].sort_values("interval_start").reset_index(drop=True)
    if tr.interval_start.duplicated().any():
        raise GuardStop("observed/transformer: an interval appears more than once")
    steps = tr.interval_start.diff().dropna()
    if len(tr) < 2 or (steps != STEP).any():
        raise GuardStop("observed/transformer: not one row per 15 minutes without gaps (a missing transformer reading "
                        "is a row with an empty energy_kwh, not a missing row)")
    t["trafo"] = tr
    return t


def window(t, day):
    """The rows the replay of one day reads: HISTORY_DAYS before it, the day, and up to TAIL rows after it."""
    idx = pd.DatetimeIndex(t["trafo"].interval_start)
    start = pd.Timestamp(day)
    if start.normalize() != start:
        raise GuardStop(f"--day {day}: give a date (YYYY-MM-DD)")
    i0 = idx.get_indexer([start])[0]
    if i0 < 0 or i0 + PER_DAY > len(idx):
        raise GuardStop(f"day {start.date()}: the transformer series does not cover the whole day")
    if i0 < HISTORY_DAYS * PER_DAY:
        raise GuardStop(f"day {start.date()}: the detector needs {HISTORY_DAYS} days of history before the day; "
                        f"the transformer series starts {idx[0].date()}")
    lo, hi = i0 - HISTORY_DAYS * PER_DAY, min(len(idx), i0 + PER_DAY + TAIL)
    return idx[lo], idx[hi - 1], i0 - lo


def guard(t, first, last):
    """Guard steps 2 and 3 on the window [first, last]: the readings the detector may see, and the report."""
    r = t["readings"]
    r = r[(r.interval_start >= first) & (r.interval_start <= last)]
    series = pd.DatetimeIndex(t["trafo"].interval_start[(t["trafo"].interval_start >= first) & (t["trafo"].interval_start <= last)])
    known = set(t["meters"].meter_id)
    reasons = {
        "unknown_meter": ~r.meter_id.isin(known),
        "interval_not_in_transformer_series": ~r.interval_start.isin(series),
        "energy_not_a_finite_number": ~np.isfinite(pd.to_numeric(r.energy_kwh, errors="coerce")),
        "arrival_missing": r.arrival_ts.isna(),
        "arrival_before_interval_start": r.arrival_ts < r.interval_start,
    }
    bad = np.zeros(len(r), bool)
    report = {}
    for k, mask in reasons.items():
        mask = mask.to_numpy() & ~bad  # each dropped reading counted once, under its first reason
        report[k] = {"dropped": int(mask.sum()), "examples": r[mask].head(5).astype(str).to_dict("records")}
        bad |= mask
    kept = r[~bad].sort_values("arrival_ts", kind="stable")
    dup = kept.duplicated(["meter_id", "interval_start"], keep="first").to_numpy()
    report["repeated_reading"] = {"dropped": int(dup.sum()), "examples": kept[dup].head(5).astype(str).to_dict("records")}
    kept = kept[~dup].sort_values(["interval_start", "meter_id"], kind="stable").reset_index(drop=True)
    kept["energy_kwh"] = pd.to_numeric(kept.energy_kwh)
    n_drop = int(bad.sum() + dup.sum())
    z = t["zones"]
    zones = z[z.meter_id.isin(known)]
    report["zones_rows_with_unknown_meter"] = int(len(z) - len(zones))
    report.update({"readings_in_window": int(len(r)), "dropped": n_drop,
                   "dropped_share": round(n_drop / len(r), 6) if len(r) else 0.0})
    return kept, zones, report


def run_day(root, t, day, out, outbox_dir=None, max_drop=MAX_DROP_SHARE, command=None):
    first, last, day0 = window(t, day)
    readings, zones, report = guard(t, first, last)
    report["max_drop_share"] = max_drop
    if report["dropped_share"] > max_drop:
        raise GuardStop(f"day {pd.Timestamp(day).date()}: the guard dropped {report['dropped']} of "
                        f"{report['readings_in_window']} readings ({report['dropped_share']:.2%} > {max_drop:.2%}): "
                        f"a mapping error is likely, so nothing was scored. Details: " +
                        json.dumps({k: v["dropped"] for k, v in report.items() if isinstance(v, dict)}))
    tr = t["trafo"]
    inputs = {"readings": readings, "trafo": tr[(tr.interval_start >= first) & (tr.interval_start <= last)].reset_index(drop=True),
              "meters": t["meters"].reset_index(drop=True), "zones": zones.reset_index(drop=True)}
    res, log = demo_day.replay(inputs, demo_day.frozen_params(), day0, f"bayes@{git_commit()}")
    day_end = pd.Timestamp(day) + pd.Timedelta(days=1)
    keep = [i for i, g in enumerate(res["groups"]) if pd.Timestamp(g["onset"]) < day_end]  # onsets of the day only
    groups = [res["groups"][i] for i in keep]
    d = Path(out) / str(pd.Timestamp(day).date())
    d.mkdir(parents=True, exist_ok=True)
    cfg = {"input": Path(root).as_posix(), "day": str(pd.Timestamp(day).date()), "max_drop_share": max_drop,
           "profile": explain.DEMO_PROFILE}
    note = "frozen detector v1, policy v1.2 (console profile); a person decides every dispatch"
    write_json(d / "guard.json", {"stamp": stamp(cfg, command), "guard": report})
    write_json(d / "verdicts.json", {"stamp": stamp(cfg, command), "note": note,
                                     "groups": demo_day.finite([{k: g[k] for k in ("onset", "n_meters", "meters", "verdict",
                                                                                   "posterior_comms", "record", "escalation",
                                                                                   "explanation")} for g in groups]),
                                     "meter_health": res["meter_health"]})
    lp = d / "log.jsonl"
    lp.unlink(missing_ok=True)
    explain.anchor_path(lp).unlink(missing_ok=True)
    at = str(pd.Timestamp(day))
    for f in res["meter_health"]["findings"]:
        explain.append_entry(lp, demo_day.health_entry(f, at))
    tickets = 0
    for i in keep:
        rec, text, rule = log[i]
        h = explain.append_log(lp, rec, text, rule)
        if outbox_dir and not rule.get("verdict_withheld") and rule.get("handled_by") != "WATCH":  # as hooks/t42_outbox
            outbox.write_runtime(outbox_dir, outbox.runtime_ticket(rec, rule, text, h, "verdict"))
            tickets += 1
    ok, why, _ = explain.verify_log_ex(lp)
    if not ok:
        raise RuntimeError(f"the decision log failed its own check: {why}")
    return {"day": cfg["day"], "groups": groups, "tickets": tickets, "guard": report, "folder": d}


def summary(r):
    """One readable block per day, for the operator who ran the command."""
    g = r["guard"]
    lines = [f"{r['day']}: {len(r['groups'])} silent group(s); guard dropped {g['dropped']} of {g['readings_in_window']} "
             f"readings; log verified; {r['tickets']} ticket(s); files in {r['folder'].as_posix()}"]
    for x in r["groups"]:
        e = x["escalation"] or {}
        who = {"HUMAN": "a person decides", "AUTOMATED": "provisional, re-checked", "WATCH": "watched"}.get(e.get("handled_by"), "")
        p = x["posterior_comms"]
        lines.append(f"  {x['onset'][11:16]}  {x['n_meters']:>3} meter(s)  {x['verdict']:<13}  "
                     f"strength {explain.shown_p(p) if p is not None else '-':>6}  {e.get('rule', '')}: {who}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m shahid.run", description=__doc__.split("\n")[0])
    ap.add_argument("input", help="folder with observed/ and context/ tables (.parquet or .csv)")
    ap.add_argument("--out", required=True, help="output folder; one sub-folder per day")
    ap.add_argument("--day", action="append", help="YYYY-MM-DD; repeat for several days (default: the last complete day)")
    ap.add_argument("--outbox", help="folder for outbox tickets (schemas/ticket.schema.json)")
    ap.add_argument("--max-drop-share", type=float, default=MAX_DROP_SHARE)
    a = ap.parse_args(argv)
    command = "python -m shahid.run " + " ".join(argv if argv is not None else sys.argv[1:])
    try:
        t = load(a.input)
        days = a.day or [str(((t["trafo"].interval_start.iloc[-1] + STEP).normalize() - pd.Timedelta(days=1)).date())]
        for day in days:
            print(summary(run_day(a.input, t, day, a.out, a.outbox, a.max_drop_share, command)), flush=True)
    except GuardStop as e:
        print(f"STOPPED by the input guard: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
