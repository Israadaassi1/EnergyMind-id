"""Robust balance for the research paper (post hoc, SIMULATED). Frozen version 1 is not changed: this file adds
three switchable changes to its evidence and compares them on the same simulated data. After the development run
the third one (clamp) was dropped; "robust" is onset + gap (docs/process/protocols/17_robust_balance.md).

  onset  the interval in which the silence starts is left out of the balance. A meter that loses power inside
         an interval never reports it, but the transformer still counts the part before the cut.
  gap    the energy that no meter explains is treated as one more customer: same-slot mean over the 14-day
         history, the last observed deviation decayed with the SINGLE-CUSTOMER persistence already fitted for
         version 1, and the single-customer spread multiplier. Version 1 uses one constant, the last-day median.
  clamp  the residual is limited to the range between the two predictions before it is scored, so a residual
         beyond the outage side can no longer look like a communication failure (tails of eq. 3).

No new parameter is fitted and no threshold is re-selected: the band, the Student-t degrees of freedom and all
persistence and spread values are those of version 1.

Run from the repository root:  python -I scripts/paper_robust_balance.py dev | confirm
"""
import json
import os
import pickle
import sys
from pathlib import Path

sys.path.insert(0, ".")
import numpy as np
import pandas as pd
from scipy import stats

from shahid import detect, evaluate, scenario
from shahid.cp5_compare import inputs_of, split_of
from shahid.stamp import stamp, write_json

OUT = Path("results/paper")
THR = json.load(open("results/detector_params.json"))["thresholds"]["bayes"]
VARIANTS = {"v1": (), "onset": ("onset",), "gap": ("gap",), "clamp": ("clamp",),
            "all_three": ("onset", "gap", "clamp"), "robust": ("onset", "gap")}
LOOKBACK = 8      # design choice, set before any run: how far back the last fully reported interval may lie
MIN_SAMPLES = 3   # design choice: fewer same-slot gap samples than this fall back to version 1's constant gap
DEV = "1-LV-semiurb5--0-sw"
CONFIRM = {"urban6": "1-LV-urban6--0-sw", "rural3": "1-LV-rural3--0-sw",
           "rural2": "1-LV-rural2--0-sw", "semiurb4": "1-LV-semiurb4--0-sw"}


def evidence(E, A, T, t0, group, tau, p, on):
    """Version 1's evidence with the switchable changes in `on`; with on=() it returns version 1's values."""
    H = p["history_days"]
    off = max(0, t0 - 96 * max(H, p["gap_days"]) - 2)
    known = A[off:tau] <= tau
    Ek = np.where(known, E[off:tau], np.nan)
    Tl = T[off:tau]
    t0l = t0 - off
    w = np.arange(t0l + (1 if "onset" in on else 0), tau - off)
    lead = w - t0l + 1
    Eh = detect.slot_history(Ek, w, H)
    mean, sd = np.nanmean(Eh, 1), np.nanstd(Eh, 1, ddof=1)
    g = np.zeros(E.shape[1], bool)
    g[group] = True
    prev_mean = np.nanmean(detect.slot_history(Ek, np.array([t0l - 1]), H), 1)[0]
    dev_all = np.nan_to_num(Ek[t0l - 1] - prev_mean)

    def per_lead(key, ld=lead):
        v = np.array(p[key])
        return v[np.minimum(ld, len(v)) - 1]

    mu_g = np.nansum(mean[:, g], 1) + per_lead("rho_by_lead") * float(dev_all[g].sum())
    sd_g = per_lead("sigma_mult_by_lead") * np.sqrt(np.nansum(sd[:, g] ** 2, 1))
    g0 = max(0, t0l - 96 * p["gap_days"])
    full = known.all(1)
    raw = np.where(full, Tl - np.nansum(Ek, 1), np.nan)
    last = raw[g0:t0l][full[g0:t0l]]
    gap0 = float(np.median(last)) if len(last) else p["gap_const"]
    other = ~known[w] & ~g[None, :]
    mu1 = np.nan_to_num(mean) + per_lead("rho1_by_lead")[:, None] * dev_all[None, :]
    mu_other = np.where(other, mu1, 0).sum(1)
    sd_other = per_lead("sigma1_mult_by_lead") * np.sqrt(np.where(other, np.nan_to_num(sd) ** 2, 0).sum(1))
    n, rg = len(w), p["gap_acf1"]
    var = p["gap_sd"] ** 2 * n * (1 + rg) / (1 - rg) + sd_other.sum() ** 2
    mu_gap = np.full(n, gap0)
    if "gap" in on:
        raw[t0l:] = np.nan  # nothing from the silence itself enters the gap model

        def slot(i):  # the same slot and its two neighbours on each history day
            d = i - 96 * np.arange(1, H + 1)[:, None] + np.array([-1, 0, 1])
            x = raw[d[(d >= 0) & (d < t0l)]]
            return x[np.isfinite(x)]

        back = [t0l - k for k in range(1, LOOKBACK + 1) if np.isfinite(raw[t0l - k])]
        dev, lag = 0.0, 0
        if back:
            s = slot(back[0])
            if len(s) >= MIN_SAMPLES:
                dev, lag = float(raw[back[0]] - s.mean()), t0l - 1 - back[0]
        hist = [slot(i) for i in w]
        if min(len(s) for s in hist) >= MIN_SAMPLES:
            mu_gap = np.array([s.mean() for s in hist]) + per_lead("rho1_by_lead", lead + lag) * dev
            s_gap = per_lead("sigma1_mult_by_lead", lead + lag) * np.array([s.std(ddof=1) for s in hist])
            var += s_gap.sum() ** 2
    R = float((Tl[w] - np.nansum(Ek[w], 1) - mu_gap - mu_other).sum())
    M = float(mu_g.sum())
    if "clamp" in on:
        R = min(max(R, min(0.0, M)), max(0.0, M))
    return R, M, float(np.sqrt(var)), float(np.sqrt(var + sd_g.sum() ** 2))


def decide(arr, t0, group, p, on):
    """Version 1's sequential rule (detect.score, method 'bayes') on the chosen evidence."""
    E, A, T = arr
    for L in range(p["L_max"] + 1):
        R, M, sO, sC = evidence(E, A, T, t0, group, t0 + p["K"] + L, p, on)
        llr = stats.t.logpdf(R, p["t_df"], loc=M, scale=sC) - stats.t.logpdf(R, p["t_df"], loc=0, scale=sO)
        post = 1 / (1 + np.exp(-np.clip(llr, -50, 50)))
        if abs(M) >= p["min_expected_kwh"]:
            if post >= 1 - p["abstain_band"]:
                return "COMMS_FAILURE", p["K"] + L
            if post <= p["abstain_band"]:
                return "OUTAGE", p["K"] + L
    return "UNCERTAIN", p["K"] + p["L_max"]


def groups_of(inputs, p, onsets=None):
    index, meters, E, A, T = detect.arrays(inputs)
    out = []
    for t0, g in detect.silent_groups(A, p["K"]).items():
        if t0 < 96 * p["history_days"] + 2 or t0 + p["K"] + p["L_max"] > len(T):
            continue
        if onsets is None or index[t0] in onsets:
            out.append((t0, g))
    return index, meters, (E, A, T), out


def events_table(inputs, labels, p, variants, weeks):
    """Verdict of every labelled event in `weeks`, per variant (only the groups at labelled onsets are scored)."""
    ep = labels["episodes"]
    ep = ep[ep.cause.isin(["OUTAGE", "COMMS_FAILURE"])]
    ep = ep[np.isin(split_of(ep.start), weeks)].reset_index(drop=True)
    index, meters, arr, gs = groups_of(inputs, p, set(ep.start))
    tabs = []
    for name in variants:
        v = [decide(arr, t0, g, p, VARIANTS[name]) for t0, g in gs]
        tab = pd.DataFrame({"onset": [index[t0] for t0, _ in gs], "meters": [[meters[i] for i in g] for _, g in gs],
                            "verdict": [x[0] for x in v], "latency_intervals": [x[1] for x in v]})
        t = evaluate.episode_table(tab, {"episodes": ep})
        tabs.append(t.assign(variant=name)[["episode_id", "cause", "n_meters", "verdict", "latency_intervals", "variant"]])
    return pd.concat(tabs, ignore_index=True)


def wrong_map(sim_inputs, labels, mode, k, seed):
    """Same construction as scripts/paper_wrong_map.py."""
    inp = {a: b.copy() for a, b in sim_inputs.items()}
    ep = labels["episodes"].copy()
    rng = np.random.default_rng(seed)
    ids = sorted(inp["meters"].meter_id.astype(str))
    pick = rng.choice(ids, k, replace=False)
    if mode == "missing":
        drop = set(pick)
        for t in ("readings", "meters", "zones"):
            inp[t] = inp[t][~inp[t].meter_id.astype(str).isin(drop)]
        keep = []
        for i, e in ep.iterrows():
            m = [x for x in json.loads(e.meters) if f"m{x:03d}" not in drop]
            ep.at[i, "meters"] = json.dumps(m)
            keep.append(len(m) > 0)
        ep = ep[keep]
    else:
        end = inp["trafo"].interval_start.max()
        for t in ("readings", "meters", "zones"):
            inp[t]["meter_id"] = inp[t].meter_id.astype(str)
        add = {"readings": [], "meters": [], "zones": []}
        for j, s in enumerate(pick):
            r = inp["readings"][inp["readings"].meter_id == s].copy()
            for c in ("interval_start", "arrival_ts"):
                r[c] += pd.Timedelta(days=7)
            add["readings"].append(r[r.interval_start <= end].assign(meter_id=f"m{900 + j}"))
            for t in ("meters", "zones"):
                add[t].append(inp[t][inp[t].meter_id == s].assign(meter_id=f"m{900 + j}"))
        for t, x in add.items():
            inp[t] = pd.concat([inp[t], *x], ignore_index=True)
    return inp, {"episodes": ep}


def cfg(grid, seed, over=None):
    return scenario.merge(scenario.load_cfg("configs/cp5_episodes.yaml"),
                          scenario.merge({"world": {"grid": grid}, "seed": seed}, over or {}))


FAMILIES = {
    "nominal": {},
    "mid_interval": {"generator": {"offset_min": [3, 6, 9, 12]}},
    "theft_5kW": {"world": {"unmetered": {"kind": "profile", "kw": 5.0}}},
    "theft_10kW": {"world": {"unmetered": {"kind": "profile", "kw": 10.0}}},
}


def fitted(grid):
    """Version 1's noise and persistence fit on the network's own fault-free year, training weeks."""
    sim = scenario.simulate(scenario.merge(scenario.load_cfg("configs/baseline.yaml"), {"world": {"grid": grid}}))
    rows = np.arange(len(sim["observed"]["transformer"]))
    p = detect.fit(inputs_of(sim), rows[np.isin((rows // 672) % 4, [0, 1])])
    return {**detect.DEFAULTS, **p, **THR}, inputs_of(sim)


def run(grid, seeds, variants, weeks, maps, ff=True):
    p, base = fitted(grid)
    tabs, n_ff = [], {}
    for seed in seeds:
        for fam, over in FAMILIES.items():
            sim = scenario.simulate(cfg(grid, seed, over))
            tabs.append(events_table(inputs_of(sim), sim["labels"], p, variants, weeks).assign(family=fam, seed=seed, draw=-1))
            if fam == "nominal":
                for mode, k, draws in maps:
                    for d in draws:
                        i2, l2 = wrong_map(inputs_of(sim), sim["labels"], mode, k, d)
                        tabs.append(events_table(i2, l2, p, variants, weeks)
                                    .assign(family=f"{mode}_{k}", seed=seed, draw=d))
            print(grid, seed, fam, "done", flush=True)
    if ff:  # fault-free year: every silent group of the scored weeks
        index, meters, arr, gs = groups_of(base, p)
        gs = [(t0, g) for t0, g in gs if split_of([index[t0]])[0] in weeks]
        md = np.isin(split_of(index), weeks).sum() / 96 * len(meters)
        for name in ("v1", "robust"):
            v = [decide(arr, t0, g, p, VARIANTS[name])[0] for t0, g in gs]
            n_ff[name] = {"outage_verdicts": v.count("OUTAGE"), "groups": len(v), "uncertain": v.count("UNCERTAIN"),
                          "meter_days": float(md), "per_meter_day": v.count("OUTAGE") / md}
    return pd.concat(tabs, ignore_index=True), n_ff


def summary(tab):
    out = {}
    for (fam, var), t in tab.groupby(["family", "variant"]):
        r = evaluate.rates(t)
        r["coverage"] = 1 - r["abstention_rate"]
        o, c = t[t.cause == "OUTAGE"], t[t.cause == "COMMS_FAILURE"]
        miss = int(o.verdict.isin(["COMMS_FAILURE", "MISSED"]).sum())
        r["missed_k"], r["false_k"] = miss, int((c.verdict == "OUTAGE").sum())
        r["missed_wilson95"] = evaluate.wilson(miss, len(o))
        r["false_wilson95"] = evaluate.wilson(r["false_k"], len(c))
        if (t.draw >= 0).any():
            per = [evaluate.rates(x) for _, x in t.groupby(["seed", "draw"])]
            r["draws"] = len(per)
            r["draws_breaking_a_limit"] = sum(x["missed_outage_rate"] > 0.05 or x["false_outage_rate"] > 0.05 for x in per)
            r["missed_worst_draw"] = max(x["missed_outage_rate"] for x in per)
        out.setdefault(fam, {})[var] = r
    return out


def check_equivalence(grid=DEV, n=400):
    """With no change switched on, the evidence must equal shahid.detect.evidence."""
    p, base = fitted(grid)
    index, meters, (E, A, T), gs = groups_of(base, p)
    worst = 0.0
    for t0, g in gs[:: max(1, len(gs) // n)]:
        for L in (0, 2, 4):
            a = detect.evidence(E, A, T, t0, g, t0 + p["K"] + L, p)
            b = evidence(E, A, T, t0, g, t0 + p["K"] + L, p, ())
            worst = max(worst, *(abs(a[k] - x) for k, x in zip(("R", "M", "sd_O", "sd_C"), b)))
    return worst


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("SHAHID_SERIAL", "1")
    what = sys.argv[1]
    if what == "check":
        print("largest difference to version 1's evidence:", check_equivalence())
    elif what == "dev":  # development network, development seed, every variant
        tab, ff = run(DEV, [201], list(VARIANTS), [0, 1, 2, 3],
                      [("missing", 1, range(5)), ("missing", 5, range(5)), ("foreign", 1, range(5)), ("foreign", 5, range(5))])
        tab.to_parquet(OUT / "robust_dev_events.parquet")
        cfg_used = {"grid": DEV, "seeds": [201], "weeks": [0, 1, 2, 3], "variants": VARIANTS, "families": FAMILIES}
        write_json(OUT / "robust_dev.json", {"stamp": stamp(cfg_used, "python -I scripts/paper_robust_balance.py dev"),
                                             "summary": summary(tab), "fault_free": ff})
    elif what == "confirm":  # one network per call; run once per network
        short = sys.argv[2]
        tab, ff = run(CONFIRM[short], [951, 952], ["v1", "robust"], [2, 3],
                      [("missing", 3, range(5)), ("foreign", 3, range(5))])
        tab.to_parquet(OUT / f"robust_{short}_events.parquet")
        cfg_used = {"grid": CONFIRM[short], "seeds": [951, 952], "weeks": [2, 3], "variants": ["v1", "robust"],
                    "families": FAMILIES}
        write_json(OUT / f"robust_{short}.json",
                   {"stamp": stamp(cfg_used, f"python -I scripts/paper_robust_balance.py confirm {short}"),
                    "summary": summary(tab), "fault_free": ff})
