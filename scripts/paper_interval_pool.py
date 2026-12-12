"""Pools version 1's stored results by reading interval over rural2 and semiurb4 (post hoc, SIMULATED).
Run from the repository root: python -I scripts/paper_interval_pool.py -> results/paper/interval_pooled.json"""
import json, sys
sys.path.insert(0, ".")
from shahid.stamp import stamp

src = json.load(open("results/p2/confirm.json"))["p2"]
out = {"stamp": stamp({"inputs": ["results/p2/confirm.json"]}, "python -I scripts/paper_interval_pool.py")}
for key in ("15", "30", "60", "15_offsets"):
    r = [src[f"{g}_v1_{key}"]["all"] for g in ("rural2", "semiurb4")]
    no, nc = sum(x["n_outage"] for x in r), sum(x["n_comms"] for x in r)
    out[key] = {"n_outage": no, "n_comms": nc,
                "coverage": sum((1 - x["abstention_rate"]) * (x["n_outage"] + x["n_comms"]) for x in r) / (no + nc),
                "false_outage_rate": sum(x["false_outage_rate"] * x["n_comms"] for x in r) / nc,
                "missed_outage_rate": sum(x["missed_outage_rate"] * x["n_outage"] for x in r) / no}
json.dump(out, open("results/paper/interval_pooled.json", "w"), indent=1)
print(json.dumps(out, indent=1))
