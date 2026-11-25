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
    f = ROOT / m["path"]
    if check_hash and sha256(f) != m["sha256"]:
        raise ValueError(f"{name}: sha256 of {m['path']} differs from the manifest")
    return _loader(m["loader"])(f)


def verify(path=MANIFEST):
    """List of problems; empty when every hash matches, every card exists and every loader loads."""
    bad = []
    for name, m in manifest(path).items():
        f = ROOT / m["path"]
        if not f.exists():
            bad.append(f"{name}: {m['path']} missing")
            continue
        if sha256(f) != m["sha256"]:
            bad.append(f"{name}: sha256 mismatch for {m['path']}")
        if not (ROOT / m["card"]).exists():
            bad.append(f"{name}: model card {m['card']} missing")
        try:
            _loader(m["loader"])(f)
        except Exception as e:  # any failure of the loader is a failed verification
            bad.append(f"{name}: loader {m['loader']} failed: {type(e).__name__}: {e}")
    return bad


def main(argv):
    cmd = argv[0] if argv else "verify"
    if cmd == "list":
        for n, m in manifest().items():
            print(f"{n}\t{m['path']}\t{m['sha256'][:12]}\t{m['loader']}")
        return 0
    if cmd != "verify":
        print("usage: python -m shahid.models [verify|list]")
        return 2
    bad = verify()
    for b in bad:
        print("FAIL", b)
    print(f"models: {len(manifest())} artefact(s), {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
