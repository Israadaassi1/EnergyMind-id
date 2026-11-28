"""ledger_commits: classification, --write touches only commit cells, refuses on FLAG, --exclude (SIMULATED data)."""
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from shahid import check_numbers
from shahid import ledger_commits as lc

ROOT = Path(__file__).resolve().parents[1]
HEAD = "| ID | Claim | Result file (JSON path) | Command | Commit | Config hash |\r\n|----|---|---|---|---|---|\r\n"


def row(i, src, commit, claim="claim 1.5"):
    return f"| {i} | {claim} | {src} | `cmd` | {commit} | abc123abc123 |\r\n"


def put(rows, head=HEAD):
    Path("docs/CLAIMS_LEDGER.md").write_bytes((head + "".join(rows)).encode())


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                                    capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    Path("results/tunisia").mkdir(parents=True)
    Path("docs").mkdir()
    Path("results/a.json").write_text("{}")
    git("add", "."), git("commit", "-qm", "x")
    real = git("rev-parse", "--short", "HEAD")
    for f, st in (("a", real), ("b", "1234567"), ("c", real), ("d", "7654321"), ("e", real + "-dirty")):
        Path(f"results/{f}.json").write_text(json.dumps({"stamp": {"commit": st}}))
    Path("results/tunisia/t.json").write_text(json.dumps({"stamp": {"commit": real}}))
    Path("results/log.jsonl").write_text("{}\n")
    Path("results/bad.json").write_text("{not json")
    put([row("R-OK", "results/a.json (`k`)", real), row("R-UP", "results/c.json", "aaaaaaa"),
         row("R-SAME", "same", "aaaaaaa"), row("R-NOSTAMP", "results/log.jsonl", "aaaaaaa"),
         row("R-NR", "results/tunisia/t.json", "aaaaaaa"), row("R-MISS", "results/b.json", "aaaaaaa"),
         row("R-MULTI", "results/a.json, results/d.json", "aaaaaaa"),
         row("R-DIRTY", "results/e.json", "aaaaaaa"), row("R-BLANK", "results/c.json", ""),
         row("R-BLANK2", "results/log.jsonl", ""), row("R-GONE", "results/nope.json", "aaaaaaa"),
         row("R-BAD", "results/bad.json", "aaaaaaa"), row("R-NOPATH", "`r3`", "aaaaaaa"),
         row("R-PIPE", "results/c.json", "aaaaaaa", claim="a | b"),
         "| R-EXTRA | claim | `r3` | results/c.json | `cmd` | aaaaaaa | abc123abc123 |\r\n"])
    return real


def acts(**kw):
    return {r["id"]: r["action"] for r in lc.plan(**kw)[0]}


def test_classification(repo):
    assert acts() == {"R-OK": "ok", "R-UP": "update", "R-SAME": "update", "R-NOSTAMP": "skip-no-stamp",
                      "R-NR": "skip-not-regenerable", "R-MISS": "FLAG-missing", "R-MULTI": "FLAG-multi",
                      "R-DIRTY": "FLAG-dirty", "R-BLANK": "update", "R-BLANK2": "FLAG-blank",
                      "R-GONE": "FLAG-unresolved", "R-BAD": "FLAG-bad-json", "R-NOPATH": "skip-no-path",
                      "R-PIPE": "FLAG-shape", "R-EXTRA": "FLAG-shape"}


def test_exit_codes_and_no_write_on_flag(repo):
    before = Path(lc.LEDGER).read_bytes()
    assert lc.main([]) == 3
    assert lc.main(["--write"]) == 3
    assert Path(lc.LEDGER).read_bytes() == before


def test_clean_ledger_exits_0(repo):
    put([row("R-OK", "results/a.json", repo)])
    assert lc.main([]) == 0


def test_crash_exit_differs_from_3(repo):
    Path(lc.LEDGER).unlink()
    r = subprocess.run([sys.executable, "-m", "shahid.ledger_commits"], capture_output=True,
                       env={**os.environ, "PYTHONPATH": str(ROOT)})
    assert r.returncode not in (0, 3)


def test_write_changes_only_commit_cells(repo):
    before = Path(lc.LEDGER).read_bytes().decode().split("\r\n")
    assert lc.main(["--write", "--allow-flags"]) == 0
    after = Path(lc.LEDGER).read_bytes().decode().split("\r\n")
    changed = {b.split("|")[1].strip(): (b, a) for b, a in zip(before, after) if a != b}
    assert set(changed) == {"R-UP", "R-SAME", "R-BLANK"}
    for i, (b, a) in changed.items():
        pb, pa = b.split("|"), a.split("|")
        assert [k for k in range(len(pb)) if pb[k] != pa[k]] == [5]  # the Commit cell only; Config hash intact
        assert pa[5].strip() == repo
    assert b"\n" not in Path(lc.LEDGER).read_bytes().replace(b"\r\n", b"")


def test_exclude_on_write_path(repo):
    assert lc.main(["--write", "--allow-flags", "--exclude", "results/c.json"]) == 0
    t = Path(lc.LEDGER).read_text()
    assert "R-UP" in t and repo not in [l for l in t.splitlines() if "R-UP" in l][0]
    assert repo in [l for l in t.splitlines() if "R-OK" in l][0]
    assert acts(exclude=["results/c.json"])["R-BLANK"] == "skip-excluded"


def test_post_write_check_restores_original(repo, monkeypatch):
    before = Path(lc.LEDGER).read_bytes()
    monkeypatch.setattr(lc, "_swap", lambda body, ci, new: body.replace("abc123abc123", "zzz"))  # touches Config hash
    assert lc.main(["--write", "--allow-flags"]) == 3
    assert Path(lc.LEDGER).read_bytes() == before


def test_table_without_commit_column_is_skipped_and_counted(repo):
    put(["| a | b |\r\n"], head="| Cell | Other |\r\n|---|---|\r\n")
    assert lc.plan() == ([], 1)


def test_files_of_matches_check_numbers_level2():
    """Every file the ledger tool resolves is also one check_numbers level2 resolves for the same ledger."""
    os.chdir(ROOT)
    seen, real = set(), glob.glob
    check_numbers.glob = type("G", (), {"glob": staticmethod(lambda p: seen.update(Path(f).as_posix() for f in real(p)) or real(p))})
    try:
        check_numbers.level2(check_numbers.ledger_rows())
    finally:
        check_numbers.glob = glob
    mine = {f for r in lc.plan()[0] for f in r["files"] if f.endswith((".json", ".jsonl"))}
    assert mine and mine <= seen


def test_write_restores_original_when_replan_raises(repo, monkeypatch):
    before = Path(lc.LEDGER).read_bytes()
    monkeypatch.setattr(lc, "plan", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    rows = [{"n": 2, "ci": 4, "action": "update", "stamp": repo}]
    with pytest.raises(RuntimeError):
        lc.write(rows)
    assert Path(lc.LEDGER).read_bytes() == before


def test_unbalanced_brace_is_unresolved_not_a_crash(repo):
    put([row("R-BRACE", "results/cp6/{a.json", "aaaaaaa")])
    assert acts() == {"R-BRACE": "FLAG-unresolved"}


def test_double_pipe_row_is_shape_flag_and_swap_hits_the_commit_cell(repo):
    line = "|| R-DBL | claim | results/c.json | `cmd` | aaaaaaa | abc123abc123 |"
    put([line + "\r\n"])
    assert acts() == {"": "FLAG-shape"}
    out = lc._swap(line, 5, repo)  # the Commit cell as cells_of counts it (empty first cell)
    assert out == line.replace("| aaaaaaa |", f"| {repo} |")


def test_dirty_stamp_flagged_in_not_regenerable_file(repo):
    Path("results/tunisia/t.json").write_text(json.dumps({"stamp": {"commit": repo + "-dirty"}}))
    put([row("R-NRD", "results/tunisia/t.json", "aaaaaaa")])
    assert acts() == {"R-NRD": "FLAG-dirty"}
