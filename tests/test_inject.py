"""Protocol 12 injectors: default off and byte-identical, truth untouched, hook equals post-hoc path."""
import hashlib
import os

import numpy as np
import pandas as pd
import pytest

from shahid import inject, scenario
from shahid.cp4_expected_load import observed_wide

# Small slices on one 4-day world (the world of tests/test_world.py), covering every simulate path:
# outage, comms backlog, unmetered energy, partial outage, 30-min cadence, load change, random
# concentrators, no backlog, outage backfill, last gasp, no voltage.
BASE = scenario.merge(scenario.load_cfg("configs/smoke.yaml"), {
    "world": {"grid": "1-LV-semiurb4--0-sw", "start_day": 100, "days": 4,
              "unmetered": {"kind": "constant", "kw": 2.0}},
    "events": [{"type": "outage", "feeder": 0, "start_step": 300, "duration_steps": 4},
               {"type": "comms_failure", "concentrator": 1, "start_step": 340, "duration_steps": 4}]})
CASES = {
    "a_outage_comms": BASE,
    "b_partial_cadence30": scenario.merge(BASE, {
        "cadence_min": 30,
        "events": [{"type": "outage", "feeder": 0, "start_step": 300, "duration_steps": 4, "offset_min": 7},
                   {"type": "comms_failure", "concentrator": 1, "start_step": 340, "duration_steps": 4}]}),
    "c_options": scenario.merge(BASE, {
        "comms": {"concentrators": "random", "backlog": False, "outage_backfill": True,
                  "last_gasp": True, "voltage": False},
        "events": [{"type": "outage", "feeder": 0, "start_step": 300, "duration_steps": 4},
                   {"type": "load_change", "meters": [0, 1, 2], "factor": 1.5, "start_step": 200,
                    "duration_steps": 4}]}),
}
# Recorded from the simulator at the base commit 4107d68 (before the protocol 12 hook existed), on the reference
# machine. The digest covers raw power-flow floats, whose last bits depend on the CPU and the build (CI on another
# Windows machine and on Linux gives other digests, CIFIX 2 Dec), so it is checked only where
# SHAHID_REFERENCE_MACHINE=1; every machine checks that the hook, when off, changes no byte.
GOLDEN = {"a_outage_comms": "562081523144a7a1", "b_partial_cadence30": "137b8501e24fb3f0",
          "c_options": "d3e33798f2de57ed"}
REFERENCE = os.environ.get("SHAHID_REFERENCE_MACHINE") == "1"


def digest(sim):
    h = hashlib.sha256()
    for area in ["observed", "context", "labels"]:
        for name in sorted(sim[area]):
            df = sim[area][name]
            h.update(f"{area}/{name}:{list(df.columns)}:{[str(t) for t in df.dtypes]}:{len(df)}".encode())
            h.update(pd.util.hash_pandas_object(df, index=False).to_numpy().tobytes())
    tr = sim["truth"]
    for k in sorted(tr["powerflow"]):
        h.update(np.ascontiguousarray(tr["powerflow"][k]).tobytes())
    for a in [tr["meter_energy_true"].to_numpy(), tr["unmetered_kwh"], tr["trafo_true_kwh"]]:
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()[:16]


@pytest.fixture(scope="module")
def base_sim():
    return scenario.simulate(BASE)


@pytest.mark.parametrize("name", sorted(CASES))
def test_injection_off_changes_no_byte(name, monkeypatch):
    # serial re-solves: same digest as 2 workers (checked when GOLDEN was recorded), less memory
    monkeypatch.setenv("SHAHID_SERIAL", "1")
    sim = scenario.simulate(CASES[name])
    assert "meter_faults" not in sim["labels"]
    assert digest(scenario.simulate(scenario.merge(CASES[name], {"inject": []}))) == digest(sim)


@pytest.mark.skipif(not REFERENCE, reason="golden power-flow digests hold on the reference machine only "
                                          "(set SHAHID_REFERENCE_MACHINE=1 there); floats differ in the last bits elsewhere")
@pytest.mark.parametrize("name", sorted(CASES))
def test_no_injection_is_byte_identical_to_base_commit(name, monkeypatch):
    monkeypatch.setenv("SHAHID_SERIAL", "1")
    assert digest(scenario.simulate(CASES[name])) == GOLDEN[name]


SPECS = [{"class": "drift", "meter": 5, "value": 0.02, "start_step": 192},
         {"class": "offset", "meter": 6, "value": -0.05, "start_step": 150, "duration_steps": 100},
         {"class": "gain", "meter": 7, "value": 1.2, "start_step": 120},
         {"class": "scale", "meter": 8, "value": 0.5, "start_step": 100},
         {"class": "replay", "meter": 9, "value": 0, "start_step": 192, "duration_steps": 96},
         {"class": "frozen", "meter": 10, "value": 0, "start_step": 200, "duration_steps": 50}]


@pytest.mark.parametrize("spec", SPECS, ids=[s["class"] for s in SPECS])
def test_injection_changes_one_meter_only_and_equals_posthoc(base_sim, spec):
    cfg = scenario.merge(BASE, {"inject": [spec]})
    sim = scenario.simulate(cfg)
    b, s = base_sim, sim
    for k in b["truth"]["powerflow"]:
        assert np.array_equal(b["truth"]["powerflow"][k], s["truth"]["powerflow"][k], equal_nan=True)
    assert b["truth"]["meter_energy_true"].equals(s["truth"]["meter_energy_true"])
    assert b["observed"]["transformer"].equals(s["observed"]["transformer"])
    for area in ["labels", "context"]:
        for name in b[area]:
            assert b[area][name].equals(s[area][name])
    rb, rs = b["observed"]["meter_readings"], s["observed"]["meter_readings"]
    assert rb[["meter_id", "interval_start", "arrival_ts"]].equals(rs[["meter_id", "interval_start", "arrival_ts"]])
    assert np.array_equal(rb.voltage_v.to_numpy(), rs.voltage_v.to_numpy(), equal_nan=True)
    Eb, Es = observed_wide(b), observed_wide(s)
    m = spec["meter"]
    others = np.ones(Eb.shape[1], bool)
    others[m] = False
    assert np.array_equal(Eb[:, others], Es[:, others], equal_nan=True)
    t0, t1 = inject.span(spec, len(Eb))
    assert np.array_equal(Eb[:t0, m], Es[:t0, m], equal_nan=True)
    assert np.array_equal(Eb[t1:, m], Es[t1:, m], equal_nan=True)
    assert not np.array_equal(Eb[t0:t1, m], Es[t0:t1, m], equal_nan=True)
    x_rep = inject.reported_matrix(b, BASE)[:, m]
    assert np.array_equal(inject.posthoc(Eb, x_rep, spec, BASE["meter"]["quant_kwh"]), Es[:, m], equal_nan=True)
    lab = s["labels"]["meter_faults"]
    assert len(lab) == 1 and lab.meter.iloc[0] == m and lab.label.iloc[0] == inject.LABELS[spec["class"]]


def test_reported_matrix_matches_every_delivered_reading(base_sim):
    E = observed_wide(base_sim)
    X = inject.reported_matrix(base_sim, BASE)
    ok = ~np.isnan(E)
    ns = np.isnan(base_sim["truth"]["powerflow"]["vm_load"])
    assert np.array_equal(E[ok & ~ns], X[ok & ~ns])


def test_class_rules():
    x = np.arange(400, dtype=float) / 100
    t0, t1 = 200, 300
    y = inject.corrupt(x, "drift", 0.02, t0, t1)
    assert y[t0] == x[t0] and np.isclose(y[t1 - 1], (1 + 0.02 * (t1 - 1 - t0) / 672) * x[t1 - 1])
    assert np.allclose(inject.corrupt(x, "scale", 0.3, t0, t1)[t0:t1], 0.7 * x[t0:t1])
    assert np.allclose(inject.corrupt(x, "offset", -0.05, t0, t1)[t0:t1], x[t0:t1] - 0.05)
    assert np.allclose(inject.corrupt(x, "gain", 0.8, t0, t1)[t0:t1], 0.8 * x[t0:t1])
    r = inject.corrupt(x, "replay", 0, t0, t1)
    assert np.array_equal(r[t0:t0 + 96], x[t0 - 96:t0]) and np.array_equal(r[t0 + 96:t1], x[t0 - 96:t0 - 96 + t1 - t0 - 96])
    assert np.all(inject.corrupt(x, "frozen", 0, t0, t1)[t0:t1] == x[t0 - 1])
    for c in inject.LABELS:
        assert np.array_equal(inject.corrupt(x, c, 0.1, t0, t1)[:t0], x[:t0])
    with pytest.raises(ValueError):
        inject.corrupt(x, "stuck", 0, t0, t1)
