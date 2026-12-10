"""Helpers for the mechanical verification checks in scripts/verify (tooling, ORIGINAL).

Run as: python scripts/verify/vhelp.py <command> [args]   (cwd does not matter)
Every command prints evidence lines "FAIL <where> | <what>", "BLOCKED | <why>" or "ok ..." and exits
0 = pass, 1 = fail, 2 = blocked. The shell checks combine these and print at most 3 lines.
"""
import fnmatch
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

VERIFY = Path(__file__).resolve().parent
PROJ = VERIFY.parents[1]
os.chdir(PROJ)
sys.path.insert(0, str(PROJ))

# internal process notes; the ledger (checked by V2 LEVELs 1-3, so V7 would only flag its own ids,
# commits and hashes); the frozen Phase 1 proposal (I1: never changed, V3 blocks any edit)
EXEMPT_DOCS = ("docs/process/", "docs/phase2/", "docs/CLAIMS_LEDGER.md", "proposal/")
PROTECTED = ("dataset/", "proposal/")
PROTECTED_FILES = ("SHAHID_Phase1_Proposal.pdf",)
IMAGE = {".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", ".pdf"}
FIG_DIRS = ("docs/figures/", "results/figs/", "proposal/figures/")


# ---------------------------------------------------------------- common
def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf8", errors="replace", **kw)


def git(*args):
    return run(["git", "-c", "core.quotepath=false", *args])


def base():
    """VERIFY_BASE if set, else the merge-base of HEAD with phase2 (or origin/phase2)."""
    v = os.environ.get("VERIFY_BASE")
    if v:
        return git("rev-parse", "--verify", "-q", v + "^{commit}").stdout.strip() or None
    for b in ("phase2", "origin/phase2"):
        if git("rev-parse", "--verify", "-q", b + "^{commit}").returncode == 0:
            return git("merge-base", "HEAD", b).stdout.strip() or None
    return None


def task_arg(argv):
    return argv[0] if argv else os.environ.get("VERIFY_TASK", "baseline")


def load_yaml(p):
    import yaml
    try:
        d = yaml.safe_load(Path(p).read_text(encoding="utf8")) or {}
    except (OSError, yaml.YAMLError) as e:
        finish(blocked=f"manifest unreadable: {Path(p).name}: {e}"[:200])
    if not isinstance(d, dict):
        finish(blocked=f"manifest {Path(p).name} is not a mapping")
    return d


def manifest(task):
    p = VERIFY / "tasks" / f"{task}.yaml"
    return load_yaml(p) if p.exists() else {}


def changed(b):
    """[(status, path)] changed in b...HEAD, paths relative to the project; a rename is delete + add."""
    out = git("diff", "--name-status", "--no-renames", "--relative", "-z", f"{b}...HEAD").stdout
    parts = [x for x in out.split("\0") if x]
    return [(parts[i][0], parts[i + 1]) for i in range(0, len(parts) - 1, 2)]


def show(rev, path):
    """Bytes of path (relative to the project) at rev, or None if it does not exist there."""
    r = subprocess.run(["git", "show", f"{rev}:./{path}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def finish(fails=(), ok=(), blocked=None):
    if blocked:
        print(f"BLOCKED | {blocked}")
        sys.exit(2)
    fails = list(fails)
    if fails:
        lines = [f"FAIL {w} | {what}" for w, what in fails]
        if len(lines) > 3:
            lines = lines[:2] + [f"FAIL - | {len(lines) - 2} more failures not shown"]
        print("\n".join(lines))
        sys.exit(1)
    print("\n".join(list(ok)[:3]) or "ok")
    sys.exit(0)


def first_line_with(needle, paths):
    for p in paths:
        try:
            for ln, line in enumerate(Path(p).read_text(encoding="utf8", errors="ignore").splitlines(), 1):
                if needle in line:
                    return f"{Path(p).as_posix()}:{ln}"
        except OSError:
            pass
    return "-"


def py_files(*roots):
    """Python sources under roots, excluding tests/ and video/ folders."""
    out = []
    for r in roots:
        for p in sorted(Path(r).rglob("*.py")):
            if not {"tests", "video", "__pycache__"} & set(p.parts):
                out.append(p)
    return out


# ---------------------------------------------------------------- V2
def cmd_numbers(argv):
    """Parse a `python -m shahid.check_numbers` log: LEVEL 1 and 2 unmatched 0, LEVEL 3 violations 0,
    no untagged allowlist entry. LEVEL 4 is judged by cmd_level4 against the baseline."""
    lines = Path(argv[0]).read_text(encoding="utf8", errors="replace").splitlines()
    summary = {1: r"^LEVEL 1 .*unmatched (\d+)", 2: r"^LEVEL 2 .*unmatched (\d+)",
               3: r"^LEVEL 3 .*violations (\d+)", "allowlist": r"^ALLOWLIST: .*untagged (\d+)"}
    fails, ok, level = [], [], 1
    for line in lines:
        m = re.match(r"^LEVEL (\d) ", line)
        if m:
            level = int(m.group(1)) + 1
            continue
        if level == 1 and (m := re.match(r"^(\S+:\d+)\s+(\S+)\s+\| ", line)):
            fails.append((m.group(1), f"LEVEL 1: number {m.group(2)} matches no ledger entry or cited result"))
        elif level == 2 and (m := re.match(r"^ledger (\S+)\s+(\S+)\s+\| ", line)):
            fails.append((f"docs/CLAIMS_LEDGER.md {m.group(1)}", f"LEVEL 2: number {m.group(2)} not in the row's cited results"))
        elif level == 3 and (m := re.match(r"^(\S+:\d+)\s+(.+?)\s+\| estimate allows", line)):
            fails.append((m.group(1), f"LEVEL 3: rounding rule violated by {m.group(2)}"))
    for k, pat in summary.items():
        m = next((re.match(pat, x) for x in lines if re.match(pat, x)), None)
        if not m:
            last = lines[-1] if lines else "(no output)"
            fails.append(("shahid/check_numbers.py", f"no {'LEVEL ' + str(k) if k != 'allowlist' else 'ALLOWLIST'} summary (crashed?): {last[:120]}"))
        elif int(m.group(1)) and not any(w for w, what in fails if what.startswith(f"LEVEL {k}:")):
            fails.append(("shahid/check_numbers.py", m.group(0)))
        else:
            ok.append(m.group(0))
    if fails:
        finish(fails)
    finish(ok=["ok check_numbers LEVEL 1-3 clean, allowlist tagged"])


def level4_missing():
    from shahid import commits
    led = commits.check(commits.ledger_hashes())["missing"]
    st = commits.check(commits.stamp_hashes())["missing"]
    return led, st


def cmd_level4(argv):
    """Commits cited by the ledger or result stamps that are missing from git history must all be
    listed in level4_baseline.txt (history lost when the repository was re-imported)."""
    led, st = level4_missing()
    missing = sorted(set(led) | set(st))
    bl = VERIFY / "level4_baseline.txt"
    if argv and argv[0] == "--write":
        with open(bl, "w", encoding="utf8", newline="\n") as f:
            f.writelines(h + "\n" for h in missing)
        finish(ok=[f"ok wrote {len(missing)} hashes (ledger {len(led)}, stamps {len(st)})"])
    if not bl.exists():
        finish(blocked=f"{bl.name} missing: run vhelp.py level4 --write on the reference commit")
    known = set(bl.read_text(encoding="utf8").split())
    new = [h for h in missing if h not in known]
    if new:
        jsons = sorted(glob.glob("results/**/*.json", recursive=True))
        finish([(first_line_with(h, ["docs/CLAIMS_LEDGER.md", *jsons]),
                 f"LEVEL 4: cited commit {h} not in git history and not in level4_baseline.txt") for h in new])
    finish(ok=[f"ok LEVEL 4 missing commits (ledger {len(led)}, stamps {len(st)}) all in baseline of {len(known)}"])


def cmd_tables(argv):
    lines = Path(argv[0]).read_text(encoding="utf8", errors="replace").splitlines()
    rc = int(argv[1])
    summ = next((x for x in lines if x.startswith("TABLES:")), None)
    if rc == 0 and summ:
        finish(ok=[f"ok check_tables {summ}"])
    fails = [(m.group(1), f"table number {m.group(3)} unmatched [{m.group(2)}]")
             for x in lines if (m := re.match(r"^(\S+\.tex)\s+\[(.*)\]\s+(\S+)$", x))]
    finish(fails or [("shahid/check_tables.py", f"exit {rc}: {(lines[-1] if lines else '(no output)')[:120]}")])


# ---------------------------------------------------------------- V3
def stamp_date(data):
    try:
        d = json.loads(data.decode("utf8"))
    except (ValueError, UnicodeDecodeError, AttributeError):
        return None, "not valid JSON"
    if not (isinstance(d, dict) and isinstance(d.get("stamp"), dict) and d["stamp"].get("date")):
        return None, "no top-level stamp with a date"
    return str(d["stamp"]["date"]), None


def log_commit(rev, path):
    """The commit a hash-chained decision log cites: record.detector_version = '<method>@<commit>' on its
    first entry (the log's per-record stamp). For '<log>.anchor' the log next to it is read."""
    log = path[: -len(".anchor")] if path.endswith(".jsonl.anchor") else path
    if not log.endswith(".jsonl"):
        return None
    data = show(rev, log)
    if not data:
        return None
    try:
        first = json.loads(data.decode("utf8").splitlines()[0])
    except (ValueError, IndexError, UnicodeDecodeError):
        return None
    v = str((first.get("record") or {}).get("detector_version", "")) if isinstance(first, dict) else ""
    return v.rsplit("@", 1)[-1] if "@" in v else None


def cmd_v3(argv):
    task = task_arg(argv)
    b = base()
    if not b:
        finish(blocked="no base commit: set VERIFY_BASE or create branch phase2")
    fails = []
    prefix = git("rev-parse", "--show-prefix").stdout.strip()
    dirty = [x[3:].removeprefix(prefix) for x in
             git("status", "--porcelain", "--untracked-files=no", "--", ".").stdout.splitlines()]
    if dirty:
        fails.append((dirty[0], f"{len(dirty)} tracked file(s) with uncommitted changes: commit or revert first"))
    rows = changed(b)
    live = [(s, p) for s, p in rows if s != "D"]
    for s, p in rows:
        if p.startswith(PROTECTED) or p in PROTECTED_FILES:
            fails.append((p, "protected path changed (dataset/, proposal/ and the Phase 1 PDF are read-only)"))
    stamped_dirs = set()
    for s, p in live:
        if p.startswith("results/") and p.endswith(".json"):
            new, err = stamp_date(show("HEAD", p))
            if err:
                fails.append((p, f"changed result file has {err}"))
                continue
            old_bytes = show(b, p)
            old = stamp_date(old_bytes)[0] if old_bytes is not None else None
            if old == new:
                fails.append((p, f"result changed but stamp date {new} is the base version's (hand edit?)"))
                continue
            commit = str((json.loads(show("HEAD", p).decode("utf8")).get("stamp") or {}).get("commit", ""))
            if commit.endswith("-dirty"):
                fails.append((p, f"result stamp cites {commit}: generated from uncommitted code; commit the code, "
                                 "then regenerate with its command"))
                continue
            stamped_dirs.add(str(Path(p).parent.as_posix()))
    for s, p in live:
        if p.startswith("results/") and not p.endswith(".json") and Path(p).name != "README.md":
            d = Path(p).parent
            chain = {d.as_posix(), *(x.as_posix() for x in d.parents)}
            if not chain & stamped_dirs:
                c, c0 = log_commit("HEAD", p), log_commit(b, p)
                if c and c.endswith("-dirty"):
                    fails.append((p, f"log records cite {c}: generated from uncommitted code"))
                elif c and c != c0 and git("cat-file", "-e", c + "^{commit}").returncode == 0:
                    continue  # a regenerated hash-chained log, stamped per record
                elif c and c == c0:
                    fails.append((p, f"log changed but still cites the base version's commit {c} (hand edit?)"))
                else:
                    fails.append((p, "changed non-JSON result without a newly stamped JSON in its folder or a parent folder"))
    allowed = manifest(task).get("allowed_paths")
    if allowed:
        allowed = [*allowed, f"scripts/verify/tasks/{task}.yaml"]
        everything = git("diff", "--name-only", "--no-renames", "-z", f"{b}...HEAD").stdout.split("\0")
        for full in filter(None, everything):
            rel = full[len(prefix):] if full.startswith(prefix) else "../" + full
            if not any(fnmatch.fnmatchcase(rel, g) for g in allowed):
                fails.append((rel, f"outside allowed_paths of task {task}"))
    finish(fails, ok=[f"ok {len(rows)} changed files since {b[:7]}: no protected path, result stamps fresh and clean"
                      + (", inside allowed_paths" if allowed else "")])


# ---------------------------------------------------------------- V5
def cmd_get(argv):
    """Print a manifest value: a list as NUL-separated items, a scalar as text, nothing if absent."""
    d = load_yaml(argv[0])
    for k in argv[1].split("."):
        d = d.get(k) if isinstance(d, dict) else None
    if isinstance(d, list):
        sys.stdout.write("".join(str(x) + "\0" for x in d))
    elif d is not None:
        sys.stdout.write(str(d))


def normalized(path):
    p = Path(path)
    if p.suffix == ".json":
        from shahid.verify_repro import strip
        return strip(json.loads(p.read_text(encoding="utf8")))
    if p.suffix == ".jsonl":
        from shahid.verify_repro import strip
        return [strip(json.loads(x)) for x in p.read_text(encoding="utf8").splitlines() if x.strip()]
    if p.suffix == ".parquet":
        import pandas as pd
        return pd.read_parquet(p)
    data = p.read_bytes()
    if b"\0" not in data:
        data = data.replace(b"\r\n", b"\n")  # text written on Windows compares equal to the committed LF
    return hashlib.sha256(data).hexdigest()


def cmd_compare(argv):
    """compare <committed dir> <regenerated project dir> <outputs...>"""
    ref, new, outs = Path(argv[0]), Path(argv[1]), argv[2:]
    fails = []
    for o in outs:
        if not (new / o).exists():
            fails.append((o, "declared output not produced by the determinism cmd"))
            continue
        try:
            a, b = normalized(ref / o), normalized(new / o)
            same = a.equals(b) if hasattr(a, "equals") else a == b
        except Exception as e:  # unreadable output
            fails.append((o, f"cannot compare: {type(e).__name__}: {e}"[:160]))
            continue
        if not same:
            fails.append((o, "regenerated output differs from the committed one (stamps ignored)"))
    finish(fails, ok=[f"ok {len(outs)} outputs regenerated identically (stamps ignored)"])


# ---------------------------------------------------------------- V6
CREW = re.compile(r"crew|dispatch|disconnect", re.I)
ACT = re.compile(r"\b(?:dispatch|send)_crews?\b|\bdisconnect_(?:customer|meter|supply)s?\b|\bcut_(?:supply|power)\b"
                 r"|\bremote_disconnect\b")


def cmd_v6(argv):
    import yaml
    path = "configs/escalation.yaml"
    fails = []
    try:
        cfg = yaml.safe_load(open(path, encoding="utf8")) or {}
    except (OSError, yaml.YAMLError) as e:
        finish([(path, f"cannot read escalation table: {e}"[:160])])
    text = Path(path).read_text(encoding="utf8").splitlines()
    for r in cfg.get("rules") or []:
        rid = str(r.get("id", "?"))
        where = next((f"{path}:{i}" for i, x in enumerate(text, 1) if re.search(rf"id:\s*{re.escape(rid)}\b", x)), path)
        if str(r.get("handled_by", "")).upper() == "HUMAN":
            continue
        cause = (r.get("when") or {}).get("cause")
        causes = [str(c).upper() for c in (cause if isinstance(cause, list) else [cause])] if cause else None
        why = []
        if causes is None:
            why.append("no cause condition, so it also covers OUTAGE")
        else:
            why += [f"cause {c}" for c in causes if "OUTAGE" in c or "H5" in c or "INTEGRITY" in c]
        if CREW.search(str(r.get("action", ""))):
            why.append("action mentions crew/dispatch/disconnect")
        if why:
            fails.append((where, f"rule {rid} is {r.get('handled_by')} but must be HUMAN: {'; '.join(why)}"))
    hb = str((cfg.get("default") or {}).get("handled_by", ""))
    if hb.upper() != "HUMAN":
        fails.append((path, f"default handled_by is {hb or 'missing'}, must be HUMAN"))
    for p in py_files("shahid", "ui"):
        for ln, line in enumerate(p.read_text(encoding="utf8", errors="ignore").splitlines(), 1):
            if ACT.search(line):
                fails.append((f"{p.as_posix()}:{ln}", f"code that would dispatch a crew or disconnect: {line.strip()[:80]}"))
    finish(fails, ok=[f"ok escalation: {len(cfg.get('rules') or [])} rules, no automated outage/crew/integrity action, default HUMAN; no dispatch code"])


# ---------------------------------------------------------------- V7
def cmd_v7(argv):
    b = base()
    if not b:
        finish(blocked="no base commit: set VERIFY_BASE or create branch phase2")
    from shahid.check_numbers import DOCS
    builtin = {Path(x).as_posix() for x in DOCS}
    docs = [p for s, p in changed(b) if s != "D" and p.endswith((".md", ".tex"))
            and p not in builtin and not p.startswith(EXEMPT_DOCS)]
    fails = []
    for d in docs:
        r = run([sys.executable, "-m", "shahid.check_numbers", "--doc", d])
        out = r.stdout.splitlines()
        if not any(x.startswith("EXTERNAL (") for x in out):
            fails.append((d, f"check_numbers --doc crashed: {((r.stderr or r.stdout).strip().splitlines() or ['?'])[-1][:120]}"))
            continue
        for x in out:
            m = re.match(r"^(.+) paragraph (\d+)\s+(\S+)\s+\| ", x)
            if m:
                fails.append((f"{d}:{m.group(2)}", f"number {m.group(3)} matches no ledger entry or cited result"))
    finish(fails, ok=[f"ok {len(docs)} changed docs outside the built-in list checked, all numbers matched"])


# ---------------------------------------------------------------- V8
BANNED = {"anthropic", "openai", "langchain", "langchain_core", "langchain_community", "transformers",
          "requests", "httpx", "aiohttp", "socket", "urllib3", "google.generativeai", "google.genai",
          "urllib.request", "http.client"}
CALLS = re.compile(r"\burlopen\s*\(|\burllib\.request\b|\bsocket\.(?:socket|create_connection)\b"
                   r"|\bcreate_connection\s*\(|(?:__import__|import_module)\(\s*['\"](?:anthropic|openai|"
                   r"langchain|transformers|requests|httpx|aiohttp|socket|urllib\.request|google\.generativeai)")


def banned(mod):
    return any(mod == b or mod.startswith(b + ".") for b in BANNED)


def cmd_v8(argv):
    fails, n = [], 0
    for p in py_files("shahid", "ui"):
        n += 1
        for ln, line in enumerate(p.read_text(encoding="utf8", errors="ignore").splitlines(), 1):
            code = line.split("#", 1)[0]
            hit = None
            if m := re.match(r"^\s*import\s+(.+)", code):
                mods = [x.split(" as ")[0].strip() for x in m.group(1).split(",")]
                hit = next((x for x in mods if banned(x)), None)
            elif m := re.match(r"^\s*from\s+([\w.]+)\s+import\s+(.+)", code):
                names = [x.split(" as ")[0].strip(" ()") for x in m.group(2).split(",")]
                hit = next((f"{m.group(1)}.{x}" for x in ["", *names] if banned(f"{m.group(1)}.{x}".rstrip("."))), None)
            if hit is None and CALLS.search(code):
                hit = CALLS.search(code).group(0)
            if hit:
                fails.append((f"{p.as_posix()}:{ln}", f"network/LLM client: {hit.rstrip('.')}"))
    finish(fails, ok=[f"ok {n} sources in shahid/ and ui/: no LLM or network client"])


# ---------------------------------------------------------------- run_all
def cmd_runall(argv):
    """runall <task> <logdir> <ids...>: the JSON contract from <logdir>/<id>.{out,rc,cmd}."""
    task, logdir, ids = argv[0], Path(argv[1]), argv[2:]
    checks, failures = [], []
    for i in ids:
        rd = lambda ext: (logdir / f"{i}.{ext}").read_text(encoding="utf8", errors="replace") \
            if (logdir / f"{i}.{ext}").exists() else ""
        out = [x for x in rd("out").splitlines() if x.strip()]
        try:
            rc = int(rd("rc").strip())
        except ValueError:
            rc = 2
        rc = rc if rc in (0, 1, 2) else 2
        checks.append({"id": i, "cmd": rd("cmd").strip(), "exit": rc, "evidence": "\n".join(out[-3:])})
        if rc == 1:
            f = [m for x in out if (m := re.match(r"^FAIL (.*?) \| (.*)$", x))]
            failures += [{"id": i, "what": m.group(2), "where": m.group(1)} for m in f] or \
                [{"id": i, "what": out[-1] if out else "exit 1", "where": ""}]
    codes = [c["exit"] for c in checks]
    verdict = "FAIL" if 1 in codes else "BLOCKED" if 2 in codes else "PASS"
    sha = git("rev-parse", "--short", "HEAD").stdout.strip()
    print(json.dumps({"task": task, "commit": sha, "verdict": verdict, "checks": checks, "failures": failures}))
    sys.exit({"PASS": 0, "FAIL": 1, "BLOCKED": 2}[verdict])


COMMANDS = {"numbers": cmd_numbers, "level4": cmd_level4, "tables": cmd_tables, "v3": cmd_v3, "get": cmd_get,
            "compare": cmd_compare, "v6": cmd_v6, "v7": cmd_v7, "v8": cmd_v8, "runall": cmd_runall}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(f"BLOCKED | usage: vhelp.py {{{','.join(COMMANDS)}}} ...")
        sys.exit(2)
    COMMANDS[sys.argv[1]](sys.argv[2:])
