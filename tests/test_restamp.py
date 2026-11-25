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
