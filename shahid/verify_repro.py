"""Reproducibility check: regenerate selected stages and compare with the committed results.

Meant for a fresh clone: `git clone ...; python -m shahid.verify_repro`. Stamps are ignored; every
other value must be identical. The long stages (cp4, cp5_compare, cp6, cp7) are not included here
because together they take hours; `python -m shahid.reproduce` runs everything.
Run: python -m shahid.verify_repro   (quick check; report in results/local/repro_check.json)
     python -m shahid.verify_repro --compare-only   (no pipeline: compares the quick-check files with git
     HEAD, seconds; exit 1 on a difference)
     python -m shahid.verify_repro --all [--compare-only]   (report results/local/repro_check_all.json;
     --compare-only skips the pipeline and compares the existing results with git HEAD)
     python -m shahid.verify_repro --long   (report results/local/repro_check_long.json)
     python -m shahid.verify_repro --summary   (report results/local/repro_summary.json: counts only)
Reports go to the untracked results/local/ by default: the tracked results/repro_check*.json files are
cited by the claims ledger, so a rerun must not rewrite them (they would no longer match the ledger).
Add --write-tracked to overwrite the tracked report on purpose, e.g. to record a fresh-clone run.
The quick check restores every compared result file it regenerated and found identical.
"""
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import pandas as pd

from shahid.stamp import stamp, write_json

JSON_STAGES = {"cp1_diversity": "cp1_diversity.json", "cp3_checks": "cp3_checks.json",
               "cp5_gap": "cp5_gap.json"}
TABLES = ["observed/meter_readings", "observed/transformer", "context/meters", "context/zones",
          "labels/episodes", "labels/cells"]


# Provenance and wall-clock fields. The last five are the machine-dependent timing benchmark in
# results/business/business.json (key compute, ledger BUS-04), the only result that uses these names.
IGNORE = ("stamp", "files_mb", "dir", "ms_per_step", "cell_commits", "runtime_s",
          "wall_seconds", "seconds_per_transformer_year", "cpu", "logical_cpus", "os")


def report_path(name):
    """Where a report goes: results/local/ (untracked) unless --write-tracked is given."""
    p = Path("results") / name if "--write-tracked" in sys.argv else Path("results/local") / name
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def strip(d):
    """Drop provenance and wall-clock fields; make NaN compare equal to NaN."""
    if isinstance(d, dict):
        return {k: strip(v) for k, v in d.items() if k not in IGNORE}
    if isinstance(d, list):
        return [strip(x) for x in d]
    if isinstance(d, float) and d != d:
        return "NaN"
    return d


LONG = [("cp5_compare", [], ["cp5_compare.json", "detector_params.json"]),
        ("cp6_sweep", ["nominal"], ["cp6/nominal.json"]),
        ("cp7_heldout", [], ["cp7_heldout.json"]),
        ("leak_audit", [], ["leak_audit.json"])]


def long_check():
    """Re-run the headline stages (several hours of CPU) and compare with the committed files."""
    ref = Path(tempfile.mkdtemp())
    out = {"stamp": stamp({"long": [s for s, _, _ in LONG]}, "python -m shahid.verify_repro --long"),
           "checks": {}, "runtime_s": {}}
    for stage, args, files in LONG:
        for f in files:
            (ref / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(Path("results") / f, ref / f)
        t = time.time()
        subprocess.run([sys.executable, "-m", f"shahid.{stage}", *args], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out["runtime_s"][stage] = round(time.time() - t)
        for f in files:
            out["checks"][f] = strip(json.load(open(ref / f))) ==                 strip(json.load(open(Path("results") / f)))
        print(stage, out["runtime_s"][stage], {f: out["checks"][f] for f in files}, flush=True)
    out["all_identical"] = all(out["checks"].values())
    write_json(report_path("repro_check_long.json"), out)


def committed_results():
    """The committed results/ tree (git HEAD), never the working copy, which an interrupted run
    may have partly deleted."""
    root = Path(tempfile.mkdtemp())
    tar = subprocess.run(["git", "archive", "HEAD", "results"], check=True, capture_output=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(root)
    return root / "results"


def all_check(compare_only=False):
    """Run the whole pipeline (unless compare_only), then compare every result file with the
    committed version (stamps excluded)."""
    ref = committed_results()
    runtime = None
    if not compare_only:
        # stages that skip existing outputs must regenerate them, or the comparison is trivial
        for f in list(Path("results/cp6").glob("*")) + list(Path("results/records").glob("*.parquet")):
            f.unlink()
        t = time.time()
        subprocess.run([sys.executable, "-m", "shahid.reproduce"], check=True)
        runtime = round(time.time() - t)
    checks = {}
    for f in sorted(ref.rglob("*")):
        rel = f.relative_to(ref).as_posix()
        new = Path("results") / rel
        if f.suffix == ".json" and not rel.startswith("repro_check"):
            checks[rel] = new.exists() and strip(json.load(open(f))) == strip(json.load(open(new)))
        elif f.suffix == ".parquet" and "__groups" not in rel:
            checks[rel] = new.exists() and pd.read_parquet(f).equals(pd.read_parquet(new))
    cmd = "python -m shahid.verify_repro --all" + (" --compare-only" if compare_only else "")
    out = {"stamp": stamp({"mode": "all", "compare_only": compare_only}, cmd),
           "runtime_s": runtime, "checks": checks, "all_identical": all(checks.values()),
           "differences": [k for k, v in checks.items() if not v]}
    write_json(report_path("repro_check_all.json"), out)
    print("files", len(checks), "differences", out["differences"])


def summary():
    """Counts behind the reproducibility claims (ledger CP10-REC, CP11-REPRO, CP11-REPRO2)."""
    out = {"stamp": stamp({}, "python -m shahid.verify_repro --summary")}
    for f in ["repro_check_all.json", "repro_check_fresh_clone.json"]:
        d = json.load(open(Path("results") / f))
        out[f] = {"n_files": len(d["checks"]), "n_identical": sum(d["checks"].values()),
                  "n_differences": len(d["differences"]),
                  "n_parquet_differences": sum(x.endswith(".parquet") for x in d["differences"])}
    v = json.load(open("results/records/verify.json"))
    out["records/verify.json"] = {"n_checked": v["checked"], "n_mismatches": len(v["mismatches"])}
    write_json(report_path("repro_summary.json"), out)
    print(json.dumps(out, indent=1))


def quick_stages(ref, out):
    """Regenerate the quick-check result files and compare them with their committed copies.

    The committed bytes are saved in `ref` first. A file that regenerates identically (stamp and
    wall-clock fields aside) is put back byte for byte, so a passing run leaves the working tree clean;
    a file that differs stays regenerated, for inspection, and is listed by the caller in `differences`."""
    files = [*JSON_STAGES.values(), "decision_log_demo.jsonl"]
    for f in files:
        shutil.copy(Path("results") / f, ref / f)
    for stage, f in JSON_STAGES.items():
        subprocess.run([sys.executable, "-m", f"shahid.{stage}"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out["checks"][f] = strip(json.load(open(ref / f))) == strip(json.load(open(Path("results") / f)))
    subprocess.run([sys.executable, "-m", "shahid.explain"], check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    rec = lambda p: [{k: v for k, v in json.loads(l)["record"].items() if k != "detector_version"}
                     for l in open(p, encoding="utf8")]
    out["checks"]["decision_log_demo.jsonl"] = rec(ref / "decision_log_demo.jsonl") ==         rec("results/decision_log_demo.jsonl")
    for f in files:
        if out["checks"][f]:
            shutil.copy(ref / f, Path("results") / f)


def quick_compare_only():
    """No pipeline: compare the quick-check result files in the working tree with git HEAD."""
    ref = committed_results()
    rec = lambda p: [{k: v for k, v in json.loads(l)["record"].items() if k != "detector_version"}
                     for l in open(p, encoding="utf8")]
    out = {"stamp": stamp({"stages": list(JSON_STAGES), "compare_only": True},
                          "python -m shahid.verify_repro --compare-only"), "checks": {}}
    for f in JSON_STAGES.values():
        out["checks"][f] = strip(json.load(open(ref / f))) == strip(json.load(open(Path("results") / f)))
    out["checks"]["decision_log_demo.jsonl"] = rec(ref / "decision_log_demo.jsonl") ==         rec("results/decision_log_demo.jsonl")
    out["all_identical"] = all(out["checks"].values())
    write_json(report_path("repro_check.json"), out)
    print(out["checks"], "ALL IDENTICAL" if out["all_identical"] else "DIFFERENCES FOUND")
    sys.exit(0 if out["all_identical"] else 1)


def main():
    if "--summary" in sys.argv:
        return summary()
    if "--all" in sys.argv:
        return all_check("--compare-only" in sys.argv)
    if "--long" in sys.argv:
        return long_check()
    ref = Path(tempfile.mkdtemp())
    if "--compare-only" in sys.argv:
        return quick_compare_only()
    out = {"stamp": stamp({"stages": list(JSON_STAGES), "tables": TABLES},
                          "python -m shahid.verify_repro"), "checks": {}}
    quick_stages(ref, out)
    regen = Path(tempfile.mkdtemp()) / "baseline"
    subprocess.run([sys.executable, "-m", "shahid.scenario", "configs/baseline.yaml", str(regen)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for t in TABLES:
        a = pd.read_parquet(f"dataset/baseline_semiurb5/{t}.parquet")
        b = pd.read_parquet(regen / f"{t}.parquet")
        out["checks"][f"dataset/baseline_semiurb5/{t}"] = bool(a.equals(b))
    out["all_identical"] = all(out["checks"].values())
    out["differences"] = [k for k, v in out["checks"].items() if not v]
    from shahid import commits  # the compared files' stamps cite commits that exist here
    out["stamp_commits"] = commits.check(commits.stamp_hashes())
    out["stamp_commits_resolve"] = not out["stamp_commits"]["missing"]
    write_json(report_path("repro_check.json"), out)
    print(out["checks"], "ALL IDENTICAL" if out["all_identical"] else "DIFFERENCES FOUND")


if __name__ == "__main__":
    main()
