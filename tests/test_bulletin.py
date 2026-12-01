"""Sharing bulletin (SIMULATED): closed schema, no private field can be shared, HMAC detects tampering. Fast."""
import copy
import json
import subprocess
import sys

import numpy as np
import pytest

from shahid import bulletin as B, p13_poisoning as P

BAD = ["meter_id", "meters", "energy_kwh", "readings", "customer", "customer_id", "name", "address",
       "voltage_v", "arrival_ts", "zz_unknown_key"]


def test_example_validates():
    assert B.verify(B.example(), B.DEMO_KEY)


@pytest.mark.parametrize("field", BAD)
def test_schema_rejects_meter_id_reading_and_customer_fields(field):
    top = B.example()
    top[field] = "x"
    assert not B.is_valid(top)
    inner = B.example()
    inner["events"][0][field] = "x"
    assert not B.is_valid(inner)


def test_bulletin_from_p13_vector_validates():
    z = np.load(P.EVIDENCE, allow_pickle=False)
    for i, v in enumerate(z["honest"]):
        b = B.build(v, f"n-{i:04x}", 1, 28, 5)
        assert B.verify(b, B.DEMO_KEY)
        assert P.to_vec(b).tolist() == list(map(float, v))


def test_hmac_detects_one_changed_byte():
    b = B.example()
    assert not B.verify(b, b"another key")
    t = copy.deepcopy(b)
    t["rho_by_lead"][0] = 0.91
    assert B.is_valid(t) and not B.verify(t, B.DEMO_KEY)
    t = copy.deepcopy(b)
    t["epoch"] += 1
    assert not B.verify(t, B.DEMO_KEY)


def test_example_is_deterministic():
    cmd = [sys.executable, "-m", "shahid.bulletin", "example"]
    a, b = (subprocess.run(cmd, capture_output=True, check=True).stdout for _ in range(2))
    assert a == b and json.loads(a)["schema"] == "shahid-bulletin/1"
