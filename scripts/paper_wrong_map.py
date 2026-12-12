"""Wrong customer-to-transformer map test for the research paper (post hoc, development data only, SIMULATED). Usage from the repository root: python -I scripts/paper_wrong_map.py . omitted 3 0"""
import sys, json, time
import numpy as np, pandas as pd
REPO = sys.argv[1]; MODE = sys.argv[2]; K = int(sys.argv[3]); SEED = int(sys.argv[4])
sys.path.insert(0, REPO)
import os; os.chdir(REPO)
from shahid import detect, evaluate
fp = json.load(open("results/detector_params.json"))
P = {**fp["fitted"], **fp["thresholds"]["bayes"]}
D = "dataset/episodes_semiurb5_seed101"
inp = detect.load_inputs(D)
labels = {"episodes": pd.read_parquet(f"{D}/labels/episodes.parquet"), "cells": pd.read_parquet(f"{D}/labels/cells.parquet")}
rng = np.random.default_rng(SEED)
ids = sorted(inp["meters"].meter_id.astype(str))
if MODE == "omitted" and K:
    drop = set(rng.choice(ids, K, replace=False))
    for k in ("readings", "meters", "zones"):
        inp[k] = inp[k][~inp[k].meter_id.astype(str).isin(drop)]
    ep = labels["episodes"].copy()
    keep = []
    for i, e in ep.iterrows():
        m = [x for x in json.loads(e.meters) if f"m{x:03d}" not in drop]
        ep.at[i, "meters"] = json.dumps(m); keep.append(len(m) > 0)
    labels["episodes"] = ep[keep]
elif MODE == "foreign" and K:
    src = rng.choice(ids, K, replace=False)
    shift = pd.Timedelta(days=7)
    add_r, add_m, add_z = [], [], []
    for j, s in enumerate(src):
        new = f"m{900 + j:03d}"
        r = inp["readings"][inp["readings"].meter_id.astype(str) == s].copy()
        r["interval_start"] += shift; r["arrival_ts"] += shift; r["meter_id"] = new
        t_end = inp["trafo"].interval_start.max()
        add_r.append(r[r.interval_start <= t_end])
        m = inp["meters"][inp["meters"].meter_id.astype(str) == s].copy(); m["meter_id"] = new; add_m.append(m)
        z = inp["zones"][inp["zones"].meter_id.astype(str) == s].copy(); z["meter_id"] = new; add_z.append(z)
    inp["readings"] = pd.concat([inp["readings"], *add_r], ignore_index=True)
    inp["meters"] = pd.concat([inp["meters"], *add_m], ignore_index=True)
    inp["zones"] = pd.concat([inp["zones"], *add_z], ignore_index=True)
t = time.time()
v = detect.detect(inp, P, "bayes", True)
tab = evaluate.episode_table(v, labels)
r = evaluate.rates(tab)
out = {"mode": MODE, "k": K, "seed": SEED, "secs": round(time.time() - t, 1), **{k: r[k] for k in
       ("n_outage", "n_comms", "abstention_rate", "false_outage_rate", "missed_outage_rate", "outage_recall", "accuracy_when_decided")},
       "n_false_outage": int(((tab.cause == "COMMS_FAILURE") & (tab.verdict == "OUTAGE")).sum()),
       "n_missed": int(((tab.cause == "OUTAGE") & tab.verdict.isin(["COMMS_FAILURE", "MISSED"])).sum())}
print(json.dumps(out))
