"""verify_repro must not rewrite the tracked, ledger-cited results/repro_check*.json (finding 5a)."""
import hashlib
import subprocess
import sys
from pathlib import Path

from shahid import verify_repro


def test_report_goes_to_untracked_folder_unless_asked(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["verify_repro"])
    assert verify_repro.report_path("repro_check.json").as_posix() == "results/local/repro_check.json"
    monkeypatch.setattr(sys, "argv", ["verify_repro", "--write-tracked"])
    assert verify_repro.report_path("repro_check.json").as_posix() == "results/repro_check.json"


def test_compare_only_leaves_tracked_files_untouched():
    tracked = sorted(Path("results").glob("repro_check*.json")) + [Path("results/cp1_diversity.json")]
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
    r = subprocess.run([sys.executable, "-m", "shahid.verify_repro", "--compare-only"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked} == before
    assert Path("results/local/repro_check.json").exists()
    ignored = subprocess.run(["git", "check-ignore", "-q", "results/local/repro_check.json"]).returncode
    assert ignored == 0


def test_quick_stages_restore_identical_and_keep_changed(tmp_path, monkeypatch):
    """Fake stages: cp1 gets a new stamp only (restored byte for byte), cp3 gets a new value (kept, flagged)."""
    import json

    monkeypatch.chdir(tmp_path)
    res = Path("results")
    res.mkdir()
    orig = {}
    for f in [*verify_repro.JSON_STAGES.values()]:
        orig[f] = json.dumps({"stamp": {"date": "old"}, "v": 1}, indent=1).encode()
        (res / f).write_bytes(orig[f])
    log = json.dumps({"record": {"x": 1, "detector_version": "a"}}) + "\n"
    (res / "decision_log_demo.jsonl").write_text(log, encoding="utf8")

    def fake_run(cmd, **kw):
        mod = cmd[2]
        if mod == "shahid.cp1_diversity":
            (res / "cp1_diversity.json").write_text(json.dumps({"stamp": {"date": "new"}, "v": 1}, indent=1))
        elif mod == "shahid.cp3_checks":
            (res / "cp3_checks.json").write_text(json.dumps({"stamp": {"date": "new"}, "v": 2}, indent=1))
        elif mod == "shahid.explain":
            (res / "decision_log_demo.jsonl").write_text(log.replace('"a"', '"b"'), encoding="utf8")

    monkeypatch.setattr(verify_repro.subprocess, "run", fake_run)
    ref = tmp_path / "ref"
    ref.mkdir()
    out = {"checks": {}}
    verify_repro.quick_stages(ref, out)
    assert out["checks"] == {"cp1_diversity.json": True, "cp3_checks.json": False,
                             "cp5_gap.json": True, "decision_log_demo.jsonl": True}
    assert (res / "cp1_diversity.json").read_bytes() == orig["cp1_diversity.json"]  # restored
    assert (res / "cp5_gap.json").read_bytes() == orig["cp5_gap.json"]
    assert json.loads((res / "cp3_checks.json").read_text())["v"] == 2  # changed file left regenerated
    assert (res / "decision_log_demo.jsonl").read_text(encoding="utf8") == log  # detector_version ignored, restored
