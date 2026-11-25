"""Registry of the artefacts the method and the console load at decision time (SIMULATED).

`models/MANIFEST.yaml` lists each artefact: path (the stamped file stays where it is, nothing is copied),
sha256 of its bytes, a loader (module:function) and a model card.

    python -m shahid.models verify   exit 0 only if every hash matches, every card exists and every loader loads
    python -m shahid.models list
    from shahid.models import load; params = load("detector_v1")
"""
import hashlib
import importlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "models" / "MANIFEST.yaml"


def load_detector_v1(path):
    """Frozen detector v1 parameters (results/detector_params.json): fitted noise model and thresholds."""
    d = json.loads(Path(path).read_text(encoding="utf8"))
    for k in ("fitted", "thresholds"):
        if k not in d:
            raise ValueError(f"{path}: key {k!r} missing")
    if "bayes" not in d["thresholds"] or "abstain_band" not in d["thresholds"]["bayes"]:
        raise ValueError(f"{path}: thresholds.bayes.abstain_band missing")
    return d


def _stamped(path, keys, what):
    d = json.loads(Path(path).read_text(encoding="utf8"))
    miss = [k for k in ("stamp", *keys) if k not in d]
    if miss:
        raise ValueError(f"{path}: {what}: keys missing {miss}")
    return d


def load_gap_model(path):
    """Fault-free transformer-gap fits (results/cp5_gap.json): constant, linear and quadratic."""
    d = _stamped(path, ("fits",), "gap model")
    if "const" not in d["fits"]:
        raise ValueError(f"{path}: fits.const missing")
    return d


def load_size_prior(path):
    """Size-bin prior and logistic-regression coefficients of the P1 study (results/p1/*_params.json)."""
    d = _stamped(path, ("prior_by_size_bin", "lr"), "size prior")
    if "coef" not in d["lr"] or "intercept" not in d["lr"]:
        raise ValueError(f"{path}: lr.coef / lr.intercept missing")
    return d


def load_v2_rules(path):
    """Evidence rules and abstain band of the v2 candidate (results/p2/v2_params.json)."""
    d = _stamped(path, ("rules", "frozen"), "v2 rules")
    if "band" not in d["frozen"]:
        raise ValueError(f"{path}: frozen.band missing")
    return d


def manifest(path=MANIFEST):
    return yaml.safe_load(Path(path).read_text(encoding="utf8"))["models"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _loader(spec):
    mod, fn = spec.split(":")
    return getattr(importlib.import_module(mod), fn)


def load(name, path=MANIFEST, check_hash=True):
    """Load artefact `name` through its loader; refuses an artefact whose hash no longer matches."""
    m = manifest(path)[name]
    if not m.get("stored", True):
        raise ValueError(f"{name} is not stored; it is refitted at run time: {m['fit_command']}")
    f = ROOT / m["path"]
    if check_hash and sha256(f) != m["sha256"]:
        raise ValueError(f"{name}: sha256 of {m['path']} differs from the manifest")
    return _loader(m["loader"])(f)


def verify(path=MANIFEST):
    """List of problems; empty when every hash matches, every card exists and every loader loads."""
    bad = []
    for name, m in manifest(path).items():
        if not m.get("status"):
            bad.append(f"{name}: status missing")
        if not (ROOT / m["card"]).exists():
            bad.append(f"{name}: model card {m['card']} missing")
        if not m.get("stored", True):  # refitted at run time: nothing to hash, but the fit command must be named
            if not m.get("fit_command"):
                bad.append(f"{name}: not stored but no fit_command")
            continue
        f = ROOT / m["path"]
        if not f.exists():
            bad.append(f"{name}: {m['path']} missing")
            continue
        if sha256(f) != m["sha256"]:
            bad.append(f"{name}: sha256 mismatch for {m['path']}")
        try:
            _loader(m["loader"])(f)
        except Exception as e:  # any failure of the loader is a failed verification
            bad.append(f"{name}: loader {m['loader']} failed: {type(e).__name__}: {e}")
    return bad


def main(argv):
    cmd = argv[0] if argv else "verify"
    if cmd == "list":
        for n, m in manifest().items():
            where = (f"{m['path']}	{m['sha256'][:12]}	{m['loader']}" if m.get("stored", True)
                     else f"(refitted at run time: {m['fit_command']})")
            print(f"{n}	{m['status']}	{where}")
        return 0
    if cmd != "verify":
        print("usage: python -m shahid.models [verify|list]")
        return 2
    bad = verify()
    for b in bad:
        print("FAIL", b)
    n_stored = sum(1 for m in manifest().values() if m.get("stored", True))
    print(f"models: {n_stored} stored and {len(manifest()) - n_stored} refitted artefact(s), {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
