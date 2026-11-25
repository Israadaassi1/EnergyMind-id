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
