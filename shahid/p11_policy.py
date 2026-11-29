"""Protocol 11: measurement of escalation policy v1.2 against version 1 and CP11 v1.1. SIMULATED.

Run: python -m shahid.p11_policy                     stage A (stored records) + any stage B/C tables
                                                     -> results/p11/policy_eval.json
     python -m shahid.p11_policy build [family ...]  stage B: regenerated per-group tables
                                                     -> results/p11/groups__<f>.parquet, episodes__<f>.parquet
     python -m shahid.p11_policy variants            stage C: scenario-1 variants (partly new), same outputs
     python -m shahid.p11_policy refill              addenda D, E: majority E2 time and clear time into the tables
                                                     (a table without t_clear is replayed as before addendum E)
     python -m shahid.p11_policy select              rule S1 for the guard k on the ff_semiurb5 table
                                                     -> results/p11/guard_select.json
     add --plan to build/variants to list the jobs without simulating.
Stages B and C are heavy (power flow) and are scheduled by the orchestrator (SHAHID_WORKERS=4).
Labels (cause, matched episode, outage cells) are read here, on the evaluation side only, after routing;
shahid/policy.py never sees them. Detector v1 is run unchanged.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from shahid import evaluate, explain, policy as P
from shahid.stamp import config_hash, stamp, write_json

OUT = Path("results/p11")
REC = Path("results/records")
HORIZONS_H = {"v1_2_recheck_1h": 1, "v1_2_recheck_2h": 2, "v1_2_recheck_4h": 4, "v1_2": 8}  # addendum B
WATCH_H = {"v1_2m": 1, "v1_2m_watch_2h": 2, "v1_2m_watch_4h": 4}  # addendum D
PROFILES = ["v1", "cp11_v1_1", "v1_2", "v1_2_strict", "v1_2_recheck_1h", "v1_2_recheck_2h", "v1_2_recheck_4h",
            *WATCH_H]
V12M_LABEL = ("v1_2m: defined after stage B showed E2 escalating genuine comms failures on feeder events "
              "(protocol 11 addendum D); development-only on the stage B tables; stage C is its first check")
PRIMARY = "v1_2"
NU, BAND = 4, 0.03
K_GRID = [3, 4, 5, 6]
LABEL = "SIMULATED; development-only measurement of a routing policy on frozen detector v1 (protocol 11)"
ROLES = {"cp5": "development-only", "cp7_dev_semiurb5": "development-only",
         "feeder_semiurb5": "development-only", "loss10_semiurb5": "development-only",
         "cp6_nominal": "development-only", "cp6_tmeter_gain_0.02": "development-only",
         "cp6_unmetered_profile_10.0kw": "development-only (stress cell)",
         "cp6_hn_simultaneous_outage_comms": "development-only",
         "cp7_heldout_urban6": "held-out, post hoc", "feeder_urban6": "held-out, post hoc",
         "loss10_urban6": "held-out, post hoc", "rural3_eps": "post hoc (rural3 examined in CP11)"}
M1_LABEL = "holds by construction in this simulator (outage meters never deliver their onset reading)"
E2_NOTE = ("E2 does not fire on real outages in these data (no power-fail status, outage_backfill off: outage "
           "meters deliver nothing), but it fires on genuine communication failures whose backlog holds a "
           "near-zero meter (any-meter rule): outcome e2_no_power; protocol 11 addendum C, rule unchanged")
HUMAN_IMMEDIATE = {"outage_verdict", "guard_fits_neither", "watch_outage_escalated", "comms_unconfirmed_timeout",
                   "e2_no_power", "integrity", "default_human"}


# ------------------------------------------------------------------ helpers
def boundary_sup(k, nu=NU, prior=0.5):
    """Largest v1 posterior at u = -k sd_O over every M >= 0 and sd_C >= sd_O (worst case M = 0)."""
    r = np.exp(np.linspace(0, np.log(1e4), 4000))
    llr = stats.t.logpdf(-k, nu, loc=0, scale=r) - stats.t.logpdf(-k, nu, loc=0, scale=1)
    return float(1 / (1 + np.exp(-(llr.max() + np.log(prior / (1 - prior))))))


def wilson(k, n):
    return {"k": int(k), "n": int(n), "rate": (k / n) if n else None,
            "ci95": evaluate.wilson(k, n) if n else None}


def poisson(k, days):
    lo = stats.chi2.ppf(0.025, 2 * k) / 2 if k else 0.0
    return {"k": int(k), "per_day": k / days, "ci95": [lo / days, stats.chi2.ppf(0.975, 2 * k + 2) / 2 / days]}


def hours(x):
    x = pd.Series(x, dtype=float).dropna() / 4
    q = (lambda p: float(x.quantile(p))) if len(x) else (lambda p: None)
    return {"n": int(len(x)), "median_h": q(0.5), "p50_h": q(0.5), "p90_h": q(0.9),
            "max_h": float(x.max()) if len(x) else None}


def recheck_curve(em, load=None):
    """Addendum B: re-check horizon against time to a person for misrouted outages (and load). Not selected."""
    return [{"horizon_h": h, "profile": p, "selected": False,
             "misrouted_time_to_person": em[p]["misrouted_outages"]["time_to_person"] if em else None,
             "misrouted_within_1h": em[p]["misrouted_outages"]["within_1h"]["rate"] if em else None,
             "human_items_per_transformer_day": None if load is None else load[p]["human_items"]["per_day"]}
            for p, h in HORIZONS_H.items()]


# ------------------------------------------------------------------ stage A input
def stored(fam):
    """Labelled episodes (bayes) with their matched group's v1 decision and group timing (stage A).
    Times are relative to the onset; median t_fill stands for both delivery statistics (exact for odd n)."""
    e = pd.read_parquet(REC / f"{fam}__episodes.parquet").query("method == 'bayes'").reset_index(drop=True)
    tm = pd.read_parquet(REC / f"{fam}__cp11.parquet")[["seed", "onset", "t0", "n_meters", "t_fill", "t_resume"]]
    e = e.merge(tm.rename(columns={"n_meters": "n_group", "onset": "start"}), on=["seed", "start"], how="left")
    e["matched"] = e.verdict != "MISSED"
    if e.matched.any() and e.loc[e.matched, "t0"].isna().any():
        raise SystemExit(f"{fam}: a matched episode has no group timing row")
    rel = lambda c: e[c] - e.t0
    g = pd.DataFrame({"verdict": e.verdict, "p_comms": e.p_comms, "n_meters": e.n_group, "latency": e.latency_intervals,
                      "R": e.R, "M": e.M, "sd_O": e.sd_O, "sd_C": e.sd_C, "t0": e.t0,
                      "t_major": rel("t_fill"), "t_all_power": rel("t_fill"), "t_e2": np.inf, "t_e2m": np.inf,
                      "t_resume": rel("t_resume"), "t_fill_study": e.t_fill, "t_resume_study": e.t_resume})
    return e, g


# ------------------------------------------------------------------ routing of a group table
def run_profiles(g, cfg, table, profiles=PROFILES):
    """Per group and profile: route rule, outcome, human time relative to the onset (NaN: no person)."""
    res = {}
    for name in profiles:
        c = P.with_profile(cfg, name)
        rules, outs, hts, urg = [], [], [], []
        for row in g.itertuples():
            if row.verdict not in P.CAUSES:  # MISSED: never detected, no route
                rules.append(None), outs.append("never_detected"), hts.append(np.nan), urg.append(None)
                continue
            rec = P.record_from_values(row.verdict, row.p_comms, row.n_meters, row.latency, row.R, row.M,
                                       row.sd_O, row.sd_C, onset="2016-01-01")
            r = P.route(rec, table, c)
            times = {"t_major": row.t_major, "t_all_power": row.t_all_power, "t_e2": row.t_e2, "t_e2m": row.t_e2m,
                     "t_resume": row.t_resume, "t_clear": getattr(row, "t_clear", 0.0)}  # addendum E; no column: pre-fix
            o, ht = P.outcome(r, times, row.latency)
            rid = P.OUTCOME_RULE.get(o, r["rule"])
            rules.append(r["rule"]), outs.append(o), hts.append(np.nan if ht is None else ht)
            urg.append(None if ht is None else (cfg["rules"][rid]["urgency"] if rid in cfg["rules"]
                                                else cfg["urgency_v1"].get(rid, "immediate")))
        res[name] = pd.DataFrame({"rule": rules, "outcome": outs, "human_rel": hts, "urgency": urg}, index=g.index)
    return res


def episode_metrics(e, res, g):
    """Labelled-episode metrics per profile (M1, M3-M8). e: one row per labelled episode, aligned with g."""
    out = {}
    o_mask, c_mask = (e.cause == "OUTAGE").to_numpy(), (e.cause == "COMMS_FAILURE").to_numpy()
    v1 = res["v1"]
    for name, r in res.items():
        human = r.human_rel.notna().to_numpy()
        never = (r.outcome == "never_detected").to_numpy()
        closed = ~human & ~never
        alarm = r.outcome.isin(HUMAN_IMMEDIATE).to_numpy()
        small = o_mask & (e.n_meters <= 2).to_numpy()
        mis = o_mask & (e.verdict == "COMMS_FAILURE").to_numpy()
        auto_v1 = (v1.outcome == "comms_auto_closed").to_numpy()
        m = {"n_outage": int(o_mask.sum()), "n_comms": int(c_mask.sum()),
             "real_outages_closed_automatically": int((o_mask & closed).sum()),
             "real_outages_closed_automatically_label": M1_LABEL,
             "never_detected_outages": int((o_mask & never).sum()),
             "outage_meters_in_auto_closed_groups": None,
             "missed_outage_rate": wilson((o_mask & ~human).sum(), o_mask.sum()),
             "false_outage_rate": wilson((c_mask & alarm).sum(), c_mask.sum()),
             "comms_routed_to_person": wilson((c_mask & human).sum(), c_mask.sum()),
             "misrouted_outages": {"n": int(mis.sum()), "reached_person": int((mis & human).sum()),
                                   "within_1h": wilson((mis & human & (r.human_rel <= 4).to_numpy()).sum(), mis.sum()),
                                   "time_to_person": hours(r.human_rel[mis])},
             "small_outages_1_2_meters": {"n": int(small.sum()),
                                          "within_1h": wilson((small & (r.human_rel <= 4).to_numpy()).sum(), small.sum()),
                                          "within_2h": wilson((small & (r.human_rel <= 8).to_numpy()).sum(), small.sum()),
                                          "never_reach_person": int((small & ~human).sum()),
                                          "time_to_person": hours(r.human_rel[small])},
             "price": {"comms_v1_auto_now_person_by_G1": int((c_mask & auto_v1 & (r.outcome == "guard_fits_neither")).sum()),
                       "comms_v1_auto_now_person_by_recheck": int((c_mask & auto_v1 & r.outcome.isin(
                           ["comms_unconfirmed_timeout", "e2_no_power"]).to_numpy()).sum()),
                       "outages_caught_by_G1": int((o_mask & (r.outcome == "guard_fits_neither")).sum())},
             "outcomes_outage": r.outcome[o_mask].value_counts().sort_index().to_dict(),
             "outcomes_comms": r.outcome[c_mask].value_counts().sort_index().to_dict()}
        out[name] = m
    return out


def equivalence(e, g, res):
    """H11d: profile cp11_v1_1 vs shahid.cp12.policy(g, True, 1) and profile v1 vs cp12.policy(g, False, None)
    on every matched stored episode: outcome name and human time."""
    from shahid import cp12
    m = e.matched.to_numpy()
    s = pd.DataFrame({"verdict": g.verdict, "n_meters": g.n_meters, "t_fill": g.t_fill_study,
                      "t_resume": g.t_resume_study, "tau": g.t0 + g.latency, "p_comms": g.p_comms})[m]
    out = {}
    for name, args in [("cp11_v1_1", (True, 1)), ("v1", (False, None))]:
        o, ht = cp12.policy(s, *args)
        mine = res[name][m]
        h_mine = (mine.human_rel + g.t0[m]).to_numpy()
        same_o = (o.to_numpy() == mine.outcome.to_numpy())
        same_h = np.isclose(ht.to_numpy(float), h_mine, equal_nan=True)
        out[name] = {"n": int(m.sum()), "outcome_mismatches": int((~same_o).sum()),
                     "human_time_mismatches": int((~same_h).sum())}
    return out


def equality_v1(g, cfg, table):
    """M9: where none of A1, W and G1 fires, the v1.2 route equals version 1's escalate()."""
    c = P.with_profile(cfg, PRIMARY)
    n = bad = 0
    for row in g.itertuples():
        if row.verdict not in P.CAUSES:
            continue
        rec = P.record_from_values(row.verdict, row.p_comms, row.n_meters, row.latency, row.R, row.M, row.sd_O,
                                   row.sd_C)
        r = P.route(rec, table, c)
        if r["rule"] in {"W-watch", "W-outage-watch", "G1-fits-neither", "A1-integrity"}:
            continue
        v1 = explain.escalate(rec, table)
        n += 1
        bad += any(r[k] != v1[k] for k in ("rule", "action", "handled_by"))
    return {"n_compared": n, "mismatches": int(bad)}


def f30_rows(g, k):
    """M10 on stored evidence rows: confident COMMS with u < 0 not flagged by G1, and rows whose own
    unguarded far-side interval [-k sd_O, 0] can produce a posterior >= 0.97."""
    x = g[g.verdict.isin(P.CAUSES) & np.isfinite(g.R) & np.isfinite(g.M)]
    u = np.where(x.M >= 0, x.R, -x.R)
    flagged = np.array([P.fits_neither(R, M, a, b, k) for R, M, a, b in zip(x.R, x.M, x.sd_O, x.sd_C)], bool)
    conf = (x.verdict == "COMMS_FAILURE").to_numpy() & (x.p_comms.to_numpy() >= 1 - BAND)
    grid = np.linspace(-1, 0, 101)[None, :] * k * x.sd_O.to_numpy()[:, None]
    absM = np.abs(x.M.to_numpy())[:, None]
    llr = (stats.t.logpdf(grid, NU, loc=absM, scale=x.sd_C.to_numpy()[:, None])
           - stats.t.logpdf(grid, NU, loc=0, scale=x.sd_O.to_numpy()[:, None]))
    return {"rows": int(len(x)), "confident_comms_u_below_0_unflagged": int((conf & (u < 0) & ~flagged).sum()),
            "rows_with_unguarded_confident_region": int((1 / (1 + np.exp(-llr.max(1))) >= 1 - BAND).sum())}


# ------------------------------------------------------------------ stage B/C tables (when present)
def _table_eval(g, eps, days, cfg, table, profiles):
    """Load metrics (M2) and exact episode metrics of a regenerated table for the given profiles."""
    res = run_profiles(g, cfg, table, profiles)
    load = {}
    for name, r in res.items():
        human = r.human_rel.notna()
        load[name] = {"human_items": poisson(int(human.sum()), days),
                      "immediate_alarms": poisson(int((r.urgency == "immediate").sum()), days),
                      "deferred_reviews": poisson(int((r.urgency == "deferred").sum()), days),
                      "human_items_per_day_by_outcome": {o: c / days for o, c in
                                                         r.outcome[human].value_counts().sort_index().items()},
                      "outage_meters_in_auto_closed_groups": int(g.outage_cells[~human & g.verdict.isin(P.CAUSES)].sum())}
    if not len(eps):  # fault-free family: load metrics only
        return load, {}
    ep_res = {}
    pos = {(s, i): j for j, (s, i) in enumerate(zip(g.seed, g.matched_episode)) if i >= 0}
    idx = [pos.get((s, i)) for s, i in zip(eps.seed, eps.episode_id)]
    rows = pd.DataFrame([g.iloc[j] if j is not None else pd.Series({"verdict": "MISSED"}) for j in idx]).reset_index(drop=True)
    e = eps.reset_index(drop=True).assign(verdict=rows.verdict.to_numpy())
    for name, r in res.items():
        rr = pd.DataFrame([r.iloc[j] if j is not None else pd.Series({"rule": None, "outcome": "never_detected",
                           "human_rel": np.nan, "urgency": None}) for j in idx]).reset_index(drop=True)
        ep_res[name] = rr
    return load, (episode_metrics(e, ep_res, rows) if len(e) else {})


def table_metrics(fam, cfg, table):
    """A regenerated table: cross-check, load and episode metrics; v1_2m bounds while t_e2m is missing."""
    g = pd.read_parquet(OUT / f"groups__{fam}.parquet")
    eps = pd.read_parquet(OUT / f"episodes__{fam}.parquet")
    days = float(json.load(open(OUT / "groups_manifest.json"))["families"][fam]["transformer_days"])
    xc = cross_check(fam, g, days)
    exact = "t_e2m" in g
    load, em = _table_eval(g if exact else g.assign(t_e2m=g.t_e2), eps, days, cfg, table, PROFILES)
    bounds = {"t_e2m": "exact"}
    n_bounded = 0 if exact else int((np.isfinite(g.t_e2) & (g.n_meters >= 3)).sum())
    if not exact and not n_bounded:
        bounds = {"t_e2m": "exact: no group of 3+ meters has an any-meter E2 time", "n_groups_bounded": 0}
    if n_bounded:  # addendum D item 3: majority E2 equals any-meter E2 for groups of 1-2 meters
        lo = g.assign(t_e2m=np.where(g.n_meters <= 2, g.t_e2, np.inf))
        ll, el = _table_eval(lo, eps, days, cfg, table, ["v1", *WATCH_H])  # v1: the price reference
        bounds = {"t_e2m": "bounded until `python -m shahid.p11_policy refill`: profiles.v1_2m* use E2 as in v1_2 "
                           "for groups of 3+ meters with an any-meter E2 time (upper bound on human items and "
                           "false outage alarms); `lower` uses no E2 for them",
                  "n_groups_bounded": n_bounded,
                  "lower": {p: {"human_items_per_transformer_day": ll[p]["human_items"]["per_day"],
                                "false_outage_rate": el[p]["false_outage_rate"]["rate"] if el else None,
                                "missed_outage_rate": el[p]["missed_outage_rate"]["rate"] if el else None,
                                "real_outages_closed_automatically": el[p]["real_outages_closed_automatically"] if el else 0}
                            for p in WATCH_H}}
    return days, load, em, xc, bounds


def watch_curve(em, load=None):
    """Addendum D: 1-2-meter watch length against load and time to a person for small outages. Not selected."""
    out = []
    for p, h in WATCH_H.items():
        s = em[p]["small_outages_1_2_meters"] if em else None
        out.append({"watch_h": h, "profile": p, "selected": False,
                    "human_items_per_transformer_day": None if load is None else load[p]["human_items"]["per_day"],
                    "small_outages_time_to_person": s["time_to_person"] if s else None,
                    "small_within_1h": s["within_1h"]["rate"] if s else None,
                    "small_within_2h": s["within_2h"]["rate"] if s else None,
                    "small_never_reach_person": s["never_reach_person"] if s else None})
    return out


def cross_check(fam, g, days):
    """Protocol 11 section 5, required before a regenerated table is used: the stored v1 verdicts of the
    matched episodes are reproduced, and on the spent grids' fault-free seeds the study rows of
    shahid/p2eval.py reproduce P2C-04 (results/p2/confirm.json)."""
    out = {}
    p = REC / f"{fam}__episodes.parquet"
    if p.exists():
        e = pd.read_parquet(p).query("method == 'bayes' and verdict != 'MISSED'")
        stored_v = dict(zip(zip(e.seed, e.episode_id), e.verdict))
        m = g[g.matched_episode >= 0]
        mine = dict(zip(zip(m.seed, m.matched_episode), m.verdict))
        keys = set(stored_v) | set(mine)
        out["stored_v1_verdicts"] = {"n": len(keys), "mismatches": int(sum(stored_v.get(k) != mine.get(k) for k in keys))}
    if fam.startswith("conf_") and fam.endswith("_ff"):
        from shahid import p2eval as E2
        ref = json.load(open("results/p2/confirm.json"))[fam.split("_")[1]]["gate"]["ff_1pct"]
        x = g[g.verdict.isin(P.CAUSES)].reset_index(drop=True)
        gg = pd.DataFrame({"t0": x.t0, "t_fill": x.t_fill_study, "t_resume": x.t_resume_study, "n_meters": x.n_meters})
        d = pd.DataFrame({"verdict": x.verdict, "lead": (x.latency - E2.K).astype(int), "p_comms": x.p_comms})
        for row, gate, esc in [("v1", False, False), ("v1+gate-escalate", True, True)]:
            o, _ = E2.policy(gg, d, gate, esc)
            val = float(np.isin(o, list(E2.HUMAN)).sum() / days)
            want = ref[row]["human_items_per_transformer_day"]
            out[f"p2c04_{row}"] = {"regenerated": val, "published": want, "match": bool(abs(val - want) < 1e-9)}
    return out


# ------------------------------------------------------------------ stage A + tables -> policy_eval.json
def evaluate_all():
    cfg, table = P.load_config(), P.load_table()
    k = cfg["guard"]["k"]
    fams, all_g = {}, []
    for fam, role in ROLES.items():
        e, g = stored(fam)
        res = run_profiles(g, cfg, table)
        em = episode_metrics(e, res, g)
        all_g.append(g)
        fam_out = {"role": role, "stage": "A (stored records)", "label": LABEL, "weeks": "all",
                   "human_items_per_transformer_day": None,
                   "human_items_note": "needs unlabelled groups, not stored: stage B table",
                   **{kk: em[PRIMARY][kk] for kk in ("real_outages_closed_automatically",
                                                     "real_outages_closed_automatically_label",
                                                     "never_detected_outages", "outage_meters_in_auto_closed_groups")},
                   "false_outage_rate": em[PRIMARY]["false_outage_rate"]["rate"],
                   "missed_outage_rate": em[PRIMARY]["missed_outage_rate"]["rate"],
                   "detector_v1": {kk: evaluate.rates(e)[kk] for kk in ("false_outage_rate", "missed_outage_rate",
                                                                       "abstention_rate")},
                   "recheck_curve": recheck_curve(em), "watch_curve": watch_curve(em),
                   "v1_2m_note": "stage A holds no energies: v1_2m equals v1_2 here",
                   "profiles": em, "equivalence": equivalence(e, g, res), "equality_v1": equality_v1(g, cfg, table),
                   "even_n_note": "median t_fill: exact for odd n; for even n closures are upper bounds"}
        fams[fam] = fam_out
    man = OUT / "groups_manifest.json"
    if man.exists():
        for fam in json.load(open(man))["families"]:
            days, load, em, xc, bounds = table_metrics(fam, cfg, table)
            fams[f"{fam}/table"] = {"role": "development-only" if not fam.startswith("var_") else "partly new",
                                    "stage": "B/C (regenerated table)", "label": LABEL, "transformer_days": days,
                                    "cross_check": xc,
                                    "human_items_per_transformer_day": load[PRIMARY]["human_items"]["per_day"],
                                    "real_outages_closed_automatically": em[PRIMARY]["real_outages_closed_automatically"] if em else 0,
                                    "real_outages_closed_automatically_label": M1_LABEL,
                                    "false_outage_rate": em[PRIMARY]["false_outage_rate"]["rate"] if em else None,
                                    "missed_outage_rate": em[PRIMARY]["missed_outage_rate"]["rate"] if em else None,
                                    "recheck_curve": recheck_curve(em, load), "watch_curve": watch_curve(em, load),
                                    "v1_2m_label": V12M_LABEL, "v1_2m_bounds": bounds, "load": load, "profiles": em}
    allg = pd.concat(all_g, ignore_index=True)
    res = {"stamp": stamp({"protocol": "docs/process/protocols/11_policy_v1_2.md", "profiles": PROFILES,
                           "primary": PRIMARY, "config_hash": config_hash(cfg), "families": list(ROLES)},
                          "python -m shahid.p11_policy"),
           "label": LABEL, "primary_profile": PRIMARY, "guard_k": k, "guard_k_source": cfg["guard"]["k_source"],
           "e2_note": E2_NOTE, "promise_human_items_per_transformer_day": 1.93,
           "guard_bound": {"boundary_sup_posterior": {str(kk): boundary_sup(kk) for kk in K_GRID}},
           "f30_rows": f30_rows(allg, k), "families": fams}
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "policy_eval.json", res)
    print(json.dumps({f: {kk: v.get(kk) for kk in ("real_outages_closed_automatically", "missed_outage_rate",
                                                     "false_outage_rate")} for f, v in fams.items()}, indent=1))
    print("f30_rows", res["f30_rows"])


# ------------------------------------------------------------------ stages B and C (heavy; scheduled)
VARIANT_GRIDS = {"urban6s1": "1-LV-urban6--1-sw", "rural2s1": "1-LV-rural2--1-sw"}


def jobs_stage_b(names=None):
    """family -> (list of (seed, cfg), fit_cfg, fit mode), reusing the original definitions."""
    from shahid import p2_confirm, records
    fams = records.families()
    out = {f: fams[f] for f in ["ff_semiurb5", "feeder_semiurb5", "cp5", "ff_urban6", "feeder_urban6",
                                "cp7_heldout_urban6", "cp6_unmetered_profile_10.0kw"]}
    for short, grid in p2_confirm.GRIDS.items():
        cf = p2_confirm.families(short, grid)
        fit = p2_confirm.base(grid, 1)
        out[f"conf_{short}_ff"] = ([x for x in cf[f"conf_{short}_ff"] if x[0] in p2_confirm.FFX], fit, "refit")
        out[f"conf_{short}_feeder"] = (cf[f"conf_{short}_feeder"], fit, "refit")
    return {k: v for k, v in out.items() if not names or k in names}


def jobs_stage_c():
    from shahid import p2_confirm, records
    out = {}
    for short, grid in VARIANT_GRIDS.items():
        base = lambda s, extra=None: p2_confirm.base(grid, s, extra)
        out[f"var_{short}_events"] = ([(s, p2_confirm.eps(grid, s)) for s in (911, 912, 913)], base(1), "refit")
        out[f"var_{short}_ff"] = ([(s, base(s)) for s in (914, 915)], base(1), "refit")
        out[f"var_{short}_feeder"] = ([(s, base(s, {"events": records.feeder_events(grid, s)})) for s in (916, 917)],
                                      base(1), "refit")
    return out


def group_rows(inp, fitted, thr, cfg):
    """Frozen v1 decisions of every silent group plus its delivery times (observed data only)."""
    from shahid import detect
    index, meters, E, A, T = detect.arrays(inp)
    v = detect.decide_table(detect.evidence_table(inp, fitted), "bayes", {**fitted, **thr})
    W, mi = cfg["recheck"]["after_intervals"], {m: i for i, m in enumerate(meters)}
    rows = []
    for x in v.itertuples():
        t0 = int((x.onset - index[0]) / detect.STEP)
        g = np.array([mi[m] for m in x.meters])
        arr = np.full((W, len(g)), np.inf)
        en = np.full((W, len(g)), np.nan)
        h = min(W, len(T) - t0)
        arr[:h], en[:h] = A[t0:t0 + h, g] - t0, E[t0:t0 + h, g]
        t = P.backlog_times(arr, en, cfg)
        rows.append({"onset": x.onset, "t0": t0, "n_meters": len(g), "meters": list(x.meters), "verdict": x.verdict,
                     "p_comms": x.p_comms, "latency": x.latency_intervals, "R": x.R, "M": x.M, "sd_O": x.sd_O,
                     "sd_C": x.sd_C, "t_major": t["t_major"], "t_all_power": t["t_all_power"], "t_e2": t["t_e2"],
                     "t_e2m": t["t_e2m"], "t_clear": t["t_clear"],
                     "t_resume": t["t_resume"], "t_fill_study": float(np.median(A[t0, g])),
                     "t_resume_study": float(np.median(A[t0:t0 + 400, g].min(0)))})
    return pd.DataFrame(rows), len(T) / 96


def build_family(args):
    """One family: simulate each seed, run frozen v1, store groups and (evaluation side) labels."""
    name, (sims, fit_cfg, mode) = args
    os.environ["SHAHID_SERIAL"] = "1"
    from shahid import records, scenario
    from shahid.cp5_compare import inputs_of, split_of
    cfg = P.load_config()
    fitted, thr = records.fitted_for(fit_cfg, mode)
    gs, es, days = [], [], 0.0
    for seed, sc in sims:
        sim = scenario.simulate(sc)
        g, d = group_rows(inputs_of(sim), fitted, thr["bayes"], cfg)
        days += d
        lab = sim["labels"]  # evaluation side, after the decisions above
        ep = lab["episodes"]
        ep = ep[ep.cause.isin(["OUTAGE", "COMMS_FAILURE"])].reset_index(drop=True) if "cause" in ep else ep.iloc[:0]
        g["truth"] = evaluate.truth_of_groups(g, lab["cells"]) if len(g) else []
        oc = lab["cells"][lab["cells"].cause == "OUTAGE"]
        cells = set(zip(oc.interval_start, oc.meter_id.astype(str)))
        g["outage_cells"] = [sum((o, m) in cells for m in ms) for o, ms in zip(g.onset, g.meters)]
        g["matched_episode"] = -1
        if len(ep) and len(g):
            for i, j in enumerate(evaluate.match_episodes(g, ep)):
                if j >= 0:
                    g.at[j, "matched_episode"] = int(ep.episode_id.iloc[i])
        g = g.assign(seed=seed, week=split_of(g.onset) if len(g) else [])
        gs.append(g.drop(columns=["meters"]))
        if len(ep):
            es.append(pd.DataFrame({"seed": seed, "episode_id": ep.episode_id, "cause": ep.cause,
                                    "n_meters": ep.n_meters, "start": ep.start, "week": split_of(ep.start)}))
    G = pd.concat(gs, ignore_index=True)
    Ep = pd.concat(es, ignore_index=True) if es else pd.DataFrame(columns=["seed", "episode_id", "cause", "n_meters",
                                                                          "start", "week"])
    OUT.mkdir(parents=True, exist_ok=True)
    G.to_parquet(OUT / f"groups__{name}.parquet")
    Ep.to_parquet(OUT / f"episodes__{name}.parquet")
    return name, {"seeds": [s for s, _ in sims], "transformer_days": days, "fit_mode": mode,
                  "config_hash": config_hash([c for _, c in sims])}


def build(jobs, plan):
    if plan:
        for f, (sims, _, mode) in jobs.items():
            print(f, "seeds", [s for s, _ in sims], "grid", sims[0][1]["world"]["grid"], "fit", mode)
        return
    from shahid.world import MAX_WORKERS
    man_path = OUT / "groups_manifest.json"
    man = json.load(open(man_path)) if man_path.exists() else {"families": {}}
    # shortcut: parallel families on a world not yet in cache/ race on its truth_*.npz (world.build_world writes
    # without a lock; stage C's first run failed with BadZipFile): build one family per new world first, then the rest
    with ProcessPoolExecutor(max(1, min(MAX_WORKERS, len(jobs)))) as ex:
        for name, meta in ex.map(build_family, jobs.items()):
            man["families"][name] = meta
            print("built", name, meta, flush=True)
    man["stamp"] = stamp({"families": sorted(man["families"])}, "python -m shahid.p11_policy " + " ".join(sys.argv[1:]))
    man["label"] = LABEL
    write_json(man_path, man)


def refill_family(args):
    """Addendum D item 3: add the majority E2 time (t_e2m) to a stage B table. Re-simulates the family's
    seeds (same configs, cached worlds), recomputes only the groups of 3+ meters with an any-meter E2 time,
    and stops if the recomputed any-meter time differs from the stored one. Observed data only."""
    name, (sims, _, _) = args
    os.environ["SHAHID_SERIAL"] = "1"
    from shahid import detect, scenario
    from shahid.cp5_compare import inputs_of
    cfg = P.load_config()
    path = OUT / f"groups__{name}.parquet"
    g = pd.read_parquet(path)
    need = (np.isfinite(g.t_e2) & (g.n_meters >= 3)).to_numpy() if "t_e2m" not in g else np.zeros(len(g), bool)
    if "t_clear" not in g:  # addendum E: every group needs its clear time
        need = np.ones(len(g), bool)
    t_e2m = g.t_e2m.to_numpy(float).copy() if "t_e2m" in g else (
        np.where(np.isfinite(g.t_e2) & (g.n_meters <= 2), g.t_e2, np.inf))
    t_clear = g.t_clear.to_numpy(float).copy() if "t_clear" in g else np.zeros(len(g))
    W, bad = cfg["recheck"]["after_intervals"], 0
    for seed, sc in sims:
        rows = np.flatnonzero(need & (g.seed == seed).to_numpy())
        if not len(rows):
            continue
        _, _, E, A, T = detect.arrays(inputs_of(scenario.simulate(sc)))
        groups = detect.silent_groups(A, detect.DEFAULTS["K"])
        for i in rows:
            t0 = int(g.t0.iloc[i])
            idx = groups[t0]
            h = min(W, len(T) - t0)
            arr, en = np.full((W, len(idx)), np.inf), np.full((W, len(idx)), np.nan)
            arr[:h], en[:h] = A[t0:t0 + h, idx] - t0, E[t0:t0 + h, idx]
            t = P.backlog_times(arr, en, cfg)
            bad += (len(idx) != g.n_meters.iloc[i]) or (t["t_e2"] != g.t_e2.iloc[i])
            t_e2m[i], t_clear[i] = t["t_e2m"], t["t_clear"]
    if bad:
        raise SystemExit(f"{name}: {bad} recomputed groups differ from the stored table: refill stopped, table unchanged")
    g.assign(t_e2m=t_e2m, t_clear=t_clear).to_parquet(path)
    return name, int(need.sum())


def refill(plan, force=False):
    """Tables that already carry t_e2m and t_clear are skipped unless `force`; the manifest stamp is always
    refreshed (the manifest is this command's output)."""
    man_path = OUT / "groups_manifest.json"
    man = json.load(open(man_path))
    todo = {}
    for f in man["families"]:
        g = pd.read_parquet(OUT / f"groups__{f}.parquet")
        if force or "t_e2m" not in g or "t_clear" not in g:
            todo[f] = len(g) if force or "t_clear" not in g else int((np.isfinite(g.t_e2) & (g.n_meters >= 3)).sum())
    jobs = {f: j for f, j in {**jobs_stage_b(), **jobs_stage_c()}.items() if f in todo}
    if plan:
        for f, (sims, _, _) in jobs.items():
            print(f, "groups to recompute", todo[f], "seeds", [s for s, _ in sims])
        return
    from shahid.world import MAX_WORKERS
    with ProcessPoolExecutor(max(1, min(MAX_WORKERS, len(jobs)))) as ex:
        for name, k in ex.map(refill_family, jobs.items()):
            man["families"][name]["t_e2m"] = f"refilled ({k} groups recomputed)"
            print("refilled", name, k, flush=True)
    man["refill_stamp"] = man["stamp"] = stamp({"families": sorted(man["families"])},
                                               "python -m shahid.p11_policy refill" + (" --force" if force else ""))
    write_json(man_path, man)


def select_k():
    """Rule S1 (protocol 11 section 3.2): smallest k in K_GRID whose G1 firing rate on every detected silent
    group of ff_semiurb5, validation week (week mod 4 = 2), is at most 0.01; else the largest. Fault-free
    development data only; no label column is read."""
    g = pd.read_parquet(OUT / "groups__ff_semiurb5.parquet", columns=["verdict", "R", "M", "sd_O", "sd_C", "week"])
    g = g[(g.week == 2) & g.verdict.isin(P.CAUSES)]
    rates = {k: float(np.mean([P.fits_neither(R, M, a, b, k) for R, M, a, b in zip(g.R, g.M, g.sd_O, g.sd_C)]))
             for k in K_GRID}
    ok = [k for k in K_GRID if rates[k] <= 0.01 and boundary_sup(k) < 1 - BAND]
    k = min(ok) if ok else max(K_GRID)
    write_json(OUT / "guard_select.json", {
        "stamp": stamp({"grid": K_GRID, "alpha": 0.01, "data": "ff_semiurb5 week 2"}, "python -m shahid.p11_policy select"),
        "label": "development, selection data; SIMULATED", "n_groups": int(len(g)), "firing_rate": rates,
        "boundary_sup_posterior": {k_: boundary_sup(k_) for k_ in K_GRID}, "chosen_k": k})
    print("rule S1: firing rates", rates, "-> k =", k, "(write it into configs/policy_v1_2.yaml, then evaluate)")


def main(argv):
    plan = "--plan" in argv
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        return evaluate_all()
    if args[0] == "build":
        return build(jobs_stage_b(args[1:]), plan)
    if args[0] == "variants":
        return build(jobs_stage_c(), plan)
    if args[0] == "refill":
        return refill(plan, "--force" in argv)
    if args[0] == "select":
        return select_k()
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
