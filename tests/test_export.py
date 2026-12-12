"""The judge export (D8): the dry run lists what a judge needs and nothing internal; the LEVEL 4 baseline
generator for the export lists every commit cited by the ledger or a stamp. Fast: no clone, no network."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(BASH is None, reason="bash is missing")


def _dry_run():
    r = subprocess.run([BASH, "scripts/export_submission.sh", "--dry-run"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf8")
    assert r.returncode == 0, r.stderr
    return r.stdout.splitlines()


def test_dry_run_lists_judge_material_and_leaves_internal_out():
    files = _dry_run()
    for need in ("READ_ME_FIRST.md", "report/main.tex", "submission/Presentation.pdf", "schemas/bulletin.schema.json", "web/shahid_demo.html"):
        assert need in files, need
    tasks = sorted(f for f in files if f.startswith("scripts/verify/tasks/"))
    assert tasks == ["scripts/verify/tasks/README.md", "scripts/verify/tasks/baseline.yaml"]  # CI runs the baseline contract
    for left_out in ("CLAUDE.md", "docs/PHASE2_STATUS.md"):
        assert left_out not in files
    assert not [f for f in files if f.startswith(("docs/phase2/", ".claude/", "docs/PHASE2_"))]
    kept = ("docs/process/protocols/", "docs/process/LOST_HISTORY.md", "docs/process/findings/",
            "docs/process/decisions/", "docs/process/checkpoints/", "docs/process/people_study/",
            "docs/process/business_sources.md", "docs/process/phase2_candidates.md",
            "docs/process/reviews/T04_compare.md")
    assert not [f for f in files if f.startswith("docs/process/") and not f.startswith(kept)]
    for internal in ("docs/process/SESSION_LOG.md", "docs/process/reviews/G3.md", "docs/process/briefs/T17.md"):
        assert internal not in files, internal


def test_export_baseline_generator_lists_every_cited_commit():
    """The export's baseline is the union that the build script writes (same expression)."""
    from shahid import commits
    cited = set(commits.ledger_hashes(ROOT / "docs/CLAIMS_LEDGER.md")) | set(commits.stamp_hashes(ROOT / "results"))
    assert cited, "the ledger and the stamps cite commits"
    script = (ROOT / "scripts/export_submission.sh").read_text(encoding="utf8")
    assert "set(commits.ledger_hashes()) | set(commits.stamp_hashes())" in script
    # in a one-commit repository nothing resolves, so every cited hash would be new without the baseline
    from shahid.check_numbers import level4_new
    assert level4_new(sorted(cited), cited) == []
