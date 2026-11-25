"""models/MANIFEST.yaml: every artefact hashes to the manifest, loads, and has a model card (shahid/models.py)."""
import shutil

import yaml

from shahid import models


def test_manifest_verifies():
    assert models.verify() == []
    assert models.main(["verify"]) == 0


def test_load_detector_v1():
    p = models.load("detector_v1")
    assert 0 < p["thresholds"]["bayes"]["abstain_band"] < 0.5
    assert "prior_comms" in p["fitted"]


def test_hash_mismatch_and_bad_loader_fail(tmp_path, monkeypatch):
    m = yaml.safe_load(models.MANIFEST.read_text(encoding="utf8"))
    src = models.ROOT / m["models"]["detector_v1"]["path"]
    fake = tmp_path / "params.json"
    shutil.copy(src, fake)
    fake.write_text(fake.read_text(encoding="utf8").replace('"abstain_band": 0.03', '"abstain_band": 0.04'), encoding="utf8")
    m["models"]["detector_v1"]["path"] = str(fake)  # absolute path: ROOT / absolute = absolute
    mf = tmp_path / "MANIFEST.yaml"
    mf.write_text(yaml.safe_dump(m), encoding="utf8")
    assert any("sha256 mismatch" in b for b in models.verify(mf))
    m["models"]["detector_v1"]["sha256"] = models.sha256(fake)
    m["models"]["detector_v1"]["loader"] = "shahid.models:no_such_loader"
    mf.write_text(yaml.safe_dump(m), encoding="utf8")
    assert any("loader" in b and "failed" in b for b in models.verify(mf))
