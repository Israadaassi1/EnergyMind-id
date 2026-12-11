"""Restamp: regenerate every regenerable result at the current commit and compare with a base commit.

Run: python -m shahid.restamp plan                 ordered commands, groups, files left out and why
     python -m shahid.restamp run [--from STEP]    run the plan one command at a time (STEP: name or number;
                                                   stops on the first failure; resume with --from)
     python -m shahid.restamp finalize   (also at the end of run: manifest files identical in value are
                                                   restored byte for byte; a value difference stops, restores nothing)
     python -m shahid.restamp compare --base <commit>   every result file against the same file at <commit>
All results are SIMULATED. This proves the results reproduce from this repository; it does NOT prove the
Phase 1 run order (docs/process/LOST_HISTORY.md). Documents are never rewritten: shahid.make_docs
(docs/RESULTS.md) is excluded from `run`; run it by hand afterwards and review its diff.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import pandas as pd

from shahid.verify_repro import strip

RESULTS = Path("results")
LOG = RESULTS / "local" / "restamp_log.jsonl"  # untracked (results/local/ is gitignored)
MIN_FREE_GB = 2.0

# (group, command after "python -m shahid.", produced result globs; stamp command = "python -m shahid." + command
# unless it is in PREFIX, which stands for a family of stamped commands such as "cp6_sweep <cell>")
_S = []


def step(group, cmd, *produces):
    _S.append((group, cmd, produces))


def _demo_scenarios():
    import yaml
    return list(yaml.safe_load(open("configs/demo_scenarios.yaml", encoding="utf8"))["scenarios"])


# Group R: the `python -m shahid.reproduce` stages, in its order (make_docs excluded, see EXCLUDED_RUN)
_R = [("cp1_facts", ["cp1_simbench_facts.json"]), ("cp1_diversity", ["cp1_diversity.json"]),
      ("cp3_checks", ["cp3_checks.json"]), ("cp4_expected_load", ["cp4_expected_load.json"]),
      ("cp5_gap", ["cp5_gap.json", "figs/cp5_gap.png"]),
      ("cp5_compare", ["cp5_compare*.json", "detector_params.json"]),
      ("cp6_sweep", ["cp6/*.json", "cp6/*.parquet"]), ("cp6_summary", ["cp6_summary.json"]),
      ("cp7_heldout", ["cp7_heldout.json", "cp7/*.parquet"]), ("leak_audit", ["leak_audit.json"]),
      ("cp8_single_meter", ["cp8_single_meter.json"]),
      ("explain", ["decision_log_demo.jsonl", "decision_log_demo.jsonl.anchor"]),
      ("audit_faults", ["audit_faults.json"]), ("audit", ["audit.json", "figs/audit_*.png"]),
      ("records", ["records/*.parquet"]), ("iforest", ["iforest.json"]),
      ("cp10", ["cp10.json", "figs/cp10_*.png"]), ("cp10_world", ["cp10_world.json"]),
      ("cp11_sims", ["records/*.parquet"]), ("cp11 select", ["cp11_select.json"]),
      ("cp11 evaluate", ["cp11_eval.json"]), ("cp12", ["cp12.json", "figs/cp12_*.png"]), ("figures", ["figs/*.png"])]
for _c, _p in _R:
    step("R reproduce", _c, *_p)
# Group E: commands `reproduce` does not cover, in dependency order
step("E extra", "records --verify", "records/verify.json")
step("E extra", "smoke configs/smoke.yaml", "cp2_smoke.json", "smoke.json")
step("E extra", "checker_limits", "checker_limits.json")
step("E extra", "p2cache")  # before p1_prior, p5_split and p2_confirm: they read results/p2/cache
step("E extra", "p1_prior", "p1/p1_*.json")
step("E extra", "p1_prior --split", "p1/p15_*.json")
step("E extra", "p2_v2 select", "p2/v2_select.json", "p2/v2_params.json")
step("E extra", "p2_v2 diagnose", "p2/v2_dev.json")
step("E extra", "p5_split", "p5/p5_dev.json")
step("E extra", "p3_single_meter", "p3/p3_dev.json")
step("E extra", "p2_confirm simulate")
step("E extra", "p2_confirm evaluate", "p2/confirm.json")
step("E extra", "p7_reliability", "p7/reliability.json", "figs/p7_reliability.png")
step("E extra", "p8_shared", "p8/shared.json")
step("E extra", "classifier_study features")
step("E extra", "classifier_study run", "studies/classifier_comparison/summary.json",
     "studies/classifier_comparison/*.parquet", "studies/classifier_comparison/*.png")
step("E extra", "demo", "demo_summary.json")
for _n in _demo_scenarios():
    step("E extra", f"demo_day {_n}", f"demo/{_n}.json", f"demo/{_n}_log.jsonl", f"demo/{_n}_log.jsonl.anchor")
for _n in _demo_scenarios():
    step("E extra", f"demo_eval {_n}", f"demo/{_n}_eval.json")
step("E extra", "diag_export", "diagnostics/export_groups.json")
step("E extra", "business_model", "business/business.json")  # keeps the stored timing (ledger BUS-04)
step("E extra", "report_numbers", "report_numbers.json")  # reads p2/confirm.json and the cadence summary
STEPS = [{"n": i + 1, "group": g, "cmd": c, "produces": list(p)} for i, (g, c, p) in enumerate(_S)]

# Commands whose stamps are a family: the step command is a prefix of the stamped commands
PREFIX = {"cp6_sweep"}

# Files that are not regenerated, with the reason (glob relative to results/)
NOT_REGENERABLE = {
    "studies/reporting_interval/*": "cadence study: shahid/cadence.py is absent (LOST_HISTORY.md); read only",
    "tunisia/*": "Tunisia study: shahid/tunisia.py is absent (LOST_HISTORY.md); read only",
}
# Left out of `run` on purpose, with the reason
LEFT_OUT = {
    "repro_check*.json": "reports of reproduction runs, cited by the ledger (I7); rewritten only by verify_repro --write-tracked",
    "repro_summary.json": "report of verify_repro --summary, same reason",
    "check_numbers_*.txt": "recorded output of shahid.check_numbers before/after a Phase 1 edit, not a result",
    "README.md": "documentation",
    "figs/README.md": "documentation",
    "p7/people_key.json": "p7_people booklets also writes docs/process/people_study/* (documents) and the key must match the printed booklets",
    "figs/pack_*.png": "written by shahid.make_docs via make_pack (a document step, excluded); images are not compared",
    # Phase 2 results: their stamps cite commits that exist, and each task's own command regenerates them
    "p11/*": "Phase 2 result (protocol 11, task T01): regenerated by python -m shahid.p11_policy (stages B and C are heavy)",
    "p12/*": "Phase 2 result (protocol 12, task T06): regenerated by python -m shahid.p12_meter_health",
    "p13/*": "Phase 2 result (protocol 13, task T07): regenerated by python -m shahid.p13_poisoning",
    "p14/*": "Phase 2 result (protocol 14, task T05): regenerated by python -m shahid.p14_tables",
    "p15/*": "Phase 2 result (protocol 15, task T33): regenerated by python -m shahid.p15_explain_quality",
    "paper/*": "research paper (protocol 17 and ledger rows PAPER-01 to PAPER-08): regenerated by scripts/paper_*.py, "
               "commands in the ledger rows",
}
EXCLUDED_RUN = {"make_docs": "writes docs/RESULTS.md and docs/build/proposal_pack.md (documents); run by hand after "
                             "the restamp and review the diff"}
FIGURE_STAGES = {"figures"}


def _match(rel, pats):
    from fnmatch import fnmatch
    return any(fnmatch(rel, p) for p in pats)


def result_files():
    return sorted(p for p in RESULTS.rglob("*") if p.is_file() and "local" not in p.relative_to(RESULTS).parts
                  and p.suffix in {".json", ".jsonl", ".anchor", ".parquet", ".png", ".txt", ".md"})


def classify(path):
    """('step', n) | ('not_regenerable', reason) | ('left_out', reason) | ('uncovered', '')."""
    rel = path.relative_to(RESULTS).as_posix()
    for pat, why in NOT_REGENERABLE.items():
        if _match(rel, [pat]):
            return "not_regenerable", why
    for pat, why in LEFT_OUT.items():
        if _match(rel, [pat]):
            return "left_out", why
    cmd = None
    if path.suffix == ".json":
        d = json.load(open(path, encoding="utf8"))
        s = d.get("stamp") if isinstance(d, dict) else None
        cmd = s.get("command") if isinstance(s, dict) else None
        if cmd:
            for st in STEPS:
                full = "python -m shahid." + st["cmd"]
                if cmd == full or (st["cmd"] in PREFIX and cmd.startswith(full + " ")):
                    return "step", st["n"]
    for st in STEPS:
        if _match(rel, st["produces"]):
            return "step", st["n"]
    return "uncovered", cmd or ""


def plan():
    groups = {}
    for p in result_files():
        k, v = classify(p)
        groups.setdefault(k, []).append((p.relative_to(RESULTS).as_posix(), v))
    per_step = {}
    for rel, v in groups.get("step", []):
        per_step[v] = per_step.get(v, 0) + 1
    print("RESTAMP PLAN (all results SIMULATED); run from the repository root with the project venv")
    for st in STEPS:
        print(f"{st['n']:3d}  [{st['group'][0]}] python -m shahid.{st['cmd']}   -> {per_step.get(st['n'], 0)} files")
    for g in ("R", "E"):
        print(f"group {g}: {sum(1 for s in STEPS if s['group'][0] == g)} commands, "
              f"{sum(n for k, n in per_step.items() if STEPS[k - 1]['group'][0] == g)} files")
    print("excluded from run:", "; ".join(f"{k} ({v})" for k, v in EXCLUDED_RUN.items()))
    for kind in ("not_regenerable", "left_out", "uncovered"):
        items = groups.get(kind, [])
        print(f"{kind}: {len(items)} files")
        shown = items if kind != "left_out" else [(f"{sum(1 for _, w in items if w == why)} files", why)
                                                  for why in dict.fromkeys(w for _, w in items)]
        for rel, why in shown:
            print("   ", rel, "-", why)
    return groups


def manifest_files():
    """Stored artefacts listed in models/MANIFEST.yaml (frozen v1 and the other stored models): their bytes
    are pinned by sha256, so a restamp must leave them byte-identical."""
    import yaml
    m = yaml.safe_load(open("models/MANIFEST.yaml", encoding="utf8"))["models"]
    return [v["path"] for v in m.values() if v.get("path") and v.get("stored", True)]


def finalize(files=None, ref=None):
    """Compare each manifest file with git HEAD by value (stamps ignored). All identical: restore the
    committed bytes (git checkout -- file). Any difference: restore nothing and stop loudly."""
    files = manifest_files() if files is None else files
    ref = Path(ref) if ref else _base_results("HEAD").parent
    bad = []
    for f in files:
        a, b = ref / f, Path(f)
        if not a.exists() or not b.exists() or not same(a, b):
            bad.append(f)
    if bad:
        sys.exit("FINALIZE STOPPED: frozen/stored artefacts differ in value from HEAD, nothing restored: "
                 + ", ".join(bad))
    for f in files:
        subprocess.run(["git", "checkout", "--", f], check=True)
    print(f"finalize: {len(files)} manifest files identical in value, committed bytes restored")


def log(rec):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf8") as f:
        f.write(json.dumps(rec) + "\n")


def clear_skippable():
    """Stages skip outputs that exist; a restamp must regenerate them (as verify_repro --all does).
    The files come back from git (git checkout -- results) if the run is abandoned."""
    for pat in ("cp6/*", "records/*.parquet", "studies/classifier_comparison/features/*"):
        for f in RESULTS.glob(pat):
            if f.is_file():
                f.unlink()


def run(argv):
    workers = int(os.environ.get("SHAHID_WORKERS", "4"))
    if workers > 4:
        sys.exit("SHAHID_WORKERS above 4 ran out of memory on 32 GB; set it to 4 or less")
    free = shutil.disk_usage(".").free / 2**30
    if free < MIN_FREE_GB:
        sys.exit(f"only {free:.1f} GB free; the restamp needs about 1 GB beyond results/ (need {MIN_FREE_GB} GB)")
    start = 0
    if "--from" in argv:
        key = argv[argv.index("--from") + 1]
        start = next((i for i, s in enumerate(STEPS) if key == str(s["n"]) or key == s["cmd"]), None)
        if start is None:
            sys.exit(f"unknown step {key!r}; see `python -m shahid.restamp plan`")
    if start == 0:
        if Path("cache").exists() and any(Path("cache").iterdir()) and "--allow-cache" not in argv:
            sys.exit("cache/ is not empty: cached worlds could hide a code change. Move it away, or pass --allow-cache")
        clear_skippable()
    for s in STEPS[start:]:
        t = time.time()
        print(f"== {s['n']} {s['cmd']}", flush=True)
        r = subprocess.run([sys.executable, "-m", f"shahid.{s['cmd'].split()[0]}", *s["cmd"].split()[1:]])
        rec = {"step": s["n"], "cmd": s["cmd"], "exit": r.returncode, "seconds": round(time.time() - t)}
        log(rec)
        print(f"== {s['n']} done" if not r.returncode else f"== {s['n']} FAILED", rec["seconds"], "s", flush=True)
        if r.returncode:
            sys.exit(f"step {s['n']} ({s['cmd']}) failed with exit code {r.returncode}; fix it, then run "
                     f"`python -m shahid.restamp run --from {s['n']}`")
    finalize()
    print("restamp done. Next: compare --base <pre-restamp commit>; then python -m shahid.make_docs by hand")


def _base_results(base):
    root = Path(tempfile.mkdtemp())
    tar = subprocess.run(["git", "archive", base, "results"], check=True, capture_output=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(root)
    return root / "results"


def _jsonl(p):
    """Decision-log entries without the hash chain and the detector version (they carry the commit, as in
    verify_repro); the chain itself is checked by shahid.explain, not here."""
    out = []
    for l in open(p, encoding="utf8"):
        if l.strip():
            e = json.loads(l)
            for k in ("hash", "prev", "log_id"):
                e.pop(k, None)
            if isinstance(e.get("record"), dict):
                e["record"].pop("detector_version", None)
            out.append(strip(e))
    return out


def same(a, b):
    """Equal apart from stamps and wall-clock fields. JSON/JSONL via verify_repro.strip, parquet by value."""
    if a.suffix == ".json":
        return strip(json.load(open(a, encoding="utf8"))) == strip(json.load(open(b, encoding="utf8")))
    if a.suffix == ".jsonl":
        return _jsonl(a) == _jsonl(b)
    if a.suffix == ".parquet":
        return pd.read_parquet(a).equals(pd.read_parquet(b))
    return True  # .anchor: the chain head depends on the detector version (the commit); not compared


def compare(base, ref=None, new=None):
    """Differences between the working tree results and the same files at `base`: list of (file, why)."""
    ref = Path(ref) if ref else _base_results(base)
    new = Path(new) if new else RESULTS
    diffs, n = [], 0
    for f in sorted(ref.rglob("*")):
        rel = f.relative_to(ref).as_posix()
        if not f.is_file() or f.suffix not in {".json", ".jsonl", ".anchor", ".parquet"} or rel.startswith("local/"):
            continue
        if _match(rel, list(NOT_REGENERABLE) + ["repro_check*.json", "repro_summary.json", "p7/people_key.json"]):
            continue
        if "__groups" in rel:  # gitignored, never committed
            continue
        n += 1
        g = new / rel
        if not g.exists():
            diffs.append((rel, "missing now"))
        else:
            try:
                ok = same(f, g)
            except Exception as e:
                ok, why = False, f"unreadable: {e}"
            else:
                why = "value differs"
            if not ok:
                diffs.append((rel, why))
    for g in sorted(new.rglob("*")):
        rel = g.relative_to(new).as_posix()
        if g.is_file() and g.suffix in {".json", ".jsonl", ".parquet"} and not (ref / rel).exists() \
                and not rel.startswith("local/") and "__groups" not in rel:
            diffs.append((rel, "new file"))
    print(f"compared {n} files against {base}; {len(diffs)} differences (images, text and the not-regenerable "
          f"files are not compared)")
    for rel, why in diffs:
        print("  DIFF", rel, "-", why)
    return diffs


def main(argv):
    cmd = argv[0] if argv else "plan"
    if cmd == "plan":
        plan()
    elif cmd == "run":
        run(argv[1:])
    elif cmd == "finalize":
        finalize()
    elif cmd == "compare":
        if "--base" not in argv:
            sys.exit("usage: python -m shahid.restamp compare --base <commit>")
        sys.exit(1 if compare(argv[argv.index("--base") + 1]) else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
