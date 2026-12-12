"""Pools version 1's stored results by reading interval over rural2 and semiurb4 (post hoc, SIMULATED).
Run from the repository root: python -I scripts/paper_interval_pool.py -> results/paper/interval_pooled.json"""
import json
import sys

sys.path.insert(0, ".")
from shahid.stamp import stamp, write_json

src = json.load(open("results/p2/confirm.json"))["p2"]
out = {"stamp": stamp({"source": "results/p2/confirm.json", "grids": ["rural2", "semiurb4"]},
                      "python -I scripts/paper_interval_pool.py")}
for key in ("15", "30", "60", "15_offsets"):
    r = [src[f"{g}_v1_{key}"]["all"] for g in ("rural2", "semiurb4")]
    no, nc = sum(x["n_outage"] for x in r), sum(x["n_comms"] for x in r)
    out[key] = {"n_outage": no, "n_comms": nc,
                "coverage": sum((1 - x["abstention_rate"]) * (x["n_outage"] + x["n_comms"]) for x in r) / (no + nc),
                "false_outage_rate": sum(x["false_outage_rate"] * x["n_comms"] for x in r) / nc,
                "missed_outage_rate": sum(x["missed_outage_rate"] * x["n_outage"] for x in r) / no}
write_json("results/paper/interval_pooled.json", out)
print(json.dumps(out, indent=1))
