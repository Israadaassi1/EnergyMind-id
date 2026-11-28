"""Fast test of the protocol-registration picker in video/build.py (a tmp git repo, no video environment)."""
import importlib.util
import subprocess
from pathlib import Path

import pytest

BUILD = Path(__file__).resolve().parent / "build.py"


def _load():
    spec = importlib.util.spec_from_file_location("shahid_video_build", BUILD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(repo, *args, env=None):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=repo,
                   check=True, capture_output=True, env=env)


def test_picks_first_commit_by_file_and_shows_no_author(tmp_path):
    prot = tmp_path / "docs/process/protocols"
    prot.mkdir(parents=True)
    (prot / "00_common_frame.md").write_text("a")
    (prot / "01_other.md").write_text("b")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "subject that says nothing useful")
    (prot / "00_common_frame.md").write_text("changed")  # a later edit must not become the pick
    _git(tmp_path, "commit", "-qam", "edit")
    first = subprocess.run(["git", "log", "--reverse", "--format=%h"], cwd=tmp_path, capture_output=True,
                           text=True).stdout.split()[0]
    mod = _load()
    mod.REPO = tmp_path
    out = mod.registrations(picks=("00_",))
    assert len(out) == 1 and out[0].endswith(f"00_common_frame · {first}")
    assert "t@example" not in out[0]


def test_empty_pick_fails_with_a_clear_message(tmp_path):
    (tmp_path / "docs/process/protocols").mkdir(parents=True)
    _git(tmp_path, "init", "-q")
    mod = _load()
    mod.REPO = tmp_path
    with pytest.raises(SystemExit) as e:
        mod.registrations(picks=("00_",))
    assert "no protocol registration" in str(e.value)
