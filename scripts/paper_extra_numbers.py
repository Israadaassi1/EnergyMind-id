"""Numbers quoted in the research paper that no earlier result file stores (post hoc, SIMULATED).
Run from the repository root: python -I scripts/paper_extra_numbers.py  -> results/paper/extra_numbers.json"""
import json, sys
sys.path.insert(0, ".")
import pandas as pd
from shahid.evaluate import wilson
from shahid.stamp import stamp
out = {"stamp": stamp({"inputs": ["results/cp7/heldout_urban6_episodes.parquet", "results/paper/map_error_runs.jsonl"]},
                     "python -I scripts/paper_extra_numbers.py")}
d = pd.read_parquet("results/cp7/heldout_urban6_episodes.parquet")
dec = d[(d.method == "bayes") & d.verdict.isin(["OUTAGE", "COMMS_FAILURE"])]
out["heldout_latency"] = {"decided": int(len(dec)), "share_at_2": round(float((dec.latency_intervals == 2).mean()), 3),
                          "median": float(dec.latency_intervals.median()), "p90": float(dec.latency_intervals.quantile(0.9)),
                          "max": float(dec.latency_intervals.max())}
# confirmatory runs, counts from ledger rows P2C-01, P14-15, P14-16 (test weeks: 108 outages, 156 comms failures)
for name, dec_n, missed in (("rural2", 177, 1), ("semiurb4", 139, 0)):
    out[f"wilson_{name}"] = {"coverage": [round(x, 3) for x in wilson(dec_n, 264)],
                             "false_outage": [round(x, 3) for x in wilson(0, 156)],
                             "missed_outage": [round(x, 3) for x in wilson(missed, 108)]}
rows = [json.loads(l) for l in open("results/paper/map_error_runs.jsonl")]
summ = {}
for mode in ("omitted", "foreign"):
    for k in (1, 3, 5, 10):
        r = [x for x in rows if x["mode"] == mode and x["k"] == k]
        summ[f"{mode}_{k}"] = {
            "false_outage_pooled": round(sum(x["n_false_outage"] for x in r) / sum(x["n_comms"] for x in r), 3),
            "false_outage_worst": round(max(x["false_outage_rate"] for x in r), 3),
            "missed_pooled": round(sum(x["n_missed"] for x in r) / sum(x["n_outage"] for x in r), 3),
            "missed_worst": round(max(x["missed_outage_rate"] for x in r), 3),
            "missed_median": round(sorted(x["missed_outage_rate"] for x in r)[len(r) // 2 - 1:len(r) // 2 + 1][0] / 2
                                   + sorted(x["missed_outage_rate"] for x in r)[len(r) // 2] / 2, 3),
            "accuracy_mean": round(sum(x["accuracy_when_decided"] for x in r) / len(r), 3),
            "accuracy_worst": round(min(x["accuracy_when_decided"] for x in r), 3),
            "draws_breaking_a_limit": sum(x["missed_outage_rate"] > 0.05 or x["false_outage_rate"] > 0.05 for x in r)}
out["map_error"] = summ
json.dump(out, open("results/paper/extra_numbers.json", "w"), indent=1)
print(json.dumps(out, indent=1))
