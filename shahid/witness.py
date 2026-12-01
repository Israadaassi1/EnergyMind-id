"""Witness check (protocol 11 addendum F): is the transformer meter fit to serve as the witness of one silent group?

Origin: ORIGINAL. Status: IMPLEMENTED; DESIGN CHOICE, development-only, no measured detection rate (no fault is
injected into a witness anywhere). SIMULATED data only. Pure: numpy only, no I/O, never reads labels.

Inputs are the series a replay already holds (shahid/demo_day.py trace): transformer energy per interval T, the
on-time energy of the reporting meters S, the gap baseline gap0 (the detector's median of T minus all meters over
the previous day's fully reported intervals), the frozen gap_sd, the onset row t0 in those series and the decision
latency (K + L intervals, the record's `latency_intervals`). Thresholds: the `witness:` block of
configs/policy_v1_2.yaml (N = frozen_intervals, k, pre_intervals). First match wins:
  silent_with_meters  T finite at t0 - 1 and missing on every row of [t0, t0 + latency): one upstream item
  missing             a NaN or absent T row in [t0 - pre, t0 + latency), or gap0 not finite
  frozen              N equal consecutive T values in the window while S moves by more than k gap_sd
  implausible         gap0 < -k gap_sd: the witness reads less than all of its customers together
  ok
The on-time gap T - S is NOT tested: silent or late meters that export drop out of S, so a healthy witness reads
below its reporting meters (addendum F, item 2).
"""
import math

import numpy as np

STATUSES = ("ok", "missing", "frozen", "implausible", "silent_with_meters")


def check(transformer, reporting, gap0, gap_sd, onset, latency, cfg):
    """{"status", "reason", ...numbers the reason quotes} for one group. cfg: the `witness:` config block."""
    T = np.asarray(transformer, float)
    S = np.asarray(reporting, float)
    if T.shape != S.shape or T.ndim != 1:
        raise ValueError("transformer and reporting must be 1-D series of the same length")
    if not (gap_sd is not None and math.isfinite(gap_sd) and gap_sd > 0):
        raise ValueError(f"gap_sd = {gap_sd!r}")
    t0, lat = int(onset), int(latency)
    if lat <= 0 or t0 < 0:
        raise ValueError(f"onset = {onset!r}, latency = {latency!r}")
    N, k = int(cfg["frozen_intervals"]), float(cfg["k"])
    lo, hi = max(0, t0 - int(cfg["pre_intervals"])), t0 + lat
    win = np.full(hi - lo, np.nan)  # rows beyond the series count as absent
    have = T[lo:hi]
    win[:len(have)] = have
    post = win[t0 - lo:]
    if t0 >= 1 and t0 - 1 < len(T) and np.isfinite(T[t0 - 1]) and not np.isfinite(post).any():
        return {"status": "silent_with_meters", "reason": "the transformer meter went silent at the same onset"}
    if not np.isfinite(win).all():
        n = int((~np.isfinite(win)).sum())
        return {"status": "missing", "reason": f"{n} transformer readings missing in the window", "n_missing": n}
    if gap0 is None or not math.isfinite(gap0):
        return {"status": "missing", "reason": "no gap baseline for the transformer meter"}
    s = S[lo:hi]
    for a in range(len(win) - N + 1):  # shortcut: a freeze starting later than N rows before the decision is not seen
        run = win[a:a + N]
        if (run == run[0]).all():
            sr = s[a:a + N][np.isfinite(s[a:a + N])]
            moved = float(sr.max() - sr.min()) if len(sr) else 0.0
            if moved > k * gap_sd:
                return {"status": "frozen", "reason": f"the same reading for {N} intervals while its meters "
                        f"moved {round(moved, 2)} kWh", "run_intervals": N, "meters_moved_kwh": round(moved, 2)}
    # shortcut: a gain error above 1 looks like losses or unmetered load and passes; a gain below 1 passes when net
    # export dominates the baseline day; gap0 is a day median (no recency); upgrade with a per-meter balance
    if gap0 < -k * gap_sd:
        short = round(-float(gap0), 3)
        return {"status": "implausible", "reason": f"it reads {short} kWh less than all of its meters together",
                "shortfall_kwh": short}
    return {"status": "ok", "reason": None}
