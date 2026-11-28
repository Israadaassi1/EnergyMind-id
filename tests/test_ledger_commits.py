"""ledger_commits: classification, --write touches only commit cells, refuses on FLAG, --exclude (SIMULATED data)."""
import json
import subprocess
from pathlib import Path

import pytest

from shahid import ledger_commits as lc

HEAD = "| ID | Claim | Result file | Command | Commit | Config hash |\r\n|----|---|---|---|---|---|\r\n"


def row(i, src, commit):
    return f"| {i} | claim 1.5 | {src} | `cmd` | {commit} | abc123abc123 |\r\n"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                                    capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    Path("results/tunisia").mkdir(parents=True)
    Path("docs").mkdir()
    Path("results/a.json").write_text(json.dumps({"stamp": {"commit": "REAL"}}))
    git("add", "."), git("commit", "-qm", "x")
    real = git("rev-parse", "--short", "HEAD")
    for f, st in (("a", real), ("b", "1234567"), ("c", real), ("d", "7654321")):
        Path(f"results/{f}.json").write_text(json.dumps({"stamp": {"commit": st}}))
    Path("results/tunisia/t.json").write_text(json.dumps({"stamp": {"commit": real}}))
    Path("results/log.jsonl").write_text("{}\n")
    rows = [row("R-OK", "results/a.json (`k`)", real), row("R-UP", "results/c.json", "aaaaaaa"),
            row("R-SAME", "same", "aaaaaaa"), row("R-NOSTAMP", "results/log.jsonl", "aaaaaaa"),
            row("R-NR", "results/tunisia/t.json", "aaaaaaa"), row("R-MISS", "results/b.json", "aaaaaaa"),
            row("R-MULTI", "results/a.json, results/d.json", "aaaaaaa")]
    Path("docs/CLAIMS_LEDGER.md").write_bytes((HEAD + "".join(rows)).encode())
    return real


def acts():
    return {r["id"]: r["action"] for r in lc.plan()}


def test_classification(repo):
    assert acts() == {"R-OK": "ok", "R-UP": "update", "R-SAME": "update", "R-NOSTAMP": "skip-no-stamp",
                      "R-NR": "skip-not-regenerable", "R-MISS": "FLAG-missing", "R-MULTI": "FLAG-multi"}


def test_dry_run_fails_on_flag_and_writes_nothing(repo):
    before = Path(lc.LEDGER).read_bytes()
    assert lc.main([]) == 1
    assert Path(lc.LEDGER).read_bytes() == before


def test_write_refuses_on_flag(repo):
    before = Path(lc.LEDGER).read_bytes()
    assert lc.main(["--write"]) == 1
    assert Path(lc.LEDGER).read_bytes() == before


def test_write_changes_only_commit_cells(repo):
    before = Path(lc.LEDGER).read_bytes().decode().split("\r\n")
    assert lc.main(["--write", "--allow-flags"]) == 0
    after = Path(lc.LEDGER).read_bytes().decode().split("\r\n")
    changed = {b.split("|")[1].strip(): (b, a) for b, a in zip(before, after) if a != b}
    assert set(changed) == {"R-UP", "R-SAME"}
    for b, a in changed.values():
        assert a == b.replace("| aaaaaaa |", f"| {repo} |")
    assert b"\r\n" in Path(lc.LEDGER).read_bytes() and b"\n" not in Path(lc.LEDGER).read_bytes().replace(b"\r\n", b"")


def test_exclude(repo):
    a = {r["id"]: r["action"] for r in lc.plan(["results/c.json"])}
    assert a["R-UP"] == "skip-excluded" and a["R-SAME"] == "skip-excluded" and a["R-OK"] == "ok"
