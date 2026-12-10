"""Integration contract: the stored demo records, the policy routes and the outbox tickets validate against
schemas/*.json, and the outbox never writes a dispatch. SIMULATED data only. Fast: no simulation."""
import json
import re
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import pytest
from jsonschema import Draft202012Validator

from shahid import explain, outbox, policy as P

S = Path("schemas")
OBS = Path("dataset/baseline_semiurb5/observed")


def validator(name, ref=None):
    schema = json.loads((S / f"{name}.schema.json").read_text(encoding="utf8"))
    Draft202012Validator.check_schema(schema)
    if ref:
        schema = {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": f"#/$defs/{ref}"}
    return Draft202012Validator(schema)


def first_rows(name, n=50):
    batch = next(pq.ParquetFile(OBS / f"{name}.parquet").iter_batches(batch_size=n))
    df = batch.to_pandas()
    for c in df.columns:
        if str(df[c].dtype).startswith("datetime"):
            df[c] = df[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    df["meter_id"] = df["meter_id"].astype(str) if "meter_id" in df else None
    return json.loads(df.to_json(orient="records"))


def test_reading_schemas_match_the_dataset():
    for name, schema in (("meter_readings", "reading"), ("transformer", "transformer_reading")):
        v = validator(schema)
        rows = [{k: x for k, x in r.items() if x is not None or k != "meter_id"} for r in first_rows(name)]
        assert rows
        for r in rows:
            v.validate(r)


def test_reading_schema_rejects_a_bad_row():
    v = validator("reading")
    good = {"meter_id": "m000", "interval_start": "2016-06-09 10:00:00", "energy_kwh": 0.1,
            "arrival_ts": "2016-06-09 10:20:00"}
    v.validate(good)
    for bad in ({**good, "energy_kwh": "0.1"}, {k: x for k, x in good.items() if k != "arrival_ts"},
                {**good, "interval_start": "yesterday"}, {**good, "extra": 1}):
        assert not v.is_valid(bad)


def demo_entries():
    return [json.loads(x) for x in Path("results/decision_log_demo.jsonl").read_text(encoding="utf8").splitlines() if x]


def test_stored_demo_records_validate():
    v, route = validator("verdict"), validator("verdict", "route")
    entries = demo_entries()
    assert entries
    for e in entries:
        v.validate({**e["record"], "route": e["escalation"]})
        route.validate(e["escalation"])



def test_stored_replay_days_validate():
    """Every record and route of the replayed console days (results/demo, what the console and the outbox read)."""
    v, route = validator("verdict"), validator("verdict", "route")
    days = [d for d in (json.loads(f.read_text(encoding="utf8")) for f in sorted(Path("results/demo").glob("*.json")))
            if "groups" in d]
    assert days and any("witness" in g["record"] for d in days for g in d["groups"])
    for d in days:
        for g in d["groups"]:
            v.validate({**g["record"], "route": g["escalation"]})
            route.validate(g["escalation"])


def row(cause, p_comms, n, R=0.05, M=3.0, sd_O=0.13, sd_C=0.74):
    return {"onset": "2016-06-09 10:00:00", "decided_at": "2016-06-09 10:30:00", "latency_intervals": 2,
            "method": "bayes", "n_meters": n, "meters": [f"m{i:03d}" for i in range(n)], "n_intervals": 2,
            "R": R, "M": M, "visible_share": R / M, "sd_O": sd_O, "sd_C": sd_C, "gap0": 0.016,
            "verdict": cause, "p_comms": p_comms, "abstain_reason": "inside the band" if cause == "UNCERTAIN" else None}


CASES = [row("OUTAGE", 0.01, 38), row("OUTAGE", 0.02, 5), row("COMMS_FAILURE", 0.996, 8, R=2.9),
         row("COMMS_FAILURE", 0.99, 3, R=2.9), row("COMMS_FAILURE", 0.99, 60, R=2.9),
         row("COMMS_FAILURE", 0.999, 8, R=9.0), row("UNCERTAIN", 0.5, 10, R=1.5), row("UNCERTAIN", float("nan"), 1)]
TABLE, CONFIG = P.load_table(), P.load_config()
PROFILES = sorted(CONFIG["profiles"])


@pytest.mark.parametrize("profile", PROFILES)
def test_policy_routes_validate(profile):
    cfg = P.with_profile(CONFIG, profile)
    v, route_v = validator("verdict"), validator("verdict", "route")
    for r in CASES:
        rec = P.record(r, "bayes@test")
        route = P.route(rec, TABLE, cfg)
        route_v.validate(route)
        v.validate({**rec, "route": route})


def test_outbox_tickets_validate_and_never_dispatch(tmp_path):
    tv = validator("ticket")
    seen = set()
    for profile in PROFILES:
        cfg = P.with_profile(CONFIG, profile)
        for r in CASES:
            rec = P.record(r, "bayes@test")
            for route in (P.route(rec, TABLE, cfg), explain.escalate(rec, TABLE),
                          P.route({**rec, "integrity_violation": True}, TABLE, cfg)):
                path = outbox.write(tmp_path, rec, route)
                t = json.loads(path.read_text(encoding="utf8"))
                tv.validate(t)
                seen.add(t["kind"])
                assert t["kind"] in outbox.KINDS
                if t["cause"] == "OUTAGE" or t["kind"] == "integrity_queue":
                    assert t["handled_by"] != "AUTOMATED" and t["human_decision_required"]
                    assert t["kind"] != "concentrator_ticket"
                if t["kind"] == "concentrator_ticket":
                    assert t["provisional"] and t["cause"] == "COMMS_FAILURE"
    assert {"concentrator_ticket", "human_review", "integrity_queue"} <= seen
    assert {p.name for p in tmp_path.iterdir()} == {p.name for p in tmp_path.glob("*.json")}  # no stray files


def test_outbox_is_idempotent_and_refuses_unknown_kinds(tmp_path):
    rec = P.record(CASES[0], "bayes@test")
    route = P.route(rec, TABLE, P.with_profile(CONFIG, PROFILES[0]))
    assert outbox.write(tmp_path, rec, route) == outbox.write(tmp_path, rec, route)
    assert len(list(tmp_path.iterdir())) == 1
    with pytest.raises(ValueError):
        outbox.write(tmp_path, rec, route, kind="crew_dispatch")
    assert not re.search(r"\b(?:dispatch|send)_crews?\b|\bdisconnect_\w+|import (?:requests|socket|urllib|http)",
                         Path("shahid/outbox.py").read_text(encoding="utf8"))
