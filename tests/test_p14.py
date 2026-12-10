"""T35: the trade-off table copies the stored P11 curves, nothing else (fast, no simulation)."""
import json

from shahid import p14_tables as p14
from shahid.verify_repro import strip

STORE = json.load(open("results/p11/policy_eval.json"))["families"]
RECHECK = ("horizon_h", "misrouted_time_to_person", "misrouted_within_1h", "human_items_per_transformer_day")
WATCH = ("watch_h", "small_outages_time_to_person", "small_within_1h", "small_within_2h",
         "small_never_reach_person", "human_items_per_transformer_day")


def test_tradeoff_reproduces_the_stored_curves():
    out = p14.tradeoff()
    assert list(out["families"]) == p14.TRADEOFF_FAMILIES
    for fam, body in out["families"].items():
        for curve, keys in (("recheck_curve", RECHECK), ("watch_curve", WATCH)):
            assert len(body[curve]) == len(STORE[fam][curve])
            for got, ref in zip(body[curve], STORE[fam][curve]):
                assert {k: got[k] for k in keys} == {k: ref[k] for k in keys}  # nulls stay null
                assert got["selected"] is ref["selected"]
                assert got["is_default"] == (ref["profile"] == p14.DEFAULT_PROFILE[curve])
        for curve in ("recheck_curve", "watch_curve"):
            assert sum(r["is_default"] for r in body[curve]) == 1


def test_tradeoff_is_deterministic_and_matches_the_committed_file():
    a, b = p14.tradeoff(), p14.tradeoff()
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    stored = json.load(open("results/p14/tradeoff.json"))
    # The committed file was written on Windows before the generator wrote POSIX paths (CIFIX, 2 Dec): its "source"
    # carries backslashes. The path is the same file; compare it separator-free, every other value exactly.
    stored["source"] = stored["source"].replace(chr(92), "/")
    assert a["source"] == "results/p11/policy_eval.json"
    assert strip({k: v for k, v in stored.items() if k != "stamp"}) == strip(json.loads(json.dumps(a)))
