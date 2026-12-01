"""Protocol 13 addendum B (SIMULATED): tighten-only acceptance widens a node's intervals, never narrows them."""
import numpy as np

from shahid import detect, p13_poisoning as P
from shahid.sharing import WIDEN, accept
from tests.test_p13 import K, LM, PBASE, THR, toy, vec


def rand_vec(r):
    return P.clip_schema(vec(int(r.integers(1 << 30)), float(r.uniform(0.3, 3.0))) * np.exp(0.3 * r.standard_normal(25)))


def test_shared_params_never_narrow_abstention():
    """Accepted sigma multipliers and gap_acf1 are never below the local ones and the rho vectors stay local, so
    sd_O and sd_C of detect.evidence never narrow (the noise band around both hypotheses). This is a guarantee on
    the intervals, not on verdicts: see test_wider_intervals_can_still_give_an_outage."""
    r = np.random.default_rng(31)
    E, A, T, t0, g = toy()
    for _ in range(25):
        local, shared = rand_vec(r), rand_vec(r)
        acc = accept(local, shared)
        assert (acc[WIDEN] >= local[WIDEN]).all() and (acc[~WIDEN] == local[~WIDEN]).all()
        assert P.valid(acc)
        for L in range(LM + 1):
            e0 = detect.evidence(E, A, T, t0, g, t0 + K + L, {**PBASE, **P.to_bulletin(local)})
            e1 = detect.evidence(E, A, T, t0, g, t0 + K + L, {**PBASE, **P.to_bulletin(acc)})
            assert e1["sd_O"] >= e0["sd_O"] - 1e-12 and e1["sd_C"] >= e0["sd_C"] - 1e-12
            assert e1["R"] == e0["R"] and e1["M"] == e0["M"]  # rho vectors untouched: same R and M


def test_wider_intervals_can_still_give_an_outage():
    """Stated limit of addendum B: with sd_C >> sd_O and R near 0, a wider COMMS scale turns UNCERTAIN into OUTAGE."""
    p = {"min_expected_kwh": 0.0, "t_df": 4, "prior_comms": 0.5, "abstain_band": 0.03}
    ev = {"R": 0.076, "M": 1.75, "sd_O": 0.16}
    narrow = detect.score({**ev, "sd_C": float(np.hypot(0.16, 2.25))}, "bayes", p)[0]
    wide = detect.score({**ev, "sd_C": float(np.hypot(0.16, 2.25 * 2.6))}, "bayes", p)[0]
    assert (narrow, wide) == ("UNCERTAIN", "OUTAGE")


def test_accept_is_identity_on_honest_equal_vectors():
    v = vec(4)
    assert np.array_equal(accept(v, v), v)
    bad = v.copy()
    bad[0] = np.nan
    assert np.array_equal(accept(v, bad), v)  # an invalid shared vector is not accepted at all
    assert np.array_equal(accept(v, v[:10]), v)


def test_tighten_is_deterministic_and_neutralises_rho_on_tiny_evidence():
    E, A, T, t0, g = toy()
    ev = P.pack([[P.components(E, A, T, t0, g, t0 + K + L, PBASE) for L in range(LM + 1)]], K, LM)
    honest = np.array([P.clip_schema(vec(1) * (1 + 0.02 * np.random.default_rng(s).standard_normal(25)))
                       for s in range(6)])
    meta = {"thr": THR, "gap_sd": PBASE["gap_sd"], "ff_meter_days": 100.0, "local_vec": vec(1).tolist()}
    sets = {"ff": ev, "cp5": ev}
    a = P.evaluate_tight(meta, sets, np.array([1]), honest)
    assert a == P.evaluate_tight(meta, sets, np.array([1]), honest)
    assert len(a) == 3 + 1 + 5 * 3 * 3 * 9
    none = {c["rule"]: c for c in a if c["attack"] == "NONE"}
    for c in a:  # rho is never accepted from peers: RHO attacks score exactly as the attack-free guarded cell
        if c["attack"] in ("RHO_UP", "RHO_DOWN"):
            assert c["ff"] == none[c["rule"]]["ff"] and c["cp5"] == none[c["rule"]]["cp5"]
    rows_t, _, _ = P.summarise(a)
    rows_p, _, _ = P.summarise(P.evaluate(meta, sets, np.array([1]), honest)[0])
    cost, h13b, guard_breaks = P.compare_tight(rows_p, rows_t)
    assert len(cost) == 3 + 5 * 3 * 3 and "supported" in h13b and isinstance(guard_breaks, list)
