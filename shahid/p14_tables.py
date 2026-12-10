"""Protocol 14 (post-hoc, descriptive): consolidated results table, seed spread, ablations, calibration,
latency, precision as a curve in the outage rate. Frozen version 1 is only measured; nothing is selected.
Everything is SIMULATED (SimBench grids).

  python -m shahid.p14_tables              assemble the four result files and the figures from stored files
                                           plus any run outputs already on disk (no simulation)
  python -m shahid.p14_tables runs R1      semiurb5, urban6, rural3 (501, 502): events, A3, groups, fault-free
  python -m shahid.p14_tables runs R2      rural2, semiurb4 (801-803): must reproduce results/p2/confirm.json
  python -m shahid.p14_tables runs R3      rural3 seed 503 (added post hoc, not independent evidence)

Labels are read on the evaluation side only (evaluate.* calls after the verdicts exist). The detector side
(detect, baselines, `evidence_gen`) never touches labels. Writes only under results/p14/ and docs/figures/.
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from shahid import baselines, detect, evaluate, scenario  # noqa: E402
from shahid.cp5_compare import inputs_of, split_of  # noqa: E402
from shahid.records import _base, _eps  # noqa: E402  (import only; nothing is written under results/records)
from shahid.stamp import stamp, write_json  # noqa: E402

PROTOCOL = "docs/process/protocols/14_tables.md"
OUT = Path("results/p14")
FIG = Path("docs/figures")
REC = Path("results/records")
LABEL = "SIMULATED"
A3_LABEL = ("rough ablation: noise multipliers not refitted; not a clean estimate of what load history "
            "contributes; direction of the bias unknown")
BOOT, BOOT_SEED = 1000, 14
TEST = 3
EDGES = np.linspace(0, 1, 11)
LAMBDAS = [0.5, 1, 2, 5, 10, 20, 50, 100]
FROZEN = json.load(open("results/detector_params.json"))
THR = FROZEN["thresholds"]

GRIDS = {  # short -> (grid code, role, stored family or None, seeds)
    "semiurb5": ("1-LV-semiurb5--0-sw", "development", "cp7_dev_semiurb5", [301, 302, 303]),
    "urban6": ("1-LV-urban6--0-sw", "held-out", "cp7_heldout_urban6", [301, 302, 303]),
    "rural3": ("1-LV-rural3--0-sw", "untouched (run once in Phase 1, since reused)", "rural3_eps", [501, 502]),
    "rural2": ("1-LV-rural2--0-sw", "never used before P2C-01; confirmatory, run once; now spent", None,
               [801, 802, 803]),
    "semiurb4": ("1-LV-semiurb4--0-sw", "never used before P2C-01; confirmatory, run once; now spent", None,
                 [801, 802, 803]),
}
RUNS = {"R1": [("semiurb5", [301, 302, 303], True), ("urban6", [301, 302, 303], True),
               ("rural3", [501, 502], True)],
        "R2": [("rural2", [801, 802, 803], True), ("semiurb4", [801, 802, 803], True)],
        "R3": [("rural3", [503], False)]}
RUN_NAME = {"R3": "rural3_s503"}
METHODS = ["bayes", "ztest", "naive", "step", "count", "structure", "bayes_nohist"]


# ------------------------------------------------------------------------------------------ intervals
def wil(k, n):
    return {"k": int(k), "n": int(n), "rate": (k / n if n else None), "ci95": evaluate.wilson(int(k), int(n))}


def poisson_ci(k, exposure):
    """Exact 95% Poisson interval of a rate (events per unit of exposure)."""
    k = int(k)
    lo = stats.chi2.ppf(0.025, 2 * k) / 2 if k else 0.0
    return [float(lo / exposure), float(stats.chi2.ppf(0.975, 2 * k + 2) / 2 / exposure)]


def clopper(k, n):
    k, n = int(k), int(n)
    if n == 0:
        return [None, None]
    lo = stats.beta.ppf(0.025, k, n - k + 1) if k else 0.0
    hi = stats.beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return [float(lo), float(hi)]


def rate_ty(k, years):
    return {"k": int(k), "transformer_years": float(years), "per_year": float(k / years),
            "per_year_ci95": poisson_ci(k, years)}


# ------------------------------------------------------------------------------------------ metrics
def metrics(t):
    """Labelled-episode metrics (protocol 14, section 3) with Wilson intervals; t: cause, verdict."""
    o, c = t.cause == "OUTAGE", t.cause == "COMMS_FAILURE"
    dec = t.verdict.isin(["OUTAGE", "COMMS_FAILURE"])
    co, cc = t.verdict == "OUTAGE", t.verdict == "COMMS_FAILURE"
    return {"n_outage": int(o.sum()), "n_comms": int(c.sum()),
            "coverage": wil(dec.sum(), len(t)),
            "coverage_cp12_convention_verdict_not_uncertain": wil((t.verdict != "UNCERTAIN").sum(), len(t)),
            "accuracy_when_deciding": wil((t.verdict == t.cause)[dec].sum(), dec.sum()),
            "precision_outage": wil((co & o).sum(), co.sum()),
            "precision_comms": wil((cc & c).sum(), cc.sum()),
            "outage_recall": wil((co & o).sum(), o.sum()),
            "comms_recall": wil((cc & c).sum(), c.sum()),
            "false_outage_rate": wil((co & c).sum(), c.sum()),
            "missed_outage_rate": wil((o & t.verdict.isin(["COMMS_FAILURE", "MISSED"])).sum(), o.sum())}


POINT = ["coverage", "accuracy_when_deciding", "precision_outage", "precision_comms", "outage_recall",
         "comms_recall", "false_outage_rate", "missed_outage_rate"]


def spread(per_seed):
    out = {}
    for k in POINT:
        v = [m[k]["rate"] for m in per_seed.values() if m[k]["rate"] is not None]
        out[k] = {"min": min(v), "max": max(v)} if v else None
    return out


def boot_ci(x, fn, rng):
    x = np.asarray(x, float)
    if not len(x):
        return [None, None]
    v = [fn(x[rng.integers(0, len(x), len(x))]) for _ in range(BOOT)]
    return [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))]


def latency(t):
    """p50 and p90 of the decision delay (intervals after onset; 15 min each) with a bootstrap interval."""
    rng = np.random.default_rng(BOOT_SEED)
    out = {}
    sets = {"matched_all": t, "decided": t[t.verdict.isin(["OUTAGE", "COMMS_FAILURE"])],
            "outage": t[t.cause == "OUTAGE"], "comms": t[t.cause == "COMMS_FAILURE"]}
    for name, s in sets.items():
        x = s.latency_intervals.dropna().to_numpy(float)
        if not len(x):
            out[name] = None
            continue
        out[name] = {"n": int(len(x)),
                     "p50_intervals": float(np.percentile(x, 50)), "p90_intervals": float(np.percentile(x, 90)),
                     "p50_min": float(np.percentile(x, 50) * 15), "p90_min": float(np.percentile(x, 90) * 15),
                     "p50_ci95": boot_ci(x, lambda a: np.percentile(a, 50), rng),
                     "p90_ci95": boot_ci(x, lambda a: np.percentile(a, 90), rng),
                     "histogram": {str(int(v)): int((x == v).sum()) for v in np.unique(x)}}
    return out


def reliability(p, y):
    """Ten equal-width bins as protocol 07a. y = 1 for a true COMMS_FAILURE. ECE count-weighted."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    b = np.clip(np.digitize(p, EDGES) - 1, 0, 9)
    rows = []
    for k in range(10):
        s = b == k
        n = int(s.sum())
        rows.append({"bin": f"{EDGES[k]:.1f}-{EDGES[k + 1]:.1f}", "n": n,
                     "mean_predicted": float(p[s].mean()) if n else None,
                     "observed_comms": float(y[s].mean()) if n else None,
                     "wilson95": evaluate.wilson(int(y[s].sum()), n) if n else None})
    ece = sum(r["n"] * abs(r["mean_predicted"] - r["observed_comms"]) for r in rows if r["n"]) / max(1, len(p))
    return {"n": int(len(p)), "bins": rows, "ece": float(ece)}


def safety_cell(p, y):
    """Groups scored P(comms) < 0.1 that are in fact comms failures (customers had power)."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    s = p < 0.1
    k, n = int(y[s].sum()), int(s.sum())
    return {"groups_scored_below_0.1": n, "of_which_comms": k, "share": (k / n if n else None),
            "ci95_exact": clopper(k, n)}


def fit_display(p, y):
    """Logistic map on logit(p), Newton steps, deterministic. Display only; never used to decide."""
    x = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    X = np.c_[np.ones_like(x), x]
    w = np.array([0.0, 1.0])
    for _ in range(50):
        mu = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (y - mu) - 1e-6 * w
        H = (X * (mu * (1 - mu))[:, None]).T @ X + 1e-6 * np.eye(2)
        step = np.linalg.solve(H, g)
        w = w + step
        if np.abs(step).max() < 1e-10:
            break
    return [float(w[0]), float(w[1])]


def apply_display(w, p):
    x = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    return 1 / (1 + np.exp(-np.clip(w[0] + w[1] * x, -30, 30)))


def precision_curve(r, f, mix_precision):
    """precision(lambda) = lambda r / (lambda r + f). r: {k, n, rate, ci95}; f: per transformer-year rate with
    Poisson interval. Band 1: f at its Poisson limits. Band 2: also r at its Wilson limits (worst/best corner)."""
    def prec(lam, rr, ff):
        d = lam * rr + ff
        return float(lam * rr / d) if d > 0 else None
    rows = []
    for lam in LAMBDAS:
        rows.append({"lambda_outages_per_transformer_year": lam,
                     "precision": prec(lam, r["rate"], f["per_year"]),
                     "band_f_poisson": [prec(lam, r["rate"], f["per_year_ci95"][1]),
                                        prec(lam, r["rate"], f["per_year_ci95"][0])],
                     "band_f_and_r": [prec(lam, r["ci95"][0], f["per_year_ci95"][1]),
                                      prec(lam, r["ci95"][1], f["per_year_ci95"][0])]})
    return {"r_outage_verdict_share": r, "f_false_outage_per_transformer_year": f,
            "event_mix_precision_point": mix_precision, "curve": rows}


# ------------------------------------------------------------------------------------------ evidence without load history (A3)
def evidence_gen(E, A, T, t0, group, tau, p, flat=None):
    """Same arithmetic as detect.evidence. flat=None: slot history (reproduces detect.evidence bit for bit).
    flat=(mu, sd): ablation A3, per-meter training-week mean and sd, no slot history, rho = 0, multipliers 1
    (the caller passes the matching p). Observed arrays only."""
    H = p["history_days"]
    off = max(0, t0 - 96 * max(H, p["gap_days"]) - 1)
    known = A[off:tau] <= tau
    Ek = np.where(known, E[off:tau], np.nan)
    Tl = T[off:tau]
    t0l = t0 - off
    w = np.arange(t0l, tau - off)
    if flat is None:
        Eh = detect.slot_history(Ek, w, H)
        mean = np.nanmean(Eh, 1)
        sd = np.nanstd(Eh, 1, ddof=1)
        prev_mean = np.nanmean(detect.slot_history(Ek, np.array([t0l - 1]), H), 1)[0]
    else:
        mean = np.tile(flat[0], (len(w), 1))
        sd = np.tile(flat[1], (len(w), 1))
        prev_mean = flat[0]
    g = np.zeros(E.shape[1], bool)
    g[group] = True
    dev_all = np.nan_to_num(Ek[t0l - 1] - prev_mean)
    lead = np.arange(1, len(w) + 1)

    def per_lead(key):
        v = np.array(p[key])
        return v[np.minimum(lead, len(v)) - 1]

    dev = float(dev_all[g].sum())
    mu_g = np.nansum(mean[:, g], 1) + per_lead("rho_by_lead") * dev
    sd_g = per_lead("sigma_mult_by_lead") * np.sqrt(np.nansum(sd[:, g] ** 2, 1))
    g0 = max(0, t0l - 96 * p["gap_days"])
    full = known[g0:t0l].all(1)
    gaps = Tl[g0:t0l][full] - Ek[g0:t0l][full].sum(1)
    gap0 = float(np.median(gaps)) if len(gaps) else p["gap_const"]
    other = ~known[w] & ~g[None, :]
    mu1 = np.nan_to_num(mean) + per_lead("rho1_by_lead")[:, None] * dev_all[None, :]
    mu_other = np.where(other, mu1, 0).sum(1)
    sd_other = per_lead("sigma1_mult_by_lead") * np.sqrt(np.where(other, np.nan_to_num(sd) ** 2, 0).sum(1))
    r = Tl[w] - np.nansum(Ek[w], 1) - gap0 - mu_other
    n = len(w)
    rg = p["gap_acf1"]
    var_gap = p["gap_sd"] ** 2 * n * (1 + rg) / (1 - rg)
    var_other = sd_other.sum() ** 2
    return {"R": float(r.sum()), "M": float(mu_g.sum()), "sd_O": float(np.sqrt(var_gap + var_other)),
            "sd_C": float(np.sqrt(var_gap + var_other + sd_g.sum() ** 2)), "n_intervals": n, "gap0": gap0,
            "dev_before_onset": dev}


def nohist_params(p):
    """A3 parameters: v1's gap parameters and thresholds; rho = 0 and noise multipliers fixed to 1 (not refitted)."""
    n = len(p["rho_by_lead"])
    return {**p, "rho_by_lead": [0.0] * n, "rho1_by_lead": [0.0] * n,
            "sigma_mult_by_lead": [1.0] * n, "sigma1_mult_by_lead": [1.0] * n}


def training_stats(base_inputs):
    """Per-meter mean and sd of interval energy over the fault-free year's training weeks (week mod 4 in 0, 1)."""
    index, meters, E, A, T = detect.arrays(base_inputs)
    rows = np.arange(len(T))
    tr = np.isin((rows // 672) % 4, [0, 1])
    return np.nanmean(E[tr], 0), np.nanstd(E[tr], 0, ddof=1)


def evidence_table_gen(inputs, params, flat=None):
    p = {**detect.DEFAULTS, **params}
    index, meters, E, A, T = detect.arrays(inputs)
    rows = []
    for t0, group in detect.silent_groups(A, p["K"]).items():
        if t0 < 96 * p["history_days"] or t0 + p["K"] + p["L_max"] > len(T):
            continue
        evs = [evidence_gen(E, A, T, t0, group, t0 + p["K"] + L, p, flat) for L in range(p["L_max"] + 1)]
        rows.append({"onset": index[t0], "t0": t0, "n_meters": len(group),
                     "meters": [meters[g] for g in group], "evs": evs})
    return rows


# ------------------------------------------------------------------------------------------ runs (heavy)
def all_verdicts(inp, fitted, stats_tr):
    p_b = {**fitted, **THR["bayes"]}
    ev = detect.evidence_table(inp, fitted)
    out = {"bayes": detect.decide_table(ev, "bayes", p_b),
           "ztest": detect.decide_table(ev, "ztest", {**fitted, **THR["ztest"]})}
    for b in ["naive", "step", "count", "structure"]:
        out[b] = baselines.detect(inp, b)
    pn = nohist_params({**fitted, **THR["bayes"]})
    evn = evidence_table_gen(inp, pn, stats_tr)
    out["bayes_nohist"] = detect.decide_table(evn, "bayes", pn)
    return out


def tables_of(verdicts, lab, seed):
    """Evaluation side: episode table and group table per method (labels read here only)."""
    eps, grps = [], []
    for m, v in verdicts.items():
        tab = evaluate.episode_table(v, lab).assign(seed=seed, method=m)
        for c in ["p_comms", "latency_intervals"]:
            if c in v:
                tab[c] = [v.at[i, c] if i >= 0 else np.nan for i in tab.verdict_row]
        tab["week"] = split_of(tab.start)
        eps.append(tab.drop(columns=["meters"]))
        if m in ("bayes", "bayes_nohist") and len(v):
            truth = evaluate.truth_of_groups(v, lab["cells"])
            matched = np.full(len(v), -1)
            for k, i in enumerate(tab.verdict_row):
                if i >= 0:
                    matched[i] = tab.episode_id.iloc[k]
            grps.append(pd.DataFrame({"seed": seed, "method": m, "onset": v.onset, "n_meters": v.n_meters,
                                      "verdict": v.verdict, "truth": truth, "p_comms": v.p_comms,
                                      "matched_episode": matched, "week": split_of(v.onset)}))
    return pd.concat(eps, ignore_index=True), pd.concat(grps, ignore_index=True)


def fault_free(base_inp, fitted, stats_tr):
    """Outage verdicts on the fault-free year (test weeks), per transformer-year, with Poisson intervals."""
    index = pd.DatetimeIndex(base_inp["trafo"].interval_start)
    days = float((split_of(index) == TEST).sum() / 96)
    pn = nohist_params({**fitted, **THR["bayes"]})
    vs = {"bayes": detect.decide_table(detect.evidence_table(base_inp, fitted), "bayes", {**fitted, **THR["bayes"]}),
          "bayes_nohist": detect.decide_table(evidence_table_gen(base_inp, pn, stats_tr), "bayes", pn),
          "structure": baselines.detect(base_inp, "structure"), "count": baselines.detect(base_inp, "count")}
    out = {"test_week_days": days}
    for m, v in vs.items():
        k = int(((v.verdict == "OUTAGE") & (split_of(v.onset) == TEST)).sum()) if len(v) else 0
        out[m] = rate_ty(k, days / 365)
    return out


def check_against_stored(name, short, eps):
    """Equality of the rerun with the stored registered result; mismatches are reported, never fixed."""
    b = eps[(eps.method == "bayes")]
    if GRIDS[short][2]:
        s = pd.read_parquet(REC / f"{GRIDS[short][2]}__episodes.parquet").query("method == 'bayes'")
        s = s[s.seed.isin(b.seed.unique())]
        m = b.merge(s, on=["seed", "episode_id"], suffixes=("", "_s"))
        ok = (len(m) == len(s) == len(b) and (m.verdict == m.verdict_s).all()
              and np.allclose(m.p_comms.astype(float), m.p_comms_s.astype(float), equal_nan=True))
        return {"against": GRIDS[short][2], "rows": int(len(b)), "equal": bool(ok)}
    conf = json.load(open("results/p2/confirm.json"))[short]["detection"]["v1"]
    r = evaluate.rates(b[b.week == TEST])
    keys = ["n_outage", "n_comms", "outage_recall", "comms_recall", "precision_outage", "precision_comms",
            "false_outage_rate", "missed_outage_rate", "abstention_rate", "accuracy_when_decided"]
    bad = {k: [conf[k], r[k]] for k in keys if not np.isclose(conf[k], r[k], rtol=0, atol=1e-12, equal_nan=True)}
    return {"against": f"results/p2/confirm.json {short}.detection.v1", "equal": not bad, "mismatch": bad}


def run(tag):
    OUT.mkdir(parents=True, exist_ok=True)
    status = 0
    for short, seeds, with_ff in RUNS[tag]:
        grid = GRIDS[short][0]
        name = RUN_NAME.get(tag, short)
        base = scenario.simulate(_base(grid))
        binp = inputs_of(base)
        rows = np.arange(len(binp["trafo"]))
        fitted = detect.fit(binp, rows[np.isin((rows // 672) % 4, [0, 1])], history_days=14)
        stats_tr = training_stats(binp)
        eps, grps = [], []
        for s in seeds:
            sim = scenario.simulate(_eps(grid, {"seed": s}))
            v = all_verdicts(inputs_of(sim), fitted, stats_tr)
            e, g = tables_of(v, dict(sim["labels"]), s)
            eps.append(e)
            grps.append(g)
            print("done", short, s, flush=True)
        eps, grps = pd.concat(eps, ignore_index=True), pd.concat(grps, ignore_index=True)
        eps.to_parquet(OUT / f"run_{name}_episodes.parquet")
        grps.to_parquet(OUT / f"run_{name}_groups.parquet")
        meta = {"label": LABEL, "grid": grid, "seeds": seeds, "tag": tag, "a3_label": A3_LABEL,
                "check": check_against_stored(name, short, eps) if tag != "R3" else None,
                "post_hoc_seed": tag == "R3"}
        if with_ff:
            meta["fault_free"] = fault_free(binp, fitted, stats_tr)
        meta["stamp"] = stamp({"protocol": PROTOCOL, "tag": tag, "grid": short, "seeds": seeds},
                              f"python -m shahid.p14_tables runs {tag}")
        write_json(OUT / f"run_{name}.json", meta)
        if meta["check"] and not meta["check"]["equal"]:
            print("STOP: rerun does not reproduce the stored result:", short, meta["check"], flush=True)
            status = 2
    return status


# ------------------------------------------------------------------------------------------ assembly
def read_json(p):
    return json.load(open(p))


def stored_tab(short):
    fam = GRIDS[short][2]
    if fam is None:
        return None
    t = pd.read_parquet(REC / f"{fam}__episodes.parquet").query("method == 'bayes'")
    return t[t.week == TEST].copy()


def run_files(short):
    n = Path(OUT / f"run_{short}_episodes.parquet")
    e = pd.read_parquet(n) if n.exists() else None
    g = pd.read_parquet(OUT / f"run_{short}_groups.parquet") if n.exists() else None
    m = read_json(OUT / f"run_{short}.json") if n.exists() else None
    return e, g, m


def grid_tab(short):
    """(tab, source). Stored grids use the stored parquet; rural2 and semiurb4 need R2."""
    t = stored_tab(short)
    if t is not None:
        return t, "stored: results/records/" + GRIDS[short][2] + "__episodes.parquet"
    e, _, _ = run_files(short)
    if e is None:
        return None, "pending R2"
    return e[(e.method == "bayes") & (e.week == TEST)].copy(), "run R2: results/p14/run_" + short + "_episodes.parquet"


def fault_free_rows(short):
    c12 = read_json("results/cp12.json")["task2_components"]
    if short in ("semiurb5", "urban6", "rural3"):
        return {"v1": c12["v1"]["false_outage_per_year"][short], "v1.1": c12["v1+gate"]["false_outage_per_year"][short]}
    ff = read_json("results/p2/confirm.json")[short]["detection"]["v1"]["fault_free"]
    return {"v1": rate_ty(ff["k"], ff["days"] / 365), "v1.1": None}


def v11_recall(short):
    key = {"semiurb5": "dev", "urban6": "heldout", "rural3": "rural"}.get(short)
    if key is None:
        return None
    return read_json("results/cp12.json")["task2_components"]["v1+gate"]["outcomes"][key]["outage"]["outage_verdict"]


def results_table():
    rows, curves = {}, {}
    for short, (grid, role, fam, seeds) in GRIDS.items():
        t, src = grid_tab(short)
        row = {"grid": grid, "role": role, "label": LABEL, "source": src, "event_seeds": seeds,
               "fault_free_per_transformer_year": fault_free_rows(short)}
        if t is not None:
            per = {int(s): metrics(t[t.seed == s]) for s in sorted(t.seed.unique())}
            row.update({"per_seed": per, "seed_spread": spread(per), "pooled": metrics(t)})
        else:
            conf = read_json("results/p2/confirm.json")[short]["detection"]["v1"]
            n = conf["n_outage"] + conf["n_comms"]
            row.update({"per_seed": None, "pooled_from_confirm_json": {
                "coverage": wil(round((1 - conf["abstention_rate"]) * n), n),
                "accuracy_when_deciding": conf["accuracy_when_decided"],
                "precision_outage": conf["precision_outage"], "precision_comms": conf["precision_comms"],
                "outage_recall": conf["outage_recall"], "comms_recall": conf["comms_recall"],
                "false_outage_rate": conf["false_outage_rate"], "missed_outage_rate": conf["missed_outage_rate"],
                "latency_median_intervals": conf["latency_median"], "ci95": conf["ci95"]},
                "note": "per-seed values, p90, ECE need run R2"})
        if short == "rural3":
            e3 = OUT / "run_rural3_s503_episodes.parquet"
            if e3.exists():
                t3 = pd.read_parquet(e3)
                t3 = t3[(t3.method == "bayes") & (t3.week == TEST)]
                row["seed_503_added_post_hoc_not_independent_evidence"] = metrics(t3)
        rows[short] = row
        # precision curves (section 6); v1 uses its own outage-verdict share
        ff = row["fault_free_per_transformer_year"]
        pooled = row.get("pooled")
        if pooled is not None:
            curves[f"{short}/v1"] = precision_curve(pooled["outage_recall"], ff["v1"],
                                                    pooled["precision_outage"]["rate"])
        else:
            n_o = read_json("results/p2/confirm.json")[short]["detection"]["v1"]["n_outage"]
            kk = round(row["pooled_from_confirm_json"]["outage_recall"] * n_o)
            curves[f"{short}/v1"] = precision_curve(wil(kk, n_o), ff["v1"],
                                                    row["pooled_from_confirm_json"]["precision_outage"])
        r11 = v11_recall(short)
        if r11 is not None and ff["v1.1"] is not None:
            curves[f"{short}/v1.1"] = precision_curve(r11, ff["v1.1"], None)
    return {"label": LABEL, "protocol": PROTOCOL, "rows": rows,
            "precision_curve": {"policy_lines": "v1 = frozen version 1; v1.1 = CP11 post-hoc gate policy (study code); "
                                "each line uses its own outage-verdict share r",
                                "field_mix_caveat": "the simulator has few single-customer outages; if real outages "
                                "are mostly 1-2-customer events, precision falls below these curves",
                                "curves": curves}}


def group_set(short):
    _, g, _ = run_files(short)
    if g is None:
        return None
    g = g[(g.method == "bayes") & (g.week == TEST) & g.truth.isin(["OUTAGE", "COMMS_FAILURE"]) & g.p_comms.notna()]
    return g


def calibration():
    out = {"label": LABEL, "protocol": PROTOCOL, "grids": {}}
    stored_rel = read_json("results/p7/reliability.json")
    dev = group_set("semiurb5")
    w = None
    if dev is not None and len(dev):
        w = fit_display(dev.p_comms.to_numpy(float), (dev.truth == "COMMS_FAILURE").to_numpy(float))
        out["display_calibration"] = {"fitted_on": "semiurb5 groups, test weeks, runs R1 only", "logit_intercept_slope": w,
                                      "label": "P(comms | simulated base rates); display only, never used to re-decide"}
    else:
        out["display_calibration"] = {"pending": "run R1"}
    for short in GRIDS:
        t, src = grid_tab(short)
        row = {"label": LABEL, "episode_source": src}
        if t is not None:
            tt = t[t.p_comms.notna()]
            row["E_all"] = reliability(tt.p_comms, tt.cause == "COMMS_FAILURE")
            td = tt[tt.verdict.isin(["OUTAGE", "COMMS_FAILURE"])]
            row["E_decided"] = reliability(td.p_comms, td.cause == "COMMS_FAILURE")
        g = group_set(short)
        if g is not None:
            y = (g.truth == "COMMS_FAILURE").to_numpy(float)
            row["G"] = {**reliability(g.p_comms, y), "source": f"run: results/p14/run_{short}_groups.parquet"}
            row["safety_cell"] = safety_cell(g.p_comms, y)
            g3 = g[g.n_meters >= 3]
            row["safety_cell_after_gate_n_ge_3"] = safety_cell(g3.p_comms, (g3.truth == "COMMS_FAILURE").to_numpy(float))
            if w is not None:
                pm = apply_display(w, g.p_comms.to_numpy(float))
                row["G_display_calibrated"] = reliability(pm, y)
            if short in stored_rel:
                row["G"]["stored_ece_p7"] = stored_rel[short]["ece"]
        elif short in stored_rel:
            b = stored_rel[short]["bins"][0]
            k = round(b["n"] * b["observed_comms"]) if b["n"] else 0
            row["G"] = {"n": stored_rel[short]["n"], "bins": stored_rel[short]["bins"], "ece": stored_rel[short]["ece"],
                        "source": "results/p7/reliability.json"}
            row["safety_cell"] = {"groups_scored_below_0.1": b["n"], "of_which_comms": k,
                                  "share": (k / b["n"] if b["n"] else None), "ci95_exact": clopper(k, b["n"])}
        else:
            row["G"] = {"pending": "run R1" if short == "semiurb5" else "run R2"}
        out["grids"][short] = row
    out["framing"] = ("group-level ECE is dominated by a base-rate mismatch: almost all silent groups are 1-2-meter "
                      "random-loss groups that are truly COMMS, while the posterior assumes prior 0.5; the "
                      "labelled-episode sets E are reported next to it, and neither is 'the' calibration")
    return out


def paired(a, b, rng):
    """Difference b - a in coverage, false-outage and missed rates on the same episodes, stratified bootstrap."""
    m = a.merge(b, on=["seed", "episode_id"], suffixes=("_a", "_b"))
    res = {}
    cols = {"coverage": lambda s, x: s[f"verdict_{x}"].isin(["OUTAGE", "COMMS_FAILURE"]).mean(),
            "false_outage_rate": lambda s, x: (s[f"verdict_{x}"] == "OUTAGE")[s.cause_a == "COMMS_FAILURE"].mean(),
            "missed_outage_rate": lambda s, x: s[f"verdict_{x}"][s.cause_a == "OUTAGE"].isin(
                ["COMMS_FAILURE", "MISSED"]).mean()}
    parts = [m[m.cause_a == c] for c in ["OUTAGE", "COMMS_FAILURE"]]
    for k, f in cols.items():
        d0 = f(m, "b") - f(m, "a")
        v = []
        for _ in range(BOOT):
            s = pd.concat([p.iloc[rng.integers(0, len(p), len(p))] for p in parts if len(p)])
            v.append(f(s, "b") - f(s, "a"))
        res[k] = {"diff_b_minus_a": float(d0), "ci95": [float(np.nanquantile(v, 0.025)), float(np.nanquantile(v, 0.975))]}
    return res


def ablation():
    out = {"label": LABEL, "protocol": PROTOCOL, "a3_label": A3_LABEL,
           "note": "no row is used to select anything; no row is called better", "grids": {}}
    for short in GRIDS:
        t, src = grid_tab(short)
        e, _, meta = run_files(short)
        row = {"role": GRIDS[short][1], "bayes_source": src, "A0_v1": None, "A1_no_energy_balance": {}, "A3_no_load_history": None}
        if t is not None:
            row["A0_v1"] = metrics(t)
        # A1 and the energy-only counterparts: stored parquet (3 grids) or the run (rural2, semiurb4)
        if GRIDS[short][2]:
            allm = pd.read_parquet(REC / f"{GRIDS[short][2]}__episodes.parquet")
            allm = allm[allm.week == TEST]
        elif e is not None:
            allm = e[e.week == TEST]
        else:
            allm = None
        rng = np.random.default_rng(BOOT_SEED)
        if allm is not None and t is not None:
            for m in ["structure", "count", "naive", "step", "ztest"]:
                x = allm[allm.method == m]
                if len(x):
                    row["A1_no_energy_balance"][m] = {"metrics": metrics(x), "paired_vs_v1": paired(t, x, rng)}
        if e is not None and t is not None:
            x = e[(e.method == "bayes_nohist") & (e.week == TEST)]
            row["A3_no_load_history"] = {"label": A3_LABEL, "metrics": metrics(x), "paired_vs_v1": paired(t, x, rng)}
            if meta and meta.get("fault_free"):
                row["fault_free_per_transformer_year_fitting_year_test_weeks"] = meta["fault_free"]
        else:
            row["A3_no_load_history"] = {"pending": "run R1" if GRIDS[short][2] else "run R2"}
        out["grids"][short] = row
    # A3 history lengths (development, CP6 cells, weeks 0-2, seeds 201-202)
    hist = {}
    for fam in ["cp6_nominal", "cp6_history_7", "cp6_history_28"]:
        x = pd.read_parquet(REC / f"{fam}__episodes.parquet").query("method == 'bayes'")
        hist[fam] = metrics(x[x.week != TEST])
    out["history_length_dev_cp6_weeks_0_2"] = hist
    # A2: v1 (no split) against P5 (split), stored results only
    p5 = read_json("results/p5/p5_dev.json")
    conf = read_json("results/p2/confirm.json")
    out["A2_feeder_split_v1_vs_P5"] = {
        "reading": "v1 contains no feeder split; P5 (protocol 03) is the split variant, so the pair is v1 against P5",
        "semiurb5": {"source": "results/p5/p5_dev.json cp5_val.all (development validation weeks, seeds 101-103)",
                     "v1": p5["cp5_val"]["all"]["v1"], "P5": p5["cp5_val"]["all"]["P5"],
                     "fault_free_val": p5["fault_free_val"]},
        "urban6": "not run", "rural3": "not run",
        "rural2": {"source": "results/p2/confirm.json rural2.detection", "v1": conf["rural2"]["detection"]["v1"],
                   "P5": conf["rural2"]["detection"]["P5"]},
        "semiurb4": {"source": "results/p2/confirm.json semiurb4.detection", "v1": conf["semiurb4"]["detection"]["v1"],
                     "P5": conf["semiurb4"]["detection"]["P5"]}}
    return out


def latency_out():
    out = {"label": LABEL, "protocol": PROTOCOL,
           "definition": "delay from silent onset to the decision, K + L intervals of 15 min; excludes human approval "
                         "and the 8 h comms re-check; integer values, so p90 is coarse; percentile method linear",
           "grids": {}}
    for short in GRIDS:
        t, src = grid_tab(short)
        if t is None:
            conf = read_json("results/p2/confirm.json")[short]["detection"]["v1"]
            out["grids"][short] = {"source": src, "median_intervals_from_confirm_json": conf["latency_median"],
                                   "pending": "p50, p90 need run R2"}
            continue
        row = {"source": src, **latency(t)}
        row["per_seed_median_intervals"] = {int(s): float(np.nanmedian(t[t.seed == s].latency_intervals))
                                            for s in sorted(t.seed.unique())}
        out["grids"][short] = row
    return out


def stamp_all(command):
    present = sorted(p.name for p in OUT.glob("run_*.json"))
    return stamp({"protocol": PROTOCOL, "runs_present": present, "bootstrap_seed": BOOT_SEED}, command)


# ------------------------------------------------------------------------------------------ figures
def label_fig(fig, note=""):
    fig.text(0.995, 0.005, f"{LABEL} (SimBench grids). {note}", ha="right", va="bottom", fontsize=6.5, color="0.35")


def figures(rt, cal, lat):
    FIG.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for name, c in rt["precision_curve"]["curves"].items():
        pts = c["curve"]
        x = [r["lambda_outages_per_transformer_year"] for r in pts]
        ax.plot(x, [r["precision"] for r in pts], "o-" if name.endswith("v1") else "s--", ms=3, label=name)
        ax.fill_between(x, [r["band_f_poisson"][0] for r in pts], [r["band_f_poisson"][1] for r in pts], alpha=0.12)
    ax.set_xscale("log")
    ax.set_xlabel("real outages per transformer-year (lambda)")
    ax.set_ylabel("precision of an OUTAGE verdict")
    ax.set_ylim(0, 1.02)
    ax.set_title("Precision vs outage rate (band: exact Poisson 95% of false outages)", fontsize=8)
    ax.legend(fontsize=6, ncol=2)
    label_fig(fig, "Field-mix caveat: few single-customer outages simulated; real precision may be lower.")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG / "p14_precision_curve.png", dpi=130)
    plt.close(fig)

    shown = [(s, r["E_all"]) for s, r in cal["grids"].items() if "E_all" in r]
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], color="0.6", lw=1)
    for s, rel in shown:
        b = [r for r in rel["bins"] if r["n"]]
        ax.plot([r["mean_predicted"] for r in b], [r["observed_comms"] for r in b], "o-", ms=3,
                label=f"{s} labelled episodes, ECE {rel['ece']:.3f}")
    for s, r in cal["grids"].items():
        g = r.get("G")
        if g and "bins" in g:
            b = [x for x in g["bins"] if x["n"]]
            ax.plot([x["mean_predicted"] for x in b], [x["observed_comms"] for x in b], "x:", ms=4,
                    label=f"{s} all groups, ECE {g['ece']:.3f}")
    ax.set_xlabel("predicted P(comms)")
    ax.set_ylabel("observed share of comms failures")
    ax.set_title("Reliability of version 1 (group-level ECE reflects a base-rate mismatch)", fontsize=7)
    ax.legend(fontsize=5)
    label_fig(fig)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG / "p14_reliability.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    shown = [(s, r["matched_all"]) for s, r in lat["grids"].items() if r.get("matched_all")]
    for k, (s, r) in enumerate(shown):
        h = r["histogram"]
        xs = sorted(int(v) for v in h)
        ax.bar([x + 0.15 * k for x in xs], [h[str(x)] / r["n"] for x in xs], width=0.15, label=s)
    ax.set_xlabel("decision delay after onset (intervals of 15 min)")
    ax.set_ylabel("share of matched labelled episodes")
    ax.set_title("Detection latency of frozen version 1 (test weeks)", fontsize=8)
    ax.legend(fontsize=6)
    label_fig(fig)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG / "p14_latency.png", dpi=130)
    plt.close(fig)


POOLED_GRIDS = ["urban6", "rural3", "rural2", "semiurb4"]
POOLED_B = 2000


def _safety_counts(t):
    o, c = t[t.cause == "OUTAGE"], t[t.cause == "COMMS_FAILURE"]
    return (int(o.verdict.isin(["COMMS_FAILURE", "MISSED"]).sum()), len(o),
            int((c.verdict == "OUTAGE").sum()), len(c))


def pooled_safety():
    """Addendum B: pooled missed and false outages over urban6, rural3 (501, 502), rural2, semiurb4; exact
    Clopper-Pearson plus a cluster bootstrap over (grid, seed, calendar week). Seed 503 is separate."""
    parts = []
    for g in POOLED_GRIDS:
        e = pd.read_parquet(OUT / f"run_{g}_episodes.parquet")
        e = e[(e.method == "bayes") & (e.week == TEST)].copy()
        e["grid"] = g
        parts.append(e)
    t = pd.concat(parts, ignore_index=True)
    t["cal_week"] = ((pd.to_datetime(t.start) - pd.Timestamp("2016-01-01")) // pd.Timedelta(days=7)).astype(int)
    t["cluster"] = t.grid + "/" + t.seed.astype(str) + "/" + t.cal_week.astype(str)

    def block(x):
        km, nm, kf, nf = _safety_counts(x)
        return {"missed_outage": {"k": km, "n": nm, "rate": km / nm, "ci95_exact": clopper(km, nm)},
                "false_outage": {"k": kf, "n": nf, "rate": kf / nf, "ci95_exact": clopper(kf, nf)}}

    out = {"label": LABEL, "protocol": PROTOCOL + " Addendum B",
           "definitions": "missed = OUTAGE episode with verdict COMMS_FAILURE or MISSED; false outage = COMMS_FAILURE "
                          "episode with verdict OUTAGE (as ledger P14-03); frozen v1, method bayes, test weeks",
           "note": "descriptive and post hoc; simulated event mix, not a field guarantee; rural2 and semiurb4 are spent",
           "pooled": block(t), "per_grid": {g: block(t[t.grid == g]) for g in POOLED_GRIDS}}
    keys = sorted(t.cluster.unique())
    cnt = {k: np.array(_safety_counts(t[t.cluster == k])) for k in keys}
    arr = np.array([cnt[k] for k in keys])
    rng = np.random.default_rng(BOOT_SEED)
    mm, ff = [], []
    for _ in range(POOLED_B):
        s = arr[rng.integers(0, len(keys), len(keys))].sum(0)
        mm.append(s[0] / s[1] if s[1] else np.nan)
        ff.append(s[2] / s[3] if s[3] else np.nan)
    out["cluster_bootstrap"] = {
        "clusters": len(keys), "cluster_definition": "(grid, seed, calendar week of the episode start)",
        "B": POOLED_B, "seed": BOOT_SEED,
        "missed_outage_ci95": [float(np.nanquantile(mm, 0.025)), float(np.nanquantile(mm, 0.975))],
        "false_outage_ci95": [float(np.nanquantile(ff, 0.025)), float(np.nanquantile(ff, 0.975))],
        "share_resamples_with_zero_events": {"missed": float(np.mean(np.array(mm) == 0)),
                                             "false": float(np.mean(np.array(ff) == 0))}}
    f3 = OUT / "run_rural3_s503_episodes.parquet"
    if f3.exists():
        e3 = pd.read_parquet(f3)
        out["rural3_seed_503_separate_not_pooled"] = block(e3[(e3.method == "bayes") & (e3.week == TEST)])
    return out



def assemble():
    OUT.mkdir(parents=True, exist_ok=True)
    rt, cal, ab, lat = results_table(), calibration(), ablation(), latency_out()
    cmd = "python -m shahid.p14_tables"
    for name, body in [("results_table", rt), ("calibration", cal), ("ablation", ab), ("latency", lat)]:
        write_json(OUT / f"{name}.json", {"stamp": stamp_all(cmd), **body})
    write_json(OUT / "pooled_safety.json", {"stamp": stamp_all(cmd), **pooled_safety()})
    figures(rt, cal, lat)
    print("wrote results/p14/{results_table,ablation,calibration,latency,pooled_safety}.json and docs/figures/p14_*.png")
    return 0


# ------------------------------------------------------------------------------------------ T35 trade-off
P11_EVAL = Path("results/p11/policy_eval.json")
# Only the stage-B `/table` families carry the load (human items per transformer-day) next to the time to a
# person: cp5 events (development) and rural2 feeder events (spent grid, development-only). Stage-A families
# carry the time but a null load; the fault-free families carry the load but no outages; the held-out and
# post hoc families are left out (the brief allows two). Default profiles (configs/escalation.yaml): v1_2, v1_2m.
TRADEOFF_FAMILIES = ["cp5/table", "conf_rural2_feeder/table"]
DEFAULT_PROFILE = {"recheck_curve": "v1_2", "watch_curve": "v1_2m"}


def tradeoff():
    """Copy the stored curves as they are. `selected` is the stored flag (False everywhere: the curves were not a
    selection, P11-07 and P11-17); `is_default` marks the shipped profile (re-check 8 h, watch 1 h). Nulls stay null."""
    src = json.load(open(P11_EVAL))["families"]
    out = {"label": LABEL, "source": P11_EVAL.as_posix(), "protocol": PROTOCOL,  # same text on every OS (CIFIX)
           "note": "development-only re-tabulation of stored curves; no new statistic, nothing filled where the "
                   "store is null; rural2 is a spent grid; small outages of rural2 feeder events: none (n = 0)",
           "families": {}}
    for fam in TRADEOFF_FAMILIES:
        f = src[fam]
        rows = {c: [{**r, "is_default": r["profile"] == DEFAULT_PROFILE[c]} for r in f[c]]
                for c in DEFAULT_PROFILE}
        out["families"][fam] = {"role": f["role"], "label": f["label"], **rows}
    return out


def main(argv):
    if argv[:1] == ["tradeoff"]:
        OUT.mkdir(parents=True, exist_ok=True)
        write_json(OUT / "tradeoff.json", {"stamp": stamp({"protocol": PROTOCOL, "source": P11_EVAL.as_posix(),
                   "families": TRADEOFF_FAMILIES}, "python -m shahid.p14_tables tradeoff"), **tradeoff()})
        print("wrote results/p14/tradeoff.json")
        sys.exit(0)
    if argv[:1] == ["runs"]:
        if len(argv) != 2 or argv[1] not in RUNS:
            sys.exit("usage: python -m shahid.p14_tables runs R1|R2|R3")
        sys.exit(run(argv[1]))
    sys.exit(assemble())


if __name__ == "__main__":
    main(sys.argv[1:])
