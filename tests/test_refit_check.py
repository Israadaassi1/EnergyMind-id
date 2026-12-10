"""T46 (audit I-06): the read-only refit never writes a stamped file and compares like the stored one. SIMULATED.
The real refit (one baseline simulation) is run by the command itself; these tests replace the simulation and the
fit with the stored values, so they check the plumbing, the guard and the comparison, not the numbers."""
import hashlib
import json
from pathlib import Path

import pytest

from shahid import refit_check as R

ROOT = Path(__file__).resolve().parents[1]
STORED = ROOT / "results" / "detector_params.json"


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def test_output_under_results_is_refused_except_results_local(tmp_path):
    for bad in (ROOT / "results", ROOT / "results" / "p12", STORED.parent, ROOT / "proposal", ROOT / "dataset", ROOT):
        with pytest.raises(ValueError, match="I7"):
            R.out_dir(bad)
    assert R.out_dir(ROOT / "results" / "local" / "refit") == (ROOT / "results" / "local" / "refit").resolve()
    assert R.out_dir(tmp_path) == tmp_path.resolve()


def test_comparison_exact_tolerance_and_structure():
    s = {"a": 1.0, "b": [0.5, 2], "c": {"d": 3.0}, "k": 4}
    assert R.differences(s, json.loads(json.dumps(s))) == []
    near = {**s, "a": 1.0 + 1e-13}
    assert R.differences(s, near) == ["a"] and R.differences(s, near, exact=False) == []
    assert R.differences(s, {**s, "a": 1.1}, exact=False) == ["a"]
    assert R.differences(s, {**s, "b": [0.5]}) == ["b"]
    assert R.differences(s, {**s, "c": {"d": 3.0, "e": 1}}) == ["c.e"]
    assert R.differences(s, {**s, "k": True}) == ["k"]  # a bool is never a number here


def test_command_writes_only_its_own_file_and_matches_the_stored_fit(tmp_path, monkeypatch):
    stored = json.loads(STORED.read_text(encoding="utf8"))
    before = _sha(STORED)
    monkeypatch.setattr(R, "refit", lambda: json.loads(json.dumps(stored["fitted"])))
    assert R.main(["--out", str(tmp_path)]) == 0
    assert _sha(STORED) == before
    assert [p.name for p in tmp_path.iterdir()] == ["detector_params_refit.json"]
    rec = json.loads((tmp_path / "detector_params_refit.json").read_text(encoding="utf8"))
    assert rec["equal_exact"] and rec["equal_within_tolerance"] and rec["fitted"] == stored["fitted"]
    assert "SIMULATED" in rec["note"] and rec["stored_file"] == "results/detector_params.json"


def test_command_fails_when_the_refit_differs(tmp_path, monkeypatch):
    stored = json.loads(STORED.read_text(encoding="utf8"))["fitted"]
    monkeypatch.setattr(R, "refit", lambda: {**stored, "gap_sd": stored["gap_sd"] * 1.01})
    assert R.main(["--out", str(tmp_path)]) == 1
    rec = json.loads((tmp_path / "detector_params_refit.json").read_text(encoding="utf8"))
    assert rec["differ_beyond_tolerance"] == ["gap_sd"] and not rec["equal_exact"]


def test_refit_follows_the_fit_of_cp5_compare():
    """The same fit call and the same training rows as cp5_compare.main (the code it mirrors)."""
    import inspect
    from shahid import cp5_compare
    src, mine = inspect.getsource(cp5_compare.main), inspect.getsource(R.refit)
    rows = "rows[np.isin((rows // 672) % 4, [0, 1])]"
    assert rows in src and rows in mine
    assert 'scenario.load_cfg(CFG["baseline_config"])' in src and 'scenario.load_cfg(CFG["baseline_config"])' in mine
    assert "detect.fit(inputs_of(base)" in src and "detect.fit(inputs_of(base)" in mine
