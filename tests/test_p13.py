"""Protocol 13 (SIMULATED): the rescoring equals detect.evidence + detect.score; robust rules resist one poisoned peer."""
import numpy as np

from shahid import detect, p13_poisoning as P

K, LM = 2, 4
THR = {"abstain_band": 0.03, "min_expected_kwh": 0.0, "prior_comms": 0.5, "t_df": 4}
PBASE = {**detect.DEFAULTS, "gap_const": 0.4, "gap_sd": 0.05, "abstain_band": 0.03, "min_expected_kwh": 0.0}


def toy():
    rng = np.random.default_rng(0)
    T_, N = 96 * 16 + 8, 6
    base = 1 + 0.5 * np.sin(2 * np.pi * np.arange(T_) / 96)[:, None] + 0.1 * rng.standard_normal((T_, N))
    E = np.abs(base)
    A = np.tile(np.arange(T_, dtype=float)[:, None], (1, N))
    t0 = 96 * 15 + 20
    A[t0:t0 + K, [0, 1]] = t0 + K + 3  # group {0, 1} silent at decision time, arrives later
    A[t0 + 1, 3] = np.inf  # a lost reading of another meter
    T = E.sum(1) + 0.4 + 0.05 * rng.standard_normal(T_)
    return E, A, T, t0, np.array([0, 1])


def vec(seed=1, scale=1.0):
    r = np.random.default_rng(seed)
    return np.concatenate([np.sort(r.uniform(0.5, 0.95, 6))[::-1], r.uniform(0.6, 1.1, 6) * scale,
                           np.sort(r.uniform(0.4, 0.85, 6))[::-1], r.uniform(0.6, 1.0, 6) * scale, [0.3]])


def test_rescore_equals_version1_evidence_and_score():
    E, A, T, t0, g = toy()
    comps = [[P.components(E, A, T, t0, g, t0 + K + L, PBASE) for L in range(LM + 1)]]
    ev = P.pack(comps, K, LM)
    for v in (vec(1), vec(2, 0.4), vec(3, 2.5)):
        p = {**PBASE, **P.to_bulletin(v)}
        evs = [detect.evidence(E, A, T, t0, g, t0 + K + L, p) for L in range(LM + 1)]
        for L, e in enumerate(evs):  # components reproduce R, M and both standard deviations
            sub = {k: a[:, L:L + 1] for k, a in ev.items()}
            code, z = P.rescore(sub, v, PBASE["gap_sd"], {**THR, "abstain_band": 0.0})
            assert abs(z[0] - (e["R"] - e["M"]) / e["sd_C"]) < 1e-9
        verdict = "UNCERTAIN"
        for L, e in enumerate(evs):
            verdict, _, _ = detect.score(e, "bayes", p)
            if verdict != "UNCERTAIN":
                break
        code, z = P.rescore(ev, v, PBASE["gap_sd"], THR)
        assert ["OUTAGE", "COMMS_FAILURE", "UNCERTAIN"][code[0]] == verdict
        assert abs(z[0] - (e["R"] - e["M"]) / e["sd_C"]) < 1e-9 if L == LM else True


def test_robust_rules_resist_one_poisoned_peer():
    r = np.random.default_rng(5)  # honest peers close to each other, as fits on the same grid are
    honest = [P.clip_schema(vec(1) * (1 + 0.02 * r.standard_normal(25))) for _ in range(6)]
    clean = P.aggregate(honest, "mean")
    for attack in P.ATTACKS:
        peers = P.peer_set(honest, attack, 1, 931)
        assert sum(not np.allclose(a, b) for a, b in zip(peers, honest)) == 1
        assert all(P.valid(p) for p in peers)
        d = {r: np.abs(P.aggregate(peers, r) - clean).max() for r in P.RULES}
        spread = np.abs(np.array(honest) - clean).max()
        assert d["median"] <= spread and d["trim"] <= spread  # inside the honest spread
    peers = P.peer_set(honest, "NARROW", 1, 931)
    assert np.abs(P.aggregate(peers, "mean") - clean).max() > np.abs(P.aggregate(peers, "median") - clean).max()
    assert P.peer_set(honest, "NOISE", 2, 932)[0].tolist() == P.peer_set(honest, "NOISE", 2, 932)[0].tolist()


def test_metrics_flip_and_harm_on_toy():
    clean = np.array([P.COMMS, P.COMMS, P.OUT, P.UNC])
    code = np.array([P.OUT, P.COMMS, P.OUT, P.COMMS])
    m = P.metrics(code, np.zeros(4), clean, None, 100.0)
    assert m["flip_rate"] == 0.5 and m["harmful_rate"] == 0.25 and m["outage_verdicts"] == 2
    m = P.metrics(code, np.zeros(4), clean, np.array([0, 0, 1, 0]))
    assert m["harmful_rate"] == 0.25 and m["to_uncertain_rate"] == 0.0


def test_evaluate_and_summarise_run_on_tiny_evidence():
    E, A, T, t0, g = toy()
    ev = P.pack([[P.components(E, A, T, t0, g, t0 + K + L, PBASE) for L in range(LM + 1)]], K, LM)
    honest = np.array([P.clip_schema(vec(1) * (1 + 0.02 * np.random.default_rng(s).standard_normal(25)))
                       for s in range(6)])
    meta = {"thr": THR, "gap_sd": PBASE["gap_sd"], "ff_meter_days": 100.0, "local_vec": vec(1).tolist()}
    cells, tim = P.evaluate(meta, {"ff": ev, "cp5": ev}, np.array([1]), honest)
    assert len(cells) == 3 + 1 + 5 * 3 * 3 * 9 and tim["rescorings"] >= 1
    rows, brk, h13 = P.summarise(cells)
    assert set(brk) == {f"{r}/{a}" for r in P.RULES for a in P.ATTACKS} and "supported" in h13
