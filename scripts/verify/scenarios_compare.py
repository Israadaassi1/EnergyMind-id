"""Compare the scenario files regenerated in a scratch clone with the committed ones (helper of scenarios.sh).

Run from INSIDE the clone with PYTHONPATH=. so that the clone's own `shahid` is imported (a run from outside
cannot import it). Compares by value through `shahid.restamp.same` (stamps and hash chain ignored); for the
replay JSON `groups[].record.detector_version` is dropped first, because it carries the commit and `same`
strips it from logs only (CLAUDE.md, Verify gate part 2). `shahid/restamp.py` is not changed (PLAN.md D9).
Prints ONE JSON line; exit 0 only if every exit code is 0, every file is equal and every log verifies.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

SUFFIXES = (".json", "_log.jsonl", "_eval.json")
MAX_DIFFS = 3


def leaves(a, b, path, out):
    """First differing leaves of two JSON values (paths like groups[0].verdict)."""
    if len(out) >= MAX_DIFFS:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            leaves(a.get(k, "<absent>"), b.get(k, "<absent>"), f"{path}.{k}" if path else str(k), out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            leaves(x, y, f"{path}[{i}]", out)
    elif isinstance(a, list) and isinstance(b, list):
        out.append({"path": path + ".length", "committed": len(a), "regenerated": len(b)})
    elif a != b:
        out.append({"path": path, "committed": repr(a)[:80], "regenerated": repr(b)[:80]})


def _without_version(path):
    d = json.load(open(path, encoding="utf8"))
    for g in d.get("groups", []):
        if isinstance(g.get("record"), dict):
            g["record"].pop("detector_version", None)
    return d


def compare_file(committed, new, replay, tmp):
    """{"equal": bool, "first_diff": [...]} for one file; `replay` marks the replay JSON <name>.json."""
    from shahid import restamp
    committed, new = Path(committed), Path(new)
    if not new.exists():
        return {"equal": False, "first_diff": [{"path": "(file)", "committed": "present", "regenerated": "missing"}]}
    if replay:
        ca, cb = Path(tmp) / "a.json", Path(tmp) / "b.json"
        json.dump(_without_version(committed), open(ca, "w", encoding="utf8"))
        json.dump(_without_version(new), open(cb, "w", encoding="utf8"))
        committed, new = ca, cb
    if restamp.same(committed, new):
        return {"equal": True}
    if committed.suffix == ".jsonl":
        a, b = restamp._jsonl(committed), restamp._jsonl(new)
    else:
        a = restamp.strip(json.load(open(committed, encoding="utf8")))
        b = restamp.strip(json.load(open(new, encoding="utf8")))
    out = []
    leaves(a, b, "", out)
    return {"equal": False, "first_diff": out}


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--committed", required=True, help="folder holding results/demo/ of the commit under test")
    ap.add_argument("--exits", required=True, help="lines: <name> <demo_day|demo_eval> <exit> <seconds>")
    ap.add_argument("--logs", required=True, help="folder of <name>_<step>.log files")
    ap.add_argument("--names", required=True, help="comma-separated scenario names")
    ap.add_argument("--commit", default="")
    ap.add_argument("--partial", action="store_true")
    ap.add_argument("--seconds", type=int, default=0)
    ap.add_argument("--free-gb", type=float, default=0.0)
    a = ap.parse_args(argv)
    from shahid import explain
    exits = {}
    for line in open(a.exits, encoding="utf8"):
        p = line.split()
        if len(p) == 4:
            exits[(p[0], p[1])] = (int(p[2]), int(p[3]))
    ok_all, failures, scen = True, [], {}
    with tempfile.TemporaryDirectory() as tmp:
        for n in a.names.split(","):
            r = {}
            for step in ("demo_day", "demo_eval"):
                rc, secs = exits.get((n, step), (-1, 0))
                r[step] = {"exit": rc, "seconds": secs}
                if rc != 0:
                    ok_all = False
                    failures.append(f"{n} {step} exit {rc}")
                    log = Path(a.logs) / f"{n}_{step}.log"
                    if log.exists():
                        r[step]["tail"] = log.read_text(encoding="utf8", errors="replace").splitlines()[-3:]
            files = {}
            for suf in SUFFIXES:
                f = f"{n}{suf}"
                c = compare_file(Path(a.committed) / "results/demo" / f, Path("results/demo") / f, suf == ".json", tmp)
                files[f] = c
                if not c["equal"]:
                    ok_all = False
                    failures.append(f"{f} differs" + (f" at {c['first_diff'][0]['path']}" if c["first_diff"] else ""))
            r["files"] = files
            log = Path("results/demo") / f"{n}_log.jsonl"
            try:
                v = explain.verify_log(log)
                vl = {"ok": bool(v[0]), "bad_line": v[1]}
            except Exception as err:  # noqa: BLE001 - report, never crash
                vl = {"ok": False, "bad_line": f"{type(err).__name__}: {err}"[:80]}
            r["verify_log"] = vl
            if not vl["ok"]:
                ok_all = False
                failures.append(f"{n}_log.jsonl verify_log rejects (line {vl['bad_line']})")
            scen[n] = r
    out = {"check": "scenarios", "commit": a.commit, "verdict": "PASS" if ok_all else "FAIL",
           "partial": bool(a.partial), "seconds": a.seconds, "scratch_free_gb": a.free_gb,
           "scenarios": scen, "failures": failures[:10]}
    print(json.dumps(out, separators=(",", ":"), ensure_ascii=True))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
