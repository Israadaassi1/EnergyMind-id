"""restamp: the plan covers every result file, and compare catches values but not stamps (all SIMULATED)."""
import json

import pandas as pd

from shahid import restamp


def test_plan_covers_every_result_file():
    unc = [p.as_posix() for p in restamp.result_files() if restamp.classify(p)[0] == "uncovered"]
    assert unc == []


def test_plan_covers_every_stamped_command_and_leaves_out_only_documents():
    for p in restamp.result_files():
        kind, why = restamp.classify(p)
        assert kind in {"step", "not_regenerable", "left_out"}, p
        if kind != "step":
            assert why  # every file left out has a stated reason
    # the code of the cadence and Tunisia studies is absent, so those files cannot be regenerated
    assert restamp.classify(restamp.RESULTS / "tunisia/tn_eval.json")[0] == "not_regenerable"
    # documents are never rewritten by `run`
    assert not any(s["cmd"].split()[0] == "make_docs" for s in restamp.STEPS)
    assert not any(s["cmd"].split()[0] == "verify_repro" for s in restamp.STEPS)


def test_plan_steps_name_existing_modules():
    for s in restamp.STEPS:
        assert (restamp.Path("shahid") / (s["cmd"].split()[0] + ".py")).exists(), s["cmd"]


def _tree(root, value, stamp_date, df, log_version):
    (root / "a").mkdir(parents=True)
    json.dump({"stamp": {"commit": "x", "date": stamp_date}, "v": value}, open(root / "a/r.json", "w"))
    df.to_parquet(root / "a/t.parquet")
    e = {"seq": 0, "hash": log_version, "prev": "0", "log_id": log_version,
         "record": {"detector_version": log_version, "p": 1}}
    (root / "a/log.jsonl").write_text(json.dumps(e) + "\n", encoding="utf8")


def test_compare_catches_value_and_ignores_stamp(tmp_path):
    df = pd.DataFrame({"x": [1.0, 2.0]})
    _tree(tmp_path / "ref", 1, "2026-11-14", df, "bayes@old")
    _tree(tmp_path / "same", 1, "2026-11-26", df, "bayes@new")  # stamp and detector version differ only
    _tree(tmp_path / "json", 2, "2026-11-26", df, "bayes@new")
    _tree(tmp_path / "pq", 1, "2026-11-26", pd.DataFrame({"x": [1.0, 2.5]}), "bayes@new")
    assert restamp.compare("ref", tmp_path / "ref", tmp_path / "same") == []
    assert restamp.compare("ref", tmp_path / "ref", tmp_path / "json") == [("a/r.json", "value differs")]
    assert restamp.compare("ref", tmp_path / "ref", tmp_path / "pq") == [("a/t.parquet", "value differs")]
    (tmp_path / "same/a/log.jsonl").unlink()
    assert restamp.compare("ref", tmp_path / "ref", tmp_path / "same") == [("a/log.jsonl", "missing now")]


def test_finalize_restores_stamp_only_and_stops_on_value(tmp_path, monkeypatch):
    import subprocess
    import pytest
    run = lambda *a: subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)
    run("init", "-q"); run("config", "user.email", "t@t"); run("config", "user.name", "t")
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"stamp": {"date": "a"}, "v": 1}))
    run("add", "."); run("commit", "-qm", "x")
    committed = f.read_bytes()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(restamp, "_base_results", lambda base: _head(tmp_path))
    f.write_text(json.dumps({"stamp": {"date": "b"}, "v": 1}))
    restamp.finalize(["p.json"])
    assert f.read_bytes() == committed
    f.write_text(json.dumps({"stamp": {"date": "b"}, "v": 2}))
    with pytest.raises(SystemExit):
        restamp.finalize(["p.json"])
    assert json.loads(f.read_text())["v"] == 2


def _head(root):
    import subprocess
    out = root / "ref" / "results"
    out.mkdir(parents=True, exist_ok=True)
    (root / "ref" / "p.json").write_bytes(subprocess.run(["git", "show", "HEAD:p.json"], cwd=root,
                                                        capture_output=True).stdout)
    return out


def test_steps_reading_the_p2_cache_come_after_p2cache():
    names = [s["cmd"].split()[0] for s in restamp.STEPS]
    first = names.index("p2cache")
    for i, n in enumerate(names):
        if n == "p2cache":
            continue
        src = (restamp.Path("shahid") / (n + ".py")).read_text(encoding="utf8")
        if "shahid.p2cache" in src or "results/p2/cache" in src:
            assert i > first, f"step {i + 1} ({n}) reads results/p2/cache before p2cache builds it"
