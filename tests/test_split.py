"""F1 SPLIT (protocol 16, development-only): the split note's equivalence with the frozen detector, its evidence path,
its rule and template, and (evaluation side only) the go/no-go on the nine SIMULATED demo days.

Nothing here simulates: synthetic arrays, and the committed replays in results/demo/. Truth per block is read
only here, from the scenario events of configs/demo_scenarios.yaml and the replay's topology, and is checked
against the label-derived results/demo/<day>_eval.json; shahid/split.py never reads it.
"""
import itertools
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from shahid import demo_day, detect, explain, split

CFG = Path("configs/demo_scenarios.yaml")
OUT = Path("results/demo")
DAYS = list(yaml.safe_load(CFG.read_text(encoding="utf8"))["scenarios"])
P = {**detect.DEFAULTS, **demo_day.frozen_params()}  # the replay's own parameters (band 0.03)
K_GUARD = 3  # configs/policy_v1_2.yaml guard.k (read, not re-chosen); checked below
STEP = pd.Timedelta(minutes=15)


def replay(name):
    return json.loads((OUT / f"{name}.json").read_text(encoding="utf8"))


def replay_ctx(doc):
    """split.context on the replay's own context tables (zones by zone id, concentrators)."""
    zones = pd.DataFrame([{"zone_id": int(z), "meter_id": m} for z, ms in doc["zones"].items() for m in ms])
    meters = pd.DataFrame({"meter_id": doc["meter_id"], "concentrator_id": doc["concentrator_id"]})
    return split.context({"zones": zones, "meters": meters}, doc["meter_id"])


def one_block(ev):
    """The two candidates of a one-block group, as split.candidates builds them from the group's own evidence."""
    return [((), 0.0, ev["sd_O"]), ((0,), ev["M"], ev["sd_C"])]


def detector_lambda(ev, p):
    """llr + prior exactly as detect.score forms them."""
    from scipy import stats
    nu = p["t_df"]
    llr = stats.t.logpdf(ev["R"], nu, loc=ev["M"], scale=ev["sd_C"]) - stats.t.logpdf(ev["R"], nu, loc=0, scale=ev["sd_O"])
    return llr + np.log(p["prior_comms"] / (1 - p["prior_comms"]))


def assert_one_block_equals_detector(ev, p):
    verdict, post, _ = detect.score(ev, "bayes", p)
    lam, score = split.score(ev["R"], ev["sd_O"], one_block(ev), p)
    assert lam[0] == 0.0 and lam[1] == float(detector_lambda(ev, p))  # the generalised likelihood: exactly
    assert score[1] == post  # the score of "lost data" is the detector's posterior, bitwise
    order, pair, clear = split.decide(lam, p["abstain_band"])
    a = p["abstain_band"]
    if min(abs(post - a), abs(post - (1 - a))) > 1e-12:  # an exact tie at a band edge is decided by rounding
        call = ("COMMS_FAILURE" if order[0] == 1 else "OUTAGE") if clear else "UNCERTAIN"
        assert call == verdict, (ev, post)
    if order[0] == 1:
        assert pair == post  # the pairwise rule is the detector's own rule, bitwise


# ---------------------------------------------------------------- equivalence with one block (xhigh, PLAN.md F1)
def test_one_block_is_the_detector_exactly_on_a_synthetic_grid():
    n = 0
    for R, M, sO, sC in itertools.product(np.linspace(-6, 9, 31), [-5.6, -2.1, -0.4, 0.3, 1.7, 3.4, 8.0],
                                          [0.03, 0.16, 0.5], [0.2, 1.8, 2.81, 11.3]):
        assert_one_block_equals_detector({"R": R, "M": M, "sd_O": sO, "sd_C": sC}, P)
        n += 1
    assert n == 31 * 7 * 3 * 4


def test_one_block_is_the_detector_exactly_on_every_stored_lead_of_the_nine_replays():
    n = 0
    for name in DAYS:
        for g in replay(name)["groups"]:
            for x in g["leads"]:
                ev = {k: x[k] for k in ("R", "M", "sd_O", "sd_C")}
                if not all(isinstance(v, float) and np.isfinite(v) for v in ev.values()):
                    continue  # a faulty transformer meter leaves no evidence (stored as null)
                assert detect.score(ev, "bayes", P)[1] == x["posterior_comms"]  # the stored lead reproduces
                assert_one_block_equals_detector(ev, P)
                n += 1
    assert n > 500


def test_the_guard_multiplier_and_band_are_the_frozen_ones():
    from shahid import policy
    assert policy.load_config(profile=explain.DEMO_PROFILE)["guard"]["k"] == K_GUARD
    assert P["abstain_band"] == json.loads(Path("results/detector_params.json").read_text())["thresholds"]["bayes"]["abstain_band"]


# ---------------------------------------------------------------- the evidence path on synthetic arrays
def world(lost_power=(), lost_data=(), seed=0, n_meters=6, t0=14 * 96 + 40, span=8):
    """Synthetic observed arrays (E, A, T): 15 days, readings arrive at the end of their interval; meters in
    lost_power draw nothing from t0 and send nothing; meters in lost_data still draw (the transformer sees them)
    but send nothing."""
    rng = np.random.default_rng(seed)
    n = 96 * 15
    slot = np.arange(n) % 96
    E = (0.35 + 0.2 * np.sin(2 * np.pi * slot / 96))[:, None] * rng.uniform(0.6, 1.4, n_meters)[None, :]
    E = E * (1 + 0.05 * rng.standard_normal((n, n_meters)))
    E[t0:t0 + span, list(lost_power)] = 0.0
    T = E.sum(1) + 0.02 + 0.01 * rng.standard_normal(n)
    A = np.arange(n, dtype=float)[:, None] + 1 + np.zeros((1, n_meters))
    A[t0:t0 + span, list(lost_power) + list(lost_data)] = np.inf
    return E, A, T, t0


def synthetic_ctx(feeders, concentrators=None):
    m = [f"m{i:03d}" for i in range(len(feeders))]
    conc = feeders if concentrators is None else concentrators
    zones = pd.DataFrame([{"zone_id": 10 * (f + 1), "meter_id": x} for x, f in zip(m, feeders)])
    return split.context({"zones": zones, "meters": pd.DataFrame({"meter_id": m, "concentrator_id": conc})}, m)


def group_of(A, t0):
    groups = detect.silent_groups(A, P["K"])
    assert list(groups) == [t0]
    return groups[t0]


def test_the_full_and_empty_assignments_are_the_groups_own_evidence_and_M_adds_up():
    E, A, T, t0 = world(lost_power=(0, 1, 2), lost_data=(3, 4))
    idx = group_of(A, t0)
    ctx = synthetic_ctx([0, 0, 0, 1, 1, 1])
    bl = split.blocks(idx, ctx)
    assert [k for k, _ in bl] == [(0, 0), (1, 1)] and [len(ms) for _, ms in bl] == [3, 2]
    for L in range(P["L_max"] + 1):
        tau = t0 + P["K"] + L
        ev = detect.evidence(E, A, T, t0, idx, tau, P)
        c = split.candidates(E, A, T, t0, bl, tau, ev, P)
        assert [S for S, _, _ in c] == [(), (1,), (0,), (0, 1)]
        assert c[0][1:] == (0.0, ev["sd_O"]) and c[3][1:] == (ev["M"], ev["sd_C"])  # exactly the detector's
        for S, loc, scale in c[1:3]:
            e = detect.evidence(E, A, T, t0, np.array(bl[S[0]][1]), tau, P)
            assert loc == e["M"]
            assert scale ** 2 == pytest.approx(ev["sd_O"] ** 2 + e["sd_C"] ** 2 - e["sd_O"] ** 2, rel=1e-12)
        assert c[1][1] + c[2][1] == pytest.approx(ev["M"], rel=1e-12)  # M is linear in the group


def test_a_one_block_group_through_the_evidence_path_gives_the_detectors_two_hypotheses():
    E, A, T, t0 = world(lost_power=(0, 1, 2))
    idx = group_of(A, t0)
    ctx = synthetic_ctx([0, 0, 0, 1, 1, 1])
    bl = split.blocks(idx, ctx)
    ev = detect.evidence(E, A, T, t0, idx, t0 + P["K"], P)
    c = split.candidates(E, A, T, t0, bl, t0 + P["K"], ev, P)
    assert c == one_block(ev)
    assert_one_block_equals_detector(ev, P)
    assert split.note(E, A, T, t0, list(idx), 0, ev, ctx, P, K_GUARD) == {"status": "not_applicable", "n_blocks": 1, "text": ""}


@pytest.mark.parametrize("power, data, lost_data_blocks", [((0, 1, 2), (3, 4), [1]), ((3, 4), (0, 1, 2), [0]),
                                                           ((), (0, 1, 2, 3, 4), [0, 1]), ((0, 1, 2, 3, 4), (), [])])
def test_a_synthetic_group_is_split_the_right_way(power, data, lost_data_blocks):
    E, A, T, t0 = world(lost_power=power, lost_data=data)
    idx = group_of(A, t0)
    ctx = synthetic_ctx([0, 0, 0, 1, 1, 1])
    ev = detect.evidence(E, A, T, t0, idx, t0 + P["K"], P)
    nt = split.note(E, A, T, t0, list(idx), 0, ev, ctx, P, K_GUARD)
    assert nt["status"] == "split", nt
    assert nt["assignments"][0]["lost_data"] == lost_data_blocks and nt["assignments"][0]["fits"]
    assert nt["pairwise_score"] >= 1 - P["abstain_band"] and len(nt["assignments"]) == 4
    assert [b["meters"] for b in nt["blocks"]] == [["m000", "m001", "m002"], ["m003", "m004"]]
    json.dumps(nt, allow_nan=False)  # JSON-ready
    text = split.explain(nt)
    assert text == nt["text"] and "development only" in text and "not a verdict" in text and "SIMULATED" in text


def test_blocks_are_feeder_and_concentrator_pairs_and_the_note_applies_to_two_to_four():
    E, A, T, t0 = world(lost_power=(0, 1, 2), lost_data=(3, 4))
    idx = group_of(A, t0)
    ev = detect.evidence(E, A, T, t0, idx, t0 + P["K"], P)
    # the same feeders, concentrators cutting across them: four blocks
    four = split.note(E, A, T, t0, list(idx), 0, ev, synthetic_ctx([0, 0, 0, 1, 1, 1], [0, 1, 0, 1, 2, 1]), P, K_GUARD)
    assert four["n_blocks"] == 4 and four["status"] in ("split", "cannot_split") and len(four["assignments"]) == 16
    five = split.note(E, A, T, t0, list(idx), 0, ev, synthetic_ctx([0, 1, 2, 3, 4, 5]), P, K_GUARD)
    assert five == {"status": "not_applicable", "n_blocks": 5, "text": ""}


def test_context_feeders_are_the_maximal_zones_and_a_meter_outside_them_is_minus_one():
    m = ["m000", "m001", "m002", "m003", "m004"]
    zones = pd.DataFrame([{"zone_id": z, "meter_id": x} for z, xs in
                          [(7, m[:3]), (8, m[1:3]), (9, m[1:3]), (12, m[3:4])] for x in xs])
    ctx = split.context({"zones": zones, "meters": pd.DataFrame({"meter_id": m, "concentrator_id": [5, 5, 6, 6, 6]})}, m)
    assert ctx["feeder"].tolist() == [0, 0, 0, 1, -1] and ctx["line"].tolist() == [7, 7, 7, 12, -1]
    assert ctx["concentrator"].tolist() == [5, 5, 6, 6, 6]


# ---------------------------------------------------------------- the rule (protocol 16, item 5)
def fake(monkeypatch, cands):
    monkeypatch.setattr(split, "candidates", lambda *a, **k: cands)
    ctx = synthetic_ctx([0, 1])
    return lambda ev: split.note(None, None, None, 0, [0, 1], 0, ev, ctx, P, K_GUARD)


def test_confident_only_with_the_band_and_a_fit(monkeypatch):
    ev = {"R": 3.4, "M": -2.1, "sd_O": 0.16, "sd_C": 2.8}
    # best fits and beats the next clearly
    nt = fake(monkeypatch, [((), 0.0, 0.16), ((1,), 3.3, 0.3), ((0,), -5.5, 2.5), ((0, 1), -2.1, 2.8)])(ev)
    assert nt["status"] == "split" and nt["assignments"][0]["lost_data"] == [1] and nt["reason"] == ""
    # best is clearly best but fits no better than k scales: the tail where the t comparison turns back
    nt = fake(monkeypatch, [((), 0.0, 0.16), ((1,), 6.0, 0.5), ((0,), -5.5, 0.1), ((0, 1), -2.1, 0.1)])(ev)
    assert nt["assignments"][0]["lost_data"] == [1] and not nt["assignments"][0]["fits"]
    assert nt["status"] == "cannot_split" and nt["reason"] == split.NO_FIT
    # two assignments fit about equally: not clearly best
    nt = fake(monkeypatch, [((), 0.0, 0.16), ((1,), 3.3, 1.0), ((0,), 3.5, 1.0), ((0, 1), -2.1, 2.8)])(ev)
    assert nt["status"] == "cannot_split" and nt["reason"] == split.NOT_CLEAR
    assert nt["pairwise_score"] < 1 - P["abstain_band"] and "Cannot split" in split.explain(nt)


def test_no_finite_evidence_no_split(monkeypatch):
    nt = fake(monkeypatch, [])({"R": float("nan"), "M": -2.1, "sd_O": 0.16, "sd_C": 2.8})
    assert nt["status"] == "cannot_split" and nt["reason"] == split.NOT_FINITE and nt["assignments"] == []
    assert "cannot be formed" in split.explain(nt)


# ---------------------------------------------------------------- the template line (I6)
def numbers(text):
    return re.findall(r"\d+(?:\.\d+)?", text)


def test_the_template_line_takes_every_number_from_the_note(monkeypatch):
    assert split.explain(None) == "" and split.explain({"status": "not_applicable", "n_blocks": 1}) == ""
    ev = {"R": 3.4, "M": -2.1, "sd_O": 0.16, "sd_C": 2.8}
    for cands in ([((), 0.0, 0.16), ((1,), 3.3, 0.3), ((0,), -5.5, 2.5), ((0, 1), -2.1, 2.8)],
                  [((), 0.0, 0.16), ((1,), 3.3, 1.0), ((0,), 3.5, 1.0), ((0, 1), -2.1, 2.8)],
                  [((), 0.0, 0.16), ((1,), 6.0, 0.5), ((0,), -5.5, 0.1), ((0, 1), -2.1, 0.1)]):
        nt = fake(monkeypatch, cands)(ev)
        text = split.explain(nt)
        assert text == nt["text"]  # the stored sentence is the template filled from the note
        allowed = {str(nt["n_blocks"]), str(nt["k"]), str(explain._num(nt["band"], 3)),
                   str(explain._num(1 - nt["band"], 3)), explain.shown_p(nt["pairwise_score"]).strip("<>")}
        allowed |= {str(b[x]) for b in nt["blocks"] for x in ("feeder", "concentrator", "n_meters")}
        assert set(numbers(text)) <= allowed, (text, allowed)
        if nt["status"] == "split":
            assert "feeder 0 / concentrator 0 (1 meter) lost power and feeder 1 / concentrator 1 (1 meter) only lost data" in text
        else:
            assert "fits best if" not in text and text.endswith("Cannot split.")


# ---------------------------------------------------------------- evaluation side: the nine demo days
def multi_block(doc, ctx):
    pos = {m: i for i, m in enumerate(doc["meter_id"])}
    return [(i, g) for i, g in enumerate(doc["groups"])
            if 2 <= len(split.blocks([pos[m] for m in g["meters"]], ctx)) <= 4]


REGISTERED = {"showcase": [], "feeder_outage_morning": [],  # protocol 16: the groups with 2 to 4 blocks
              "calm": ["07:45"], "concentrator_comms": ["07:45"], "small_group": ["07:45"],
              "feeder_outage": ["07:45", "10:00"], "both_at_once": ["07:45", "11:00"], "midday_pv": ["07:45", "13:00"],
              "all_paths": ["07:45", "10:00", "18:00"]}


def test_context_blocks_match_the_replay_topology_and_the_registered_groups():
    assert sorted(REGISTERED) == sorted(DAYS)
    for name in DAYS:
        doc = replay(name)
        ctx = replay_ctx(doc)
        assert ctx["feeder"].tolist() == doc["feeder"], name  # maximal context zones = the operator's feeders
        assert ctx["concentrator"].tolist() == doc["concentrator_id"], name
        assert [g["onset"][11:16] for _, g in multi_block(doc, ctx)] == REGISTERED[name], name


def outage_meters(name, doc, onset):
    """Evaluation side: the meters an outage event of the day's scenario covers at `onset`."""
    day0 = pd.Timestamp(doc["trace"][0]["interval_start"])
    t = int((pd.Timestamp(onset) - day0) / STEP)
    out = set()
    for ev in yaml.safe_load(CFG.read_text(encoding="utf8"))["scenarios"][name]["events"]:
        a = round(ev["hour"] * 4)
        if ev["type"] == "outage" and a <= t < a + ev["duration_steps"]:
            if "feeder" in ev:
                out |= {m for m, f in zip(doc["meter_id"], doc["feeder"]) if f == ev["feeder"]}
            else:
                out |= set(doc["zones"][str(ev["line"])])
    return out


def block_truth(name, doc, g, ctx):
    """Evaluation side: per block (in split.blocks order) True if more than half its meters lost power."""
    lost = outage_meters(name, doc, g["onset"])
    pos = {m: i for i, m in enumerate(doc["meter_id"])}
    return [sum(doc["meter_id"][i] in lost for i in ms) * 2 > len(ms) for _, ms in
            split.blocks([pos[m] for m in g["meters"]], ctx)], lost


def test_the_evaluation_reading_of_truth_agrees_with_the_label_files():
    """Cross-check (protocol 16): the event reading gives every labelled outage episode's start and size, and the
    majority truth of every evaluated group (results/demo/<day>_eval.json, built from the simulation's labels)."""
    for name in DAYS:
        doc = replay(name)
        if not (OUT / f"{name}_eval.json").exists():
            assert name == "all_paths"  # the constructed route tour has no evaluation file (protocol 16, addendum A)
            continue
        ev = json.loads((OUT / f"{name}_eval.json").read_text(encoding="utf8"))
        day0 = pd.Timestamp(doc["trace"][0]["interval_start"])
        for e in yaml.safe_load(CFG.read_text(encoding="utf8"))["scenarios"][name]["events"]:
            if e["type"] == "outage":
                start = day0 + STEP * round(e["hour"] * 4)
                n = len(outage_meters(name, doc, start))
                assert any(x["cause"] == "OUTAGE" and pd.Timestamp(x["start"]) == start and x["n_meters"] == n
                           for x in ev["episodes"]), (name, str(start), n)
        ctx = replay_ctx(doc)
        for i, g in multi_block(doc, ctx):
            gt = ev["group_truth"][i]
            assert gt["onset"] == g["onset"] and gt["n_meters"] == g["n_meters"]
            _, lost = block_truth(name, doc, g, ctx)
            assert ("OUTAGE" if sum(m in lost for m in g["meters"]) * 2 > len(g["meters"]) else "COMMS_FAILURE") \
                == gt["truth"], (name, g["onset"])


def regenerated():
    return all("split" in g for name in DAYS for g in replay(name)["groups"])


needs_run = pytest.mark.skipif(not regenerated(), reason="the replays do not carry the split field yet "
                                                         "(protocol 16: python -m shahid.demo_day)")


@needs_run
def test_every_group_carries_the_field_consistently():
    for name in DAYS:
        doc = replay(name)
        ctx = replay_ctx(doc)
        multi = {i for i, _ in multi_block(doc, ctx)}
        for i, g in enumerate(doc["groups"]):
            s = g["split"]
            if i in multi:
                assert s["status"] in ("split", "cannot_split") and s["lead"] == g["decided_lead"], (name, i)
            else:
                assert s == {"status": "not_applicable", "n_blocks": s["n_blocks"], "text": ""}, (name, i)
            assert s["text"] == split.explain({k: v for k, v in s.items() if k != "text"}), (name, i)  # I6


@needs_run
def test_go_no_go():
    """Protocol 16: GO only if the feeder_outage 10:00 group is split with the feeder-3 block lost power and the
    feeder-2 block lost data, and no group on the nine days is split confidently and wrongly."""
    wrong = []
    for name in DAYS:
        doc = replay(name)
        ctx = replay_ctx(doc)
        for i, g in multi_block(doc, ctx):
            s = g["split"]
            if s["status"] != "split":
                continue
            truth, _ = block_truth(name, doc, g, ctx)
            said = [b not in s["assignments"][0]["lost_data"] for b in range(s["n_blocks"])]
            if said != truth:
                wrong.append((name, g["onset"], said, truth))
    assert not wrong, wrong
    g = next(g for g in replay("feeder_outage")["groups"] if g["onset"].endswith("10:00:00") and g["n_meters"] == 38)
    s = g["split"]
    assert s["status"] == "split", s
    power = [b["feeder"] for i, b in enumerate(s["blocks"]) if i not in s["assignments"][0]["lost_data"]]
    data = [b["feeder"] for i, b in enumerate(s["blocks"]) if i in s["assignments"][0]["lost_data"]]
    assert power == [3] and data == [2], s
