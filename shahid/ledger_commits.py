"""Point the claims ledger's Commit column at the commit stamped inside each cited result file.

Dry run by default. `--write` changes only the commit cell of `update` rows (nothing is written if any
FLAG row exists, unless `--allow-flags`), then re-reads and checks that only commit cells changed.
`--exclude FILE ...` leaves rows citing those files alone. Stamps are read from the working tree.
Exit codes: 0 clean, 3 at least one FLAG (or a write refused or undone); any other code is a crash.
"""
import argparse
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path

from shahid import commits, restamp

LEDGER = "docs/CLAIMS_LEDGER.md"
HEX = re.compile(r"[0-9a-f]{7,40}")
EXT = r"(?:json|jsonl|parquet|md|txt|py|png|anchor|csv|ya?ml|tex)"
FLAG_EXIT = 3
SEP = re.compile(r"^\|[-| :]+\|\s*$")


def _expand(p):
    # shortcut: duplicates check_numbers level2 path expansion; share one helper after G3C merges
    m = re.fullmatch(r"([^{}]*)\{([^{}]*)\}(.*)", p)  # results/cp6/{a,b}.json; unbalanced braces match nothing
    return [f for part in m.group(2).split(",") for f in glob.glob(m.group(1) + part + m.group(3))] if m else glob.glob(p)


def paths_of(src):
    """Path-like tokens of a source cell: anything under results/, or a file name with an extension
    outside parentheses (the parenthesised part holds JSON keys such as `by_d.0.5`)."""
    toks = re.findall(r"results/[\w./*{},-]+", src)
    toks += re.findall(r"(?<![\w/])[\w./*-]+\.%s\b" % EXT, re.sub(r"\([^)]*\)", "", src))
    return sorted({t.rstrip(".,") for t in toks})


def files_of(src):
    out = []
    for p in paths_of(src):
        out += _expand(p)
    return sorted({Path(f).as_posix() for f in out})


def unresolved(src):
    return [p for p in paths_of(src) if not _expand(p)]


def stamp_of(f):
    """('none', None) | ('clean', hash) | ('dirty', str) | ('bad-json', None)."""
    if not f.endswith(".json"):
        return "none", None
    try:
        d = json.load(open(f, encoding="utf8"))
    except (OSError, ValueError):
        return "bad-json", None
    s = d.get("stamp") if isinstance(d, dict) else None
    c = s.get("commit") if isinstance(s, dict) else None
    if not isinstance(c, str):
        return "none", None
    if HEX.fullmatch(c):
        return "clean", c
    return ("dirty", c) if "-dirty" in c else ("none", None)


def same(a, b):
    return a.startswith(b) or b.startswith(a)


def classify_row(cur, src, files, exclude):
    """(action, stamp or None) for one row with a well-formed shape."""
    if exclude & set(files):
        return "skip-excluded", None
    bad = unresolved(src)
    if bad:
        return "FLAG-unresolved", ", ".join(bad)
    if not files:
        return ("skip-no-stamp" if src.startswith("same") else "skip-no-path"), None
    stamps, regen = {}, False
    for f in files:
        kind, c = stamp_of(f)
        if kind == "bad-json":
            return "FLAG-bad-json", f
        if kind == "dirty":  # a dirty stamp is a flag wherever it appears, also in not-regenerable files
            return "FLAG-dirty", c
        if f.startswith("results/") and restamp.classify(Path(f))[0] == "not_regenerable":
            continue
        regen = True
        if kind == "clean":
            stamps[f] = c
    if not stamps:
        if cur == "":
            return "FLAG-blank", None
        return ("skip-no-stamp" if regen else "skip-not-regenerable"), None
    vals = sorted(set(stamps.values()))
    if len(vals) > 1:
        return "FLAG-multi", ", ".join(vals)
    s = vals[0]
    if not commits.exists(s):
        return "FLAG-missing", s
    if cur and same(cur, s):
        return "ok", s
    return ("update" if cur == "" or HEX.fullmatch(cur) else "skip-cell"), s


def cells_of(line):
    core = line.strip()
    return [c.strip() for c in (core[1:-1] if core.startswith("|") and core.endswith("|") else core).split("|")]


def plan(exclude=()):
    """(rows, skipped_tables). Each table's header row says which columns are Commit and the source."""
    lines = Path(LEDGER).read_bytes().decode("utf8").splitlines()
    exclude = {Path(e).as_posix() for e in exclude}
    rows, skipped, prev, hdr, i = [], 0, [], None, 0
    while i < len(lines):
        ln = lines[i]
        if not ln.startswith("|"):
            hdr = None
        elif i + 1 < len(lines) and SEP.match(lines[i + 1]) and not SEP.match(ln):
            names = cells_of(ln)
            ci = names.index("Commit") if "Commit" in names else None
            si = next((k for k, n in enumerate(names) if n.startswith("Result file")), None)
            hdr = (len(names), ci, si) if ci is not None and si is not None else None
            skipped += hdr is None
            i += 1  # the separator line
        elif hdr:
            n, ci, si = hdr
            c = cells_of(ln)
            r = {"n": i, "id": c[0], "files": [], "ledger": "", "stamp": None, "ci": ci}
            if len(c) != n:
                r.update(action="FLAG-shape", stamp=f"{len(c)} cells, header has {n}")
            else:
                src = c[si]
                files = files_of(src) or (prev if src.startswith("same") else [])
                prev = files or prev
                r.update(files=files, ledger=c[ci])
                r["action"], r["stamp"] = classify_row(c[ci], src, files, exclude)
            rows.append(r)
        i += 1
    return rows, skipped


def _swap(body, ci, new):
    """body with cell ci (as cells_of counts it) replaced; the rest of the line is untouched."""
    lead = len(body) - len(body.lstrip())
    core = body.strip()
    parts = core[1:-1].split("|")
    old = parts[ci]
    parts[ci] = old.replace(old.strip(), new, 1) if old.strip() else f" {new} "
    out = body[:lead] + "|" + "|".join(parts) + "|" + body[lead + len(core):]
    assert cells_of(out)[ci] == new and [c for k, c in enumerate(cells_of(out)) if k != ci] == [
        c for k, c in enumerate(cells_of(body)) if k != ci], "commit cell swap touched another cell"
    return out


def write(rows):
    """Rewrite commit cells of update rows; verify; return False (original restored) on any surprise."""
    path = Path(LEDGER)
    orig = path.read_bytes()
    raw = orig.decode("utf8").splitlines(keepends=True)
    upd = {r["n"]: r for r in rows if r["action"] == "update"}
    for n, r in upd.items():
        body = raw[n].rstrip("\r\n")
        raw[n] = _swap(body, r["ci"], r["stamp"]) + raw[n][len(body):]
    new = "".join(raw).encode("utf8")
    try:
        path.write_bytes(new)
        ol, nl = orig.decode("utf8").splitlines(keepends=True), new.decode("utf8").splitlines(keepends=True)
        ok = len(ol) == len(nl)
        for n, (a, b) in enumerate(zip(ol, nl)):
            if a != b:
                pa, pb = cells_of(a), cells_of(b)
                ok &= n in upd and len(pa) == len(pb) and all(
                    x == y for k, (x, y) in enumerate(zip(pa, pb)) if k != upd[n]["ci"])
        rows2, _ = plan()
        flags = lambda rs: Counter(r["action"] for r in rs if r["action"].startswith("FLAG"))
        ok &= all(r["action"] != "update" for r in rows2 if r["n"] in upd) and flags(rows2) == flags(rows)
    except BaseException:
        path.write_bytes(orig)
        raise
    if not ok:
        path.write_bytes(orig)
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--allow-flags", action="store_true")
    ap.add_argument("--exclude", nargs="*", default=[], metavar="FILE")
    a = ap.parse_args(argv)
    rows, skipped = plan(a.exclude)
    flags = [r for r in rows if r["action"].startswith("FLAG")]
    for r in flags:
        print(f"{r['action']}  {r['id']}  ledger {r['ledger'] or '-'}  {r['stamp']}  {', '.join(r['files'])}")
    print("; ".join(f"{k} {v}" for k, v in sorted(Counter(r["action"] for r in rows).items())),
          f"; tables without Commit and source columns skipped {skipped}")
    if a.write:
        if flags and not a.allow_flags:
            print("refusing to write: FLAG rows exist (use --allow-flags)")
            return FLAG_EXIT
        if not write(rows):
            print("post-write check failed: ledger restored, nothing written")
            return FLAG_EXIT
        print(f"updated {sum(r['action'] == 'update' for r in rows)} rows")
        return 0
    return FLAG_EXIT if flags else 0


if __name__ == "__main__":
    sys.exit(main())
