"""shahid.run: the frozen pipeline on a utility's own files, behind the integration guard (CR-01). SIMULATED data:
the committed dataset, written out as CSV the way a utility would hand it over.

Parity: the verdicts equal those of the frozen detector run directly on the committed parquet files over a longer
window (so neither the CSV round trip nor the 15-day window changes a verdict). Guard: every rejection reason is
counted, a mapping error stops the run before anything is scored, and the outputs follow the contract."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from jsonschema import Draft202012Validator

from shahid import demo_day, detect, explain
from shahid import run as R

DATA = Path("dataset/episodes_semiurb5_seed101")
DAYS = ["2016-01-30", "2016-01-31"]  # a 28-meter communication failure at 11:30; a 35-meter outage at 10:15 (labels)


def _slice(t, first, last):
    out = dict(t)
    out["readings"] = t["readings"][(t["readings"].interval_start >= first) & (t["readings"].interval_start <= last)]
    out["trafo"] = t["trafo"][(t["trafo"].interval_start >= first) & (t["trafo"].interval_start <= last)].reset_index(drop=True)
    return out


@pytest.fixture(scope="module")
def full():
    t = detect.load_inputs(DATA)
    t["readings"] = t["readings"].assign(meter_id=t["readings"].meter_id.astype(str))
    return t


def write_csv(t, folder):
    for key, (area, name, _) in R.TABLES.items():
        (folder / area).mkdir(parents=True, exist_ok=True)
        t[key].to_csv(folder / area / f"{name}.csv", index=False)
    return folder


@pytest.fixture(scope="module")
def csv_dir(full, tmp_path_factory):
    """16 days of history and the two test days, as CSV files (the utility's hand-over)."""
    t = _slice(full, pd.Timestamp("2016-01-14"), pd.Timestamp("2016-02-01 01:30"))
    return write_csv(t, tmp_path_factory.mktemp("utility"))


@pytest.fixture(scope="module")
def ran(csv_dir, tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    t = R.load(csv_dir)
    return out, {d: R.run_day(csv_dir, t, d, out, out / "outbox") for d in DAYS}


def test_verdicts_equal_the_frozen_detector_on_the_committed_files(full, ran):
    _, res = ran
    ref_t = _slice(full, pd.Timestamp("2016-01-05"), pd.Timestamp("2016-02-02"))  # a different, longer window
    ref = detect.detect(ref_t, demo_day.frozen_params())
    n = 0
    for day in DAYS:
        lo, hi = pd.Timestamp(day), pd.Timestamp(day) + pd.Timedelta(days=1)
        want = ref[(ref.onset >= lo) & (ref.onset < hi)].sort_values("onset")
        got = sorted(res[day]["groups"], key=lambda g: g["onset"])
        assert [str(o) for o in want.onset] == [g["onset"] for g in got]
        for (_, w), g in zip(want.iterrows(), got):
            assert w.verdict == g["verdict"] and sorted(w.meters) == sorted(g["meters"])
            assert (w.p_comms is None and g["posterior_comms"] is None) or abs(w.p_comms - g["posterior_comms"]) < 1e-12
            n += 1
    assert n >= 2
    big = {d: max(res[d]["groups"], key=lambda g: g["n_meters"]) for d in DAYS}
    assert big["2016-01-30"]["verdict"] == "COMMS_FAILURE" and big["2016-01-30"]["n_meters"] >= 20
    assert big["2016-01-31"]["verdict"] == "OUTAGE" and big["2016-01-31"]["n_meters"] >= 20


def test_outputs_follow_the_contract(ran):
    out, res = ran
    tv = Draft202012Validator(json.loads(Path("schemas/ticket.schema.json").read_text(encoding="utf8")))
    hashes = set()
    for day, r in res.items():
        d = Path(r["folder"])
        assert explain.verify_log_ex(d / "log.jsonl")[0]
        hashes |= {json.loads(x)["hash"] for x in (d / "log.jsonl").read_text(encoding="utf8").splitlines()}
        v = json.loads((d / "verdicts.json").read_text(encoding="utf8"))
        assert v["stamp"]["command"] is None or "shahid.run" in v["stamp"]["command"]
        for g in v["groups"]:
            assert g["escalation"]["handled_by"] in ("HUMAN", "AUTOMATED", "WATCH")
            if g["verdict"] == "OUTAGE":
                assert g["escalation"]["handled_by"] != "AUTOMATED"  # I5: a person decides every outage
    tickets = [json.loads(p.read_text(encoding="utf8")) for p in sorted((out / "outbox").glob("*.json"))]
    assert tickets and sum(r["tickets"] for r in res.values()) == len(tickets)
    for tk in tickets:
        assert not list(tv.iter_errors(tk)), tk
        assert tk["log_entry_hash"] in hashes


def test_the_guard_drops_and_reports_each_bad_reading(csv_dir):
    t = R.load(csv_dir)
    first, last, _ = R.window(t, DAYS[0])
    clean, _, rep0 = R.guard(t, first, last)
    assert rep0["dropped"] == 0
    r = t["readings"]
    row = r[(r.interval_start == pd.Timestamp(DAYS[0] + " 10:00"))].iloc[0]
    bad = pd.DataFrame([
        {**row, "meter_id": "not-a-meter"},
        {**row, "interval_start": row.interval_start + pd.Timedelta(minutes=7)},
        {**row, "energy_kwh": np.nan},
        {**row, "arrival_ts": pd.NaT},
        {**row, "arrival_ts": row.interval_start - pd.Timedelta(minutes=15)},
        {**row, "arrival_ts": row.arrival_ts + pd.Timedelta(hours=3), "energy_kwh": 99.0},  # a later copy
    ])
    t2 = {**t, "readings": pd.concat([r, bad], ignore_index=True)}
    kept, _, rep = R.guard(t2, first, last)
    for k in ("unknown_meter", "interval_not_in_transformer_series", "energy_not_a_finite_number", "arrival_missing",
              "arrival_before_interval_start", "repeated_reading"):
        assert rep[k]["dropped"] == 1, k
    assert rep["dropped"] == 6
    pd.testing.assert_frame_equal(kept, clean)  # the earliest copy is kept: the detector sees the clean input


def test_a_mapping_error_stops_before_anything_is_scored(csv_dir, tmp_path):
    t = R.load(csv_dir)
    r = t["readings"].copy()
    r.loc[r.meter_id.isin(t["meters"].meter_id[:5]), "meter_id"] = "renamed"  # five meters' ids do not map
    with pytest.raises(R.GuardStop, match="mapping error"):
        R.run_day(csv_dir, {**t, "readings": r}, DAYS[0], tmp_path)
    assert not list(tmp_path.rglob("verdicts.json"))


@pytest.mark.parametrize("break_it, message", [
    (lambda t: t["trafo"].drop(index=500), "one row per 15 minutes"),
    (lambda t: t["readings"].drop(columns="arrival_ts"), "missing column"),
    (lambda t: t["trafo"].assign(interval_start=pd.to_datetime(t["trafo"].interval_start).dt.tz_localize("UTC")), "timezone"),
])
def test_the_guard_stops_on_a_broken_table(csv_dir, tmp_path, break_it, message):
    folder = tmp_path / "in"
    t = {k: pd.read_csv(csv_dir / a / f"{n}.csv") for k, (a, n, _) in R.TABLES.items()}
    key = "readings" if message == "missing column" else "trafo"
    t[key] = break_it(t)
    write_csv(t, folder)
    with pytest.raises(R.GuardStop, match=message):
        R.load(folder)


def test_a_day_without_enough_history_is_refused(csv_dir):
    t = R.load(csv_dir)
    with pytest.raises(R.GuardStop, match="days of history"):
        R.window(t, "2016-01-20")


def test_the_command_line_reports_a_stop_with_exit_2(csv_dir, tmp_path, capsys):
    assert R.main([str(csv_dir), "--out", str(tmp_path), "--day", "2016-01-20"]) == 2
    assert "STOPPED by the input guard" in capsys.readouterr().err
