"""Three-node collective defence on files (T41): what the coordinator accepts or excludes and why, the median
aggregate, the fallback below three bulletins, and tighten-only receipt (no node's interval ever narrows).
SIMULATED; a demonstration, never a measurement."""
import json
from pathlib import Path

import numpy as np
import pytest

from shahid import bulletin, collective as C, explain, sharing
from shahid import p13_poisoning as P

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    base = tmp_path_factory.mktemp("collective")
    return {r: (C.run(r, out=base / r), base / r) for r in C.RUNS}


def test_honest_exchange_publishes_the_median_and_never_narrows(runs):
    s, _ = runs["honest"]
    assert all(r["accepted"] for r in s["received"]) and len(s["received"]) == 3
    local = C.local_vectors()
    assert np.allclose(s["aggregate"], np.median([local[n] for n in C.NODES], 0))
    for r in s["receipts"]:
        assert r["narrowed"] == 0
        assert np.allclose(r["adopted"], sharing.accept(local[r["node"]], s["aggregate"]))


def test_insider_poisoning_is_accepted_but_cannot_narrow_any_node(runs):
    s, _ = runs["poisoned"]
    assert all(r["accepted"] for r in s["received"])  # a valid key signs a harmful vector: signatures cannot stop it
    local = C.local_vectors()
    honest_median = np.median([local[n] for n in C.NODES], 0)
    assert (np.array(s["aggregate"])[sharing.WIDEN] <= honest_median[sharing.WIDEN] + 1e-12).all()  # pulled down
    for r in s["receipts"]:
        a, mine = np.array(r["adopted"]), local[r["node"]]
        assert r["narrowed"] == 0 and (a >= mine - 1e-12).all()  # tighten-only: never below the local fit
        assert np.allclose(a[~sharing.WIDEN], mine[~sharing.WIDEN])  # rho never taken from peers


@pytest.mark.parametrize("name, reason", [("tampered", "signature"), ("privacy", "schema")])
def test_a_rejected_bulletin_is_logged_and_every_node_keeps_its_local_fit(runs, name, reason):
    s, out = runs[name]
    bad = [r for r in s["received"] if not r["accepted"]]
    assert [r["node"] for r in bad] == [C.NODES[C.ATTACKER]] and bad[0]["reason"].startswith(reason)
    assert s["aggregate"] is None  # two valid bulletins are fewer than MIN_PEERS
    local = C.local_vectors()
    for r in s["receipts"]:
        assert r["kept_local"] and np.allclose(r["adopted"], local[r["node"]])
    log = [json.loads(x) for x in (out / "exchange_log.jsonl").read_text(encoding="utf8").splitlines()]
    assert any(e["kind"] == "bulletin" and not e["accepted"] and e["reason"].startswith(reason) for e in log)
    assert any(e["kind"] == "aggregate" and not e["published"] for e in log)


def test_no_meter_field_reaches_the_aggregate_or_the_log(runs):
    s, out = runs["privacy"]
    sent = json.loads((out / "bulletins" / f"{C.NODES[C.ATTACKER]}.json").read_text(encoding="utf8"))
    assert sent["meter_id"] == "m042" and not bulletin.is_valid(sent)
    assert "m042" not in (out / "exchange_log.jsonl").read_text(encoding="utf8")
    assert "m042" not in json.dumps(s["aggregate"])


def test_every_exchange_log_verifies_and_an_edit_breaks_it(runs, tmp_path):
    for name, (s, out) in runs.items():
        assert s["log_ok"], name
    lp = tmp_path / "log.jsonl"
    lp.write_bytes((runs["honest"][1] / "exchange_log.jsonl").read_bytes())
    (tmp_path / "log.jsonl.anchor").write_bytes((runs["honest"][1] / "exchange_log.jsonl.anchor").read_bytes())
    lines = lp.read_text(encoding="utf8").splitlines()
    lines[0] = lines[0].replace('"accepted": true', '"accepted": false').replace('"accepted":true', '"accepted":false')
    lp.write_text("\n".join(lines) + "\n", encoding="utf8")
    assert not explain.verify_log(lp)[0]


def test_coordinator_rejects_an_unknown_node_and_a_foreign_key():
    vec = C.local_vectors()[C.NODES[0]]
    stranger = bulletin.build(vec, "n-ffff", 1, 7, 0, key=C.node_key("n-ffff"))
    assert C.check(stranger) == (False, "unknown node n-ffff")
    forged = bulletin.build(vec, C.NODES[0], 1, 7, 0, key=C.node_key(C.NODES[1]))
    ok, reason = C.check(forged)
    assert not ok and reason.startswith("signature")


def test_local_vectors_are_the_stored_protocol_13_fits():
    z = np.load(ROOT / P.EVIDENCE, allow_pickle=False)
    local = C.local_vectors()
    for i, n in enumerate(C.NODES):
        assert np.array_equal(local[n], z["honest"][i]) and P.valid(local[n])


def test_runs_write_only_under_the_chosen_folder_and_the_default_is_ignored(runs):
    _, out = runs["honest"]
    assert sorted(p.name for p in out.iterdir()) == ["bulletins", "exchange_log.jsonl", "exchange_log.jsonl.anchor",
                                                      "summary.json"]
    assert C.OUT == ROOT / "ui" / "collective" and "ui/collective/" in (ROOT / ".gitignore").read_text(encoding="utf8")
    with pytest.raises(ValueError):
        C.run("no_such_run", out=out)


def test_console_collective_view_runs_an_exchange(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    import sys
    from streamlit.testing.v1 import AppTest
    sys.path.insert(0, str(ROOT / "ui"))
    monkeypatch.setenv("SHAHID_OPLOG", str(tmp_path / "operator_log.jsonl"))
    monkeypatch.setattr(C, "OUT", tmp_path / "collective")
    at = AppTest.from_file(str(ROOT / "ui" / "app.py"), default_timeout=120)
    at.session_state["view"] = "Collective"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    at.session_state["coll_run"] = "poisoned"
    at.run()
    next(b for b in at.button if b.label == "Run exchange").click().run()
    assert not at.exception, [e.value for e in at.exception]
    s = at.session_state["coll_summary"]
    assert s["run"] == "poisoned" and all(r["narrowed"] == 0 for r in s["receipts"])
    assert (tmp_path / "collective" / "poisoned" / "exchange_log.jsonl").exists()
    assert any("Median of" in x.value for x in at.success)
