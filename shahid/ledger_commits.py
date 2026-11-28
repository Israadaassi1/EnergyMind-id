"""Point the claims ledger's Commit column at the commit stamped inside each cited result file.

Dry run by default. `--write` changes only the commit cell of `update` rows (nothing is written if any
FLAG row exists, unless `--allow-flags`). `--exclude FILE ...` leaves rows citing those files alone.
Run after the restamp merges (docs/REPRODUCE.md). Stamps are read from the working tree.
"""
import argparse
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path

from shahid import commits, restamp
from shahid.check_numbers import ledger_rows

LEDGER = "docs/CLAIMS_LEDGER.md"
HEX = re.compile(r"[0-9a-f]{7,40}")


def files_of(src):
    out = []
    for p in re.findall(r"results/[\w./*{},_-]+", src):
        p = p.rstrip(".,")
        if "{" in p:  # results/cp6/{a,b}.json
            head, tail = p.split("{", 1)
            inner, rest = tail.split("}", 1)
            out += [f for part in inner.split(",") for f in glob.glob(head + part + rest)]
        else:
            out += glob.glob(p)
    return sorted({Path(f).as_posix() for f in out})


def stamp_commit(f):
    if not f.endswith(".json"):
        return None
    try:
        d = json.load(open(f, encoding="utf8"))
    except (OSError, ValueError):
        return None
    s = d.get("stamp") if isinstance(d, dict) else None
    c = s.get("commit") if isinstance(s, dict) else None
    return c if isinstance(c, str) and HEX.match(c) else None


def same(a, b):
    return a.startswith(b) or b.startswith(a)


def classify_row(line, files, exclude):
    """(action, stamp commit or None) for one ledger row."""
    cur = [c.strip() for c in line.strip().strip("|").split("|")][-2]
    if exclude & set(files):
        return "skip-excluded", None
    stamps, regen = {}, False
    for f in files:
        if restamp.classify(Path(f))[0] == "not_regenerable":
            continue
        regen = True
        c = stamp_commit(f)
        if c:
            stamps[f] = c
    if not stamps:
        return ("skip-no-stamp" if regen or not files else "skip-not-regenerable"), None
    vals = sorted(set(stamps.values()))
    if len(vals) > 1:
        return "FLAG-multi", ", ".join(vals)
    s = vals[0]
    if not commits.exists(s.split("-")[0]):
        return "FLAG-missing", s
    if same(cur, s):
        return "ok", s
    return ("update" if HEX.fullmatch(cur) else "skip-cell"), s


def plan(exclude=()):
    out, prev, exclude = [], [], {Path(e).as_posix() for e in exclude}
    for line in ledger_rows(LEDGER):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not re.fullmatch(r"[A-Z][A-Z0-9-]*", cells[0]):
            continue
        src = cells[2]
        files = files_of(src) or (prev if src.startswith("same") else [])
        prev = files or prev
        action, s = classify_row(line, files, exclude)
        out.append({"id": cells[0], "line": line, "files": files, "ledger": cells[-2], "stamp": s, "action": action})
    return out


def write(rows):
    new = {r["line"]: r for r in rows if r["action"] == "update"}
    raw = Path(LEDGER).read_bytes().decode("utf8").splitlines(keepends=True)
    for i, ln in enumerate(raw):
        body = ln.rstrip("\r\n")
        r = new.get(body)
        if r:
            m = re.search(r"\| *(%s) *\|[^|]*\|\s*$" % re.escape(r["ledger"]), body)
            raw[i] = body[:m.start(1)] + r["stamp"] + body[m.end(1):] + ln[len(body):]
    Path(LEDGER).write_bytes("".join(raw).encode("utf8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--allow-flags", action="store_true")
    ap.add_argument("--exclude", nargs="*", default=[], metavar="FILE")
    a = ap.parse_args(argv)
    rows = plan(a.exclude)
    flags = [r for r in rows if r["action"].startswith("FLAG")]
    for r in flags:
        print(f"{r['action']}  {r['id']}  ledger {r['ledger']}  stamp {r['stamp']}  {', '.join(r['files'])}")
    print("; ".join(f"{k} {v}" for k, v in sorted(Counter(r["action"] for r in rows).items())))
    if a.write:
        if flags and not a.allow_flags:
            print("refusing to write: FLAG rows exist (use --allow-flags)")
            return 1
        write(rows)
        print(f"updated {sum(r['action'] == 'update' for r in rows)} rows")
        return 0
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main())
