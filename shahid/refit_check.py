"""Read-only refit of detector v1's fitted parameters (audit I-06). SIMULATED (SimBench).

`python -m shahid.cp5_compare`, the fit command in models/MANIFEST.yaml, re-selects the thresholds and rewrites the
stamped files results/cp5_compare.json and results/detector_params.json. This command refits without touching them:
it runs the same fit as cp5_compare (the same baseline world, configs/baseline.yaml, and the same training rows,
weeks 0 and 1 of every 4, through shahid.detect.fit), writes the refit to results/local/refit/ (or --out, which may
not lie in the repository outside results/local/), and compares it with the "fitted" block of the stored file. The
thresholds are not re-selected (that is cp5_compare's evaluation); the frozen detector is never changed (I1, D4). The
parameters set by hand (t_df, prior_comms, ...: models/cards/detector_v1.md) come out of detect.fit's defaults, so the
comparison shows they are reproduced, not that they were fitted.

Exact equality is expected on the reference laptop; on another machine the power flow's floats may differ in the
last bits (docs/REPRODUCE.md), so a relative tolerance is reported too. Nothing here is a result or a claim.
Run: python -m shahid.refit_check [--out DIR]     exit 0 when the refit equals the stored values within tolerance.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STORED = ROOT / "results" / "detector_params.json"
OUT = ROOT / "results" / "local" / "refit"
REL_TOL, ABS_TOL = 1e-9, 1e-12


def _plain(x):
    """JSON-plain values, as write_json stores them (numpy scalars and arrays to Python)."""
    return json.loads(json.dumps(x, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))


def differences(stored, refit, path="", exact=True):
    """Paths where refit differs from stored: exactly (exact=True) or beyond the relative tolerance."""
    if isinstance(stored, dict) and isinstance(refit, dict):
        out = [f"{path}.{k}" if path else k for k in sorted(set(stored) ^ set(refit))]
        for k in sorted(set(stored) & set(refit)):
            out += differences(stored[k], refit[k], f"{path}.{k}" if path else k, exact)
        return out
    if isinstance(stored, list) and isinstance(refit, list):
        if len(stored) != len(refit):
            return [path]
        return [d for i, (a, b) in enumerate(zip(stored, refit)) for d in differences(a, b, f"{path}[{i}]", exact)]
    num = (int, float)
    if isinstance(stored, num) and isinstance(refit, num) and not isinstance(stored, bool) and not isinstance(refit, bool):
        same = stored == refit if exact else math.isclose(stored, refit, rel_tol=REL_TOL, abs_tol=ABS_TOL)
        return [] if same else [path]
    return [] if stored == refit and type(stored) is type(refit) else [path]


def out_dir(p):
    """The output folder: inside results/local/ or outside the repository; anything else in the repository
    (stamped results/, proposal/, dataset/, the code) is refused (I1, I7)."""
    d = Path(p).resolve()
    root, loc = ROOT.resolve(), (ROOT / "results" / "local").resolve()
    if d.is_relative_to(root) and not d.is_relative_to(loc):
        raise ValueError(f"{d}: refused, inside the repository only results/local/ may be written (I1, I7)")
    return d


def refit():
    """detect.fit on the baseline world and training rows of cp5_compare.main (same code path, nothing selected)."""
    from shahid import detect, scenario
    from shahid.cp5_compare import CFG, inputs_of
    base = scenario.simulate(scenario.load_cfg(CFG["baseline_config"]))
    rows = np.arange(len(base["observed"]["transformer"]))
    return _plain(detect.fit(inputs_of(base), rows[np.isin((rows // 672) % 4, [0, 1])]))


def check(fitted, stored_doc):
    """The comparison record for a refit against the stored file's 'fitted' block."""
    stored = stored_doc["fitted"]
    exact, tol = differences(stored, fitted), differences(stored, fitted, exact=False)
    return {"note": "SIMULATED; read-only refit of detector v1 (shahid.refit_check); thresholds not re-selected",
            "stored_file": "results/detector_params.json", "stored_commit": stored_doc.get("stamp", {}).get("commit"),
            "equal_exact": not exact, "equal_within_tolerance": not tol, "rel_tol": REL_TOL,
            "differ_exactly": exact, "differ_beyond_tolerance": tol}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    d = out_dir(a.out)
    stored_doc = json.loads(STORED.read_text(encoding="utf8"))
    fitted = refit()
    from shahid.stamp import stamp, write_json
    d.mkdir(parents=True, exist_ok=True)
    rec = {"stamp": stamp({"refit_of": "results/detector_params.json"}, "python -m shahid.refit_check"),
           **check(fitted, stored_doc), "fitted": fitted}
    write_json(d / "detector_params_refit.json", rec)
    print(f"refit written to {d / 'detector_params_refit.json'}; equal exactly: {rec['equal_exact']}; "
          f"within tolerance: {rec['equal_within_tolerance']}")
    for p in rec["differ_beyond_tolerance"]:
        print("  differs:", p)
    return 0 if rec["equal_within_tolerance"] else 1


if __name__ == "__main__":
    sys.exit(main())
