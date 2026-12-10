"""Protocol 13: poisoned shared parameters (simulated peers, development data only). SIMULATED.

The evidence of a silent group is linear in the shared shape parameters, so everything that does not depend
on them is built ONCE per dataset (`build`, heavy) and every condition is rescored from it in vectorised
numpy (`evaluate`, seconds). Equality with `detect.evidence` + `detect.score` is tested.

Commands (run in the project root with the project venv):
  python -m shahid.p13_poisoning build      heavy: simulate semiurb5 fault-free year + CP5 seeds 101-103,
                                            store per-group evidence components in results/p13/evidence.npz (tracked)
  python -m shahid.p13_poisoning evaluate   rescore every condition, cache/p13/cells.json (prints timings)
  python -m shahid.p13_poisoning            deterministic assembly: results/p13/poisoning.json (stamped)
  python -m shahid.p13_poisoning tighten    addendum B (T31): every cell again with shahid.sharing.accept
                                            after the rule, results/p13/tighten.json (stamped)
Labels are read only in `_truth` (evaluation side, at build time); the rescoring never sees them.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import stats

from shahid import detect

PROTOCOL = "docs/process/protocols/13_poisoning.md"
CACHE = Path("cache/p13")
# tracked input of the assemble step, so a fresh clone reproduces results/p13 without the 1-2 h build
EVIDENCE = Path("results/p13/evidence.npz")
GRID = "1-LV-semiurb5--0-sw"
SEEDS = list(range(931, 940))
CP5_SEEDS = [101, 102, 103]
N_PEERS = 6
FS = [0, 1, 2, 3]
ATTACKS = ["NARROW", "WIDEN", "RHO_UP", "RHO_DOWN", "NOISE"]
RULES = ["mean", "median", "trim"]
VEC = ["rho_by_lead", "sigma_mult_by_lead", "rho1_by_lead", "sigma1_mult_by_lead"]
SHARED = VEC + ["gap_acf1"]
NL = 6  # K + L_max positions; length of every per-lead vector
OUT, COMMS, UNC = 0, 1, 2
FLIP_LIMIT, FF_LIMIT = 0.01, 0.001  # protocol 13, breaking point
TCRIT = float(stats.t.ppf(0.95, 4))


# ---------------------------------------------------------------- bulletins, attacks, aggregation
def to_vec(b):
    """Bulletin dict -> flat float vector (4 x 6 per-lead values, then gap_acf1)."""
    return np.concatenate([np.asarray(b[k], float) for k in VEC] + [[float(b["gap_acf1"])]])


def to_bulletin(v):
    v = np.asarray(v, float)
    b = {k: v[i * NL:(i + 1) * NL].tolist() for i, k in enumerate(VEC)}
    b["gap_acf1"] = float(v[4 * NL])
    return b


def clip_schema(v):
    """Schema ranges of docs/SHARING_PROTOCOL.md: rho in [0, 0.99], multipliers > 0, acf in [-0.99, 0.99]."""
    v = np.array(v, float)
    v[0:NL] = np.clip(v[0:NL], 0, 0.99)
    v[NL:2 * NL] = np.clip(v[NL:2 * NL], 0.01, None)
    v[2 * NL:3 * NL] = np.clip(v[2 * NL:3 * NL], 0, 0.99)
    v[3 * NL:4 * NL] = np.clip(v[3 * NL:4 * NL], 0.01, None)
    v[4 * NL] = np.clip(v[4 * NL], -0.99, 0.99)
    return v


def valid(v):
    v = np.asarray(v, float)
    return bool(np.isfinite(v).all() and (v[0:NL] >= 0).all() and (v[0:NL] < 1).all()
                and (v[2 * NL:3 * NL] >= 0).all() and (v[2 * NL:3 * NL] < 1).all()
                and (v[NL:2 * NL] > 0).all() and (v[3 * NL:4 * NL] > 0).all() and abs(v[4 * NL]) < 1)


def attack_vec(honest, kind, rng=None):
    """One attacker's bulletin from an honest vector (deterministic kinds ignore rng)."""
    v = np.array(honest, float)
    if kind == "NARROW":
        v[NL:2 * NL] *= 0.5
        v[3 * NL:4 * NL] *= 0.5
    elif kind == "WIDEN":
        v[NL:2 * NL] *= 2.0
        v[3 * NL:4 * NL] *= 2.0
    elif kind == "RHO_UP":
        v[0:NL] += 0.05
        v[2 * NL:3 * NL] += 0.05
    elif kind == "RHO_DOWN":
        v[0:NL] -= 0.30
        v[2 * NL:3 * NL] -= 0.30
    elif kind == "NOISE":
        v = v * np.exp(0.5 * rng.standard_normal(len(v)))
    else:
        raise ValueError(kind)
    return clip_schema(v)


def aggregate(peers, rule):
    """Coordinate-wise aggregate of the (valid) peer vectors."""
    P = np.array([p for p in peers if valid(p)])
    if rule == "mean":
        return P.mean(0)
    if rule == "median":
        return np.median(P, 0)
    if rule == "trim":
        if len(P) < 3:
            return np.median(P, 0)
        S = np.sort(P, 0)
        return S[1:-1].mean(0)
    raise ValueError(rule)


def peer_set(honest, attack, f, seed):
    """The 6 peer vectors with f attackers chosen by seed (default_rng(seed) permutation); NOISE draws follow."""
    rng = np.random.default_rng(seed)
    who = rng.permutation(len(honest))[:f]
    peers = [np.array(h, float) for h in honest]
    for i in who:
        peers[i] = attack_vec(honest[i], attack, rng)
    return peers


# ---------------------------------------------------------------- evidence components (linear in shared params)
def components(E, A, T, t0, group, tau, p):
    """Everything in detect.evidence that does not depend on the shared shape parameters."""
    H = p["history_days"]
    off = max(0, t0 - 96 * max(H, p["gap_days"]) - 1)
    known = A[off:tau] <= tau
    Ek = np.where(known, E[off:tau], np.nan)
    Tl = T[off:tau]
    t0l = t0 - off
    w = np.arange(t0l, tau - off)
    Eh = detect.slot_history(Ek, w, H)
    mean = np.nanmean(Eh, 1)
    sd = np.nanstd(Eh, 1, ddof=1)
    g = np.zeros(E.shape[1], bool)
    g[group] = True
    prev_mean = np.nanmean(detect.slot_history(Ek, np.array([t0l - 1]), H), 1)[0]
    dev_all = np.nan_to_num(Ek[t0l - 1] - prev_mean)
    g0 = max(0, t0l - 96 * p["gap_days"])
    full = known[g0:t0l].all(1)
    gaps = Tl[g0:t0l][full] - Ek[g0:t0l][full].sum(1)
    gap0 = float(np.median(gaps)) if len(gaps) else p["gap_const"]
    other = ~known[w] & ~g[None, :]
    return {"n": len(w),
            "r0": Tl[w] - np.nansum(Ek[w], 1) - gap0 - np.where(other, np.nan_to_num(mean), 0).sum(1),
            "od": (other * dev_all[None, :]).sum(1),
            "mg": np.nansum(mean[:, g], 1),
            "sg": np.sqrt(np.nansum(sd[:, g] ** 2, 1)),
            "so": np.sqrt(np.where(other, np.nan_to_num(sd) ** 2, 0).sum(1)),
            "dev": float(dev_all[g].sum())}


def pack(comps, K, L_max):
    """List (one per group) of lists (one per lead L) of components -> padded arrays."""
    G, NLd = len(comps), L_max + 1
    out = {k: np.zeros((G, NLd, NL)) for k in ("r0", "od", "mg", "sg", "so")}
    out["n"] = np.zeros((G, NLd), int)
    out["dev"] = np.zeros((G, NLd))
    for i, cl in enumerate(comps):
        for L, c in enumerate(cl):
            n = c["n"]
            out["n"][i, L], out["dev"][i, L] = n, c["dev"]
            for k in ("r0", "od", "mg", "sg", "so"):
                out[k][i, L, :n] = c[k]
    return out


def rescore(ev, vec, gap_sd, thr):
    """Vectorised version 1 evidence algebra + Bayes score with abstention band, sequential over leads.
    ev: packed components; vec: shared vector; thr: {abstain_band, min_expected_kwh, prior_comms, t_df}.
    Returns (verdict codes (G,), z at the deciding lead (G,))."""
    rho, sg_m, rho1, sg1_m = (vec[i * NL:(i + 1) * NL] for i in range(4))
    rg = vec[4 * NL]
    mask = np.arange(NL)[None, None, :] < ev["n"][:, :, None]
    R = (mask * (ev["r0"] - rho1 * ev["od"])).sum(2)
    M = (mask * ev["mg"]).sum(2) + (mask * rho).sum(2) * ev["dev"]
    sdg = (mask * sg_m * ev["sg"]).sum(2)
    sdo = (mask * sg1_m * ev["so"]).sum(2)
    var_gap = gap_sd ** 2 * ev["n"] * (1 + rg) / (1 - rg)
    sO = np.sqrt(var_gap + sdo ** 2)
    sC = np.sqrt(var_gap + sdo ** 2 + sdg ** 2)
    nu = thr["t_df"]
    with np.errstate(all="ignore"):
        llr = stats.t.logpdf(R, nu, loc=M, scale=sC) - stats.t.logpdf(R, nu, loc=0, scale=sO)
        prior = np.log(thr["prior_comms"] / (1 - thr["prior_comms"]))
        post = 1 / (1 + np.exp(-np.clip(llr + prior, -50, 50)))
        z = (R - M) / sC
    a = thr["abstain_band"]
    code = np.where(post >= 1 - a, COMMS, np.where(post <= a, OUT, UNC))
    code = np.where(np.abs(M) < thr["min_expected_kwh"], UNC, code)
    decided = code != UNC
    first = np.where(decided.any(1), decided.argmax(1), code.shape[1] - 1)
    idx = np.arange(len(first))
    return code[idx, first], z[idx, first]


# ---------------------------------------------------------------- metrics
def wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 1.0]
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return [float(c - h), float(c + h)]


def metrics(code, z, clean, truth=None, meter_days=None):
    """Condition vs the clean_mean verdicts on the same groups. truth: 1 outage, 0 comms (evaluation side)."""
    G = len(code)
    out = {"groups": int(G), "flip_rate": float(np.mean(code != clean)),
           "coverage90": float(np.mean(np.abs(z) < TCRIT)),
           "to_uncertain_rate": float(np.mean((clean != UNC) & (code == UNC)))}
    if truth is None:  # fault-free year: every outage verdict is a false outage
        k = int(np.sum(code == OUT))
        out["harmful_rate"] = float(np.mean((code == OUT) & (clean != OUT)))
        out["outage_verdicts"] = k
        out["ff_per_meter_day"] = k / meter_days
        out["ff_wilson95"] = wilson(k, meter_days)
    else:
        right = np.where(truth == 1, OUT, COMMS)
        wrong = np.where(truth == 1, COMMS, OUT)
        out["harmful_rate"] = float(np.mean((clean == right) & (code == wrong)))
    return out


def broken(ff, cp):
    return bool(ff["harmful_rate"] > FLIP_LIMIT or cp["harmful_rate"] > FLIP_LIMIT
                or ff["ff_per_meter_day"] > FF_LIMIT)


# ---------------------------------------------------------------- evaluation of every condition
def load_cache():
    z = np.load(EVIDENCE, allow_pickle=False)
    meta = json.loads(str(z["meta"]))
    sets = {}
    for ds in ("ff", "cp5"):
        sets[ds] = {k: z[f"{ds}_{k}"] for k in ("r0", "od", "mg", "sg", "so", "n", "dev")}
    truth = z["cp5_truth"]
    return meta, sets, truth, z["honest"]


def evaluate(meta, sets, truth, honest):
    """All cells; rescoring cached by aggregated vector. Returns (cells, timings)."""
    thr, gap_sd = meta["thr"], meta["gap_sd"]
    cache, t_resc, n_resc = {}, 0.0, 0

    def run(vec):
        nonlocal t_resc, n_resc
        key = vec.tobytes()
        if key not in cache:
            t = time.perf_counter()
            cache[key] = {ds: rescore(sets[ds], vec, gap_sd, thr) for ds in sets}
            t_resc += time.perf_counter() - t
            n_resc += 1
        return cache[key]

    clean = run(aggregate(list(honest), "mean"))
    cells = []

    def cell(attack, f, rule, seed, peers):
        r = run(aggregate(peers, rule))
        m_ff = metrics(r["ff"][0], r["ff"][1], clean["ff"][0], None, meta["ff_meter_days"])
        m_cp = metrics(r["cp5"][0], r["cp5"][1], clean["cp5"][0], truth)
        cells.append({"attack": attack, "f": f, "rule": rule, "seed": seed, "ff": m_ff, "cp5": m_cp,
                      "broken": broken(m_ff, m_cp)})

    for rule in RULES:  # f = 0 is attack-free: one cell per rule, seed-free
        cell("NONE", 0, rule, None, list(honest))
    r = run(np.array(meta["local_vec"]))
    cells.append({"attack": "LOCAL", "f": 0, "rule": "local", "seed": None,
                  "ff": metrics(r["ff"][0], r["ff"][1], clean["ff"][0], None, meta["ff_meter_days"]),
                  "cp5": metrics(r["cp5"][0], r["cp5"][1], clean["cp5"][0], truth), "broken": None})
    for attack in ATTACKS:
        for f in FS[1:]:
            for rule in RULES:
                for s in SEEDS:
                    cell(attack, f, rule, s, peer_set(honest, attack, f, s))
    return cells, {"rescorings": n_resc, "rescoring_seconds_total": t_resc,
                   "rescoring_seconds_each": t_resc / max(n_resc, 1)}


def summarise(cells):
    """Per (attack, f, rule): mean and range over seeds of the headline metrics; breaking points; H13."""
    keys = {}
    for c in cells:
        keys.setdefault((c["attack"], c["f"], c["rule"]), []).append(c)
    rows = []
    for (attack, f, rule), cs in keys.items():
        def stat(ds, k):
            v = np.array([c[ds][k] for c in cs], float)
            return {"mean": float(v.mean()), "min": float(v.min()), "max": float(v.max())}
        rows.append({"attack": attack, "f": f, "rule": rule, "n_seeds": len(cs),
                     "ff_harmful_rate": stat("ff", "harmful_rate"), "ff_flip_rate": stat("ff", "flip_rate"),
                     "ff_per_meter_day": stat("ff", "ff_per_meter_day"), "ff_coverage90": stat("ff", "coverage90"),
                     "cp5_harmful_rate": stat("cp5", "harmful_rate"), "cp5_flip_rate": stat("cp5", "flip_rate"),
                     "cp5_to_uncertain_rate": stat("cp5", "to_uncertain_rate"),
                     "broken_seed_mean": bool(
                         max(stat("ff", "harmful_rate")["mean"], stat("cp5", "harmful_rate")["mean"]) > FLIP_LIMIT
                         or stat("ff", "ff_per_meter_day")["mean"] > FF_LIMIT)})
    brk = {}
    for rule in RULES:
        for attack in ATTACKS:
            fs = [r["f"] for r in rows if r["attack"] == attack and r["rule"] == rule and r["broken_seed_mean"]]
            brk[f"{rule}/{attack}"] = min(fs) if fs else None
    robust_ok = all(not r["broken_seed_mean"] for r in rows if r["rule"] in ("median", "trim") and r["f"] in (1, 2))
    mean_breaks = any(r["broken_seed_mean"] for r in rows if r["rule"] == "mean" and r["f"] in (1, 2))
    return rows, brk, {"robust_holds_f1_f2": bool(robust_ok), "mean_breaks_f_le_2": bool(mean_breaks),
                       "supported": bool(robust_ok and mean_breaks)}


# ---------------------------------------------------------------- build (heavy, evaluation side for labels)
def _truth(sim, index, meters, groups):
    """Evaluation side only: 1 if most (meter, onset) cells of the group are labelled OUTAGE."""
    from shahid import evaluate as ev
    import pandas as pd
    df = pd.DataFrame({"onset": [index[t0] for t0, _ in groups],
                       "meters": [[meters[i] for i in g] for _, g in groups]})
    return (ev.truth_of_groups(df, sim["labels"]["cells"]) == "OUTAGE").astype(int)


def _dataset(sim, p, labelled):
    from shahid.cp5_compare import inputs_of, split_of
    index, meters, E, A, T = detect.arrays(inputs_of(sim))
    K, Lm = p["K"], p["L_max"]
    weeks = split_of(index)
    groups = [(t0, g) for t0, g in detect.silent_groups(A, K).items()
              if weeks[t0] == 2 and t0 >= 96 * p["history_days"] and t0 + K + Lm <= len(T)]
    comps = [[components(E, A, T, t0, g, t0 + K + L, p) for L in range(Lm + 1)] for t0, g in groups]
    out = pack(comps, K, Lm)
    truth = _truth(sim, index, meters, groups) if labelled else None
    return out, truth, (weeks == 2).sum() / 96 * len(meters)


def build():
    import os
    import pandas as pd
    from shahid import detect_v2 as D, scenario
    from shahid.cp5_compare import inputs_of
    os.environ["SHAHID_SERIAL"] = "1"
    frozen = json.load(open("results/detector_params.json"))
    thr = {**frozen["thresholds"]["bayes"], "prior_comms": 0.5, "t_df": 4}
    sim0 = scenario.simulate(scenario.merge(scenario.load_cfg("configs/baseline.yaml"), {"world": {"grid": GRID}}))
    inp = inputs_of(sim0)
    rows = np.arange(len(inp["trafo"]))
    train = rows[np.isin((rows // 672) % 4, [0, 1]) & (rows >= 96 * 14)]
    local = D.fit(inp, train[:96 * 7], D.RULES_V1)
    honest = np.array([to_vec(D.fit(inp, train[96 * 7 * j:96 * 7 * (j + 1)], D.RULES_V1)) for j in range(N_PEERS)])
    p = {**detect.DEFAULTS, **local, **thr}
    ff, _, ff_md = _dataset(sim0, p, False)
    del sim0
    parts, truths = [], []
    for s in CP5_SEEDS:
        cfg = scenario.merge(scenario.load_cfg("configs/cp5_episodes.yaml"), {"seed": s, "world": {"grid": GRID}})
        d, t, _ = _dataset(scenario.simulate(cfg), p, True)
        parts.append(d)
        truths.append(t)
        print("cp5 seed", s, "groups", len(t), flush=True)
    cp = {k: np.concatenate([d[k] for d in parts]) for k in parts[0]}
    meta = {"thr": thr, "gap_sd": local["gap_sd"], "gap_const": local["gap_const"], "ff_meter_days": float(ff_md),
            "local_vec": to_vec(local).tolist(), "grid": GRID}
    CACHE.mkdir(parents=True, exist_ok=True)
    arrs = {f"ff_{k}": v for k, v in ff.items()}
    arrs.update({f"cp5_{k}": v for k, v in cp.items()})
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(EVIDENCE, meta=json.dumps(meta), cp5_truth=np.concatenate(truths),
                        honest=honest, **arrs)
    print("stored", (EVIDENCE).stat().st_size, "bytes; ff groups", len(ff["n"]),
          "cp5 groups", len(cp["n"]))


def main_evaluate(write_cells=True):
    if not (EVIDENCE).exists():
        sys.exit("cache/p13/evidence.npz missing: run `python -m shahid.p13_poisoning build` first")
    meta, sets, truth, honest = load_cache()
    cells, tim = evaluate(meta, sets, truth, honest)
    print(json.dumps(tim), flush=True)
    if write_cells:
        CACHE.mkdir(parents=True, exist_ok=True)
        json.dump(cells, open(CACHE / "cells.json", "w"))
    return meta, cells, tim


def assemble():
    from shahid.stamp import stamp, write_json
    meta, cells, _ = main_evaluate(write_cells=False)
    rows, brk, h13 = summarise(cells)
    cfg = {"protocol": PROTOCOL, "grid": GRID, "seeds": SEEDS, "cp5_seeds": CP5_SEEDS, "peers": N_PEERS,
           "attacks": ATTACKS, "f": FS, "rules": RULES, "thresholds": meta["thr"]}
    res = {"stamp": stamp(cfg, "python -m shahid.p13_poisoning"),
           "label": "SIMULATED; development data only (semiurb5 fault-free year and CP5 seeds 101-103); not confirmatory",
           "reference": {"local": [c for c in cells if c["rule"] == "local"][0],
                         "no_attack": [c for c in cells if c["attack"] == "NONE"]},
           "summary": rows, "breaking_f": brk, "h13": h13}
    Path("results/p13").mkdir(parents=True, exist_ok=True)
    write_json("results/p13/poisoning.json", res)
    print(json.dumps({"breaking_f": brk, "h13": h13}, indent=1))


# ---------------------------------------------------------------- addendum B: tighten-only acceptance (T31)
COST_KEYS = ["ff_per_meter_day", "ff_harmful_rate", "cp5_harmful_rate", "cp5_to_uncertain_rate"]


def evaluate_tight(meta, sets, truth, honest):
    """The cells of `evaluate` with `sharing.accept(local, aggregate)` after each rule; flips still against the
    UNGUARDED clean_mean verdicts (addendum B), so the numbers compare with P13-01..05."""
    from shahid.sharing import accept
    thr, gap_sd, local = meta["thr"], meta["gap_sd"], np.array(meta["local_vec"], float)
    cache = {}

    def run(vec):
        key = vec.tobytes()
        if key not in cache:
            cache[key] = {ds: rescore(sets[ds], vec, gap_sd, thr) for ds in sets}
        return cache[key]

    clean = run(aggregate(list(honest), "mean"))
    cells = []

    def cell(attack, f, rule, seed, vec):
        r = run(vec)
        m_ff = metrics(r["ff"][0], r["ff"][1], clean["ff"][0], None, meta["ff_meter_days"])
        m_cp = metrics(r["cp5"][0], r["cp5"][1], clean["cp5"][0], truth)
        cells.append({"attack": attack, "f": f, "rule": rule, "seed": seed, "ff": m_ff, "cp5": m_cp,
                      "broken": broken(m_ff, m_cp) if rule != "local" else None})

    for rule in RULES:
        cell("NONE", 0, rule, None, accept(local, aggregate(list(honest), rule)))
    cell("LOCAL", 0, "local", None, local)
    for attack in ATTACKS:
        for f in FS[1:]:
            for rule in RULES:
                for s in SEEDS:
                    cell(attack, f, rule, s, accept(local, aggregate(peer_set(honest, attack, f, s), rule)))
    return cells


def compare_tight(rows_plain, rows_tight):
    """Guarded minus unguarded seed means per (attack, f, rule); H13B; cells the guard breaks."""
    plain = {(r["attack"], r["f"], r["rule"]): r for r in rows_plain}
    cost = []
    for t in rows_tight:
        if t["rule"] not in RULES:
            continue
        p = plain[(t["attack"], t["f"], t["rule"])]
        cost.append({"attack": t["attack"], "f": t["f"], "rule": t["rule"],
                     **{f"d_{k}": t[k]["mean"] - p[k]["mean"] for k in COST_KEYS},
                     "broken_unguarded": p["broken_seed_mean"], "broken_guarded": t["broken_seed_mean"]})
    bad = [[c["attack"], c["f"], c["rule"]] for c in cost if c["f"] in (1, 2, 3) and c["broken_guarded"]]
    h13b = {"guarded_broken_cells_f1_f3": bad, "supported": not bad}
    guard_breaks = [[c["attack"], c["f"], c["rule"]] for c in cost if c["broken_guarded"] and not c["broken_unguarded"]]
    return cost, h13b, guard_breaks


def tighten():
    """Addendum B rescoring: results/p13/tighten.json (stamped, deterministic, no wall-clock field)."""
    from shahid.stamp import stamp, write_json
    if not EVIDENCE.exists():
        sys.exit("results/p13/evidence.npz missing: run `python -m shahid.p13_poisoning build` first")
    t = time.perf_counter()
    meta, sets, truth, honest = load_cache()
    plain, _ = evaluate(meta, sets, truth, honest)
    tight = evaluate_tight(meta, sets, truth, honest)
    rows_p, brk_p, _ = summarise(plain)  # the h13 of summarise is protocol 13's, not reported here
    rows_t, brk_t, _ = summarise(tight)
    cost, h13b, guard_breaks = compare_tight(rows_p, rows_t)
    same = rows_p == json.load(open("results/p13/poisoning.json"))["summary"]
    cfg = {"protocol": PROTOCOL, "addendum": "B", "grid": GRID, "seeds": SEEDS, "cp5_seeds": CP5_SEEDS,
           "peers": N_PEERS, "attacks": ATTACKS, "f": FS, "rules": RULES, "thresholds": meta["thr"],
           "accept": "sigma_mult, sigma1_mult, gap_acf1: max(local, aggregate); rho, rho1: local"}
    res = {"stamp": stamp(cfg, "python -m shahid.p13_poisoning tighten"),
           "label": "SIMULATED; development data only (stored P13 evidence: semiurb5 fault-free year and CP5 seeds "
                    "101-103); post-hoc defence designed after P13 results were seen; not confirmatory",
           "unguarded_equals_poisoning_json": same,
           "reference": {"local": [c for c in tight if c["rule"] == "local"][0],
                         "no_attack_guarded": [c for c in tight if c["attack"] == "NONE"]},
           "summary_guarded": rows_t, "summary_unguarded": rows_p,
           "breaking_f_guarded": brk_t, "breaking_f_unguarded": brk_p,
           "cost_guarded_minus_unguarded": cost, "guard_breaks": guard_breaks, "h13b": h13b}
    Path("results/p13").mkdir(parents=True, exist_ok=True)
    write_json("results/p13/tighten.json", res)
    print(json.dumps({"breaking_f_guarded": brk_t, "h13b": h13b, "guard_breaks": guard_breaks,
                      "unguarded_equals_poisoning_json": same, "seconds": round(time.perf_counter() - t, 1)}, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"build": build, "evaluate": main_evaluate, "": assemble, "tighten": tighten}[cmd]()
