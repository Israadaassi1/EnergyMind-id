"""Pools the one-time runs of scripts/paper_robust_balance.py over the four networks (protocol 17, SIMULATED).
Run from the repository root: python -I scripts/paper_robust_pool.py -> results/paper/robust_pooled.json"""
import json
import sys

sys.path.insert(0, ".")
import numpy as np
import pandas as pd

from scripts.paper_robust_balance import CONFIRM, OUT, summary
from shahid.stamp import stamp

tabs, ff = [], {"v1": [0, 0.0], "robust": [0, 0.0]}
per_net = {}
for net in CONFIRM:
    d = json.load(open(OUT / f"robust_{net}.json"))
    per_net[net] = {f: {v: {k: r[k] for k in ("coverage", "missed_outage_rate", "false_outage_rate")} for v, r in x.items()}
                    for f, x in d["summary"].items()}
    tabs.append(pd.read_parquet(OUT / f"robust_{net}_events.parquet").assign(net=net))
    for v, r in d["fault_free"].items():
        ff[v][0] += r["outage_verdicts"]
        ff[v][1] += r["meter_days"]
tab = pd.concat(tabs, ignore_index=True)
tab["seed"] = tab.net + "_" + tab.seed.astype(str)  # a draw is one network, one event seed, one random map
s = summary(tab)
# paired bootstrap over events (nominal and single-run families) of robust minus version 1
rng = np.random.default_rng(17)
for fam in s:
    w = tab[(tab.family == fam) & (tab.cause == "OUTAGE")].copy()
    w["miss"] = w.verdict.isin(["COMMS_FAILURE", "MISSED"]).astype(float)
    key = ["net", "seed", "episode_id"]
    p = w.pivot_table(index=key, columns="variant", values="miss", aggfunc="mean")  # mean over map draws
    d = (p.robust - p.v1).to_numpy()
    b = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    s[fam]["missed_difference"] = {"robust_minus_v1": float(d.mean()), "ci95": [float(np.quantile(b, q)) for q in (0.025, 0.975)]}
rate = {v: {"outage_verdicts": k, "meter_days": m, "per_meter_day": k / m} for v, (k, m) in ff.items()}
ok = all(s[f]["robust"]["missed_outage_rate"] <= 0.05 and s[f]["robust"]["false_outage_rate"] <= 0.05 for f in s)
out = {"stamp": stamp({"inputs": [f"results/paper/robust_{n}.json" for n in CONFIRM]}, "python -I scripts/paper_robust_pool.py"),
       "summary": s, "per_network": per_net, "fault_free": rate,
       "rule": {"every_family_inside_both_limits": ok, "fault_free_at_most_0.001": rate["robust"]["per_meter_day"] <= 0.001,
                "supported": bool(ok and rate["robust"]["per_meter_day"] <= 0.001)}}
json.dump(out, open(OUT / "robust_pooled.json", "w"), indent=1)
for f in s:
    for v in ("v1", "robust"):
        r = s[f][v]
        print(f"{f:13s} {v:7s} n={r['n_outage']}/{r['n_comms']} cov={r['coverage']:.3f} recO={r['outage_recall']:.3f} recC={r['comms_recall']:.3f} "
              f"missed={r['missed_k']} {r['missed_outage_rate']:.4f} [{r['missed_wilson95'][0]:.3f}-{r['missed_wilson95'][1]:.3f}] "
              f"false={r['false_k']} {r['false_outage_rate']:.4f} draws_over={r.get('draws_breaking_a_limit')}/{r.get('draws')} lat={r['latency_median']}")
    print("   diff", s[f]["missed_difference"])
print(rate, out["rule"])
# what happens to version 1's wrong and correct outcomes
k = ["net", "seed", "draw", "family", "episode_id", "cause"]
p = tab.pivot_table(index=k, columns="variant", values="verdict", aggfunc="first").reset_index()
wrong = ((p.cause == "OUTAGE") & p.v1.isin(["COMMS_FAILURE", "MISSED"])) | ((p.cause == "COMMS_FAILURE") & (p.v1 == "OUTAGE"))
hard = p.family.isin(["theft_5kW", "theft_10kW", "missing_3", "foreign_3"])
out["wrong_outcomes_of_v1_that_become_abstentions"] = float((p[wrong & hard].robust == "UNCERTAIN").mean())
out["correct_verdicts_of_v1_given_up_by_family"] = {f: float((x.robust == "UNCERTAIN").mean()) for f, x in p[p.v1 == p.cause].groupby("family")}
json.dump(out, open(OUT / "robust_pooled.json", "w"), indent=1)
