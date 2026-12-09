"""F1 SPLIT (protocol 16, development-only): which blocks of a silent group most likely lost power.

A note for the operator, not a verdict and not a route (PLAN.md D12): nothing here changes the detector's
verdict, its posterior, the route or the decision log. Reads only the observed arrays (detect.arrays) and the
context tables (zones, concentrators), as the detector does, and opens no file itself.

Block: a distinct (feeder, concentrator) pair among a group's meters; the feeder of a meter is the maximal
context zone that holds it (the line-section partition of protocol 03). For a group of 2 to 4 blocks, every
assignment of blocks to "lost power" or "lost data" is scored with the frozen detector's own terms
(shahid/detect.py): R and sd_O of the group's window evidence at the decided lead; M and the group spread of
detect.evidence on the union of the blocks assumed to have lost only data; the Student-t likelihood, the prior
and the abstention band of the replay's parameters. With one block the two assignments are exactly
detect.score's two hypotheses (tests/test_split.py). Rule (protocol 16): confident only if the best assignment
beats the next by the band and itself fits the balance within k scales (k: the balance guard's multiplier).
The console's one line is a fixed template filled from the note only (`explain`, I6), stored in the note as
`text`; it is not part of the logged explanation. SIMULATED data only; no rate is claimed.
"""
import itertools

import numpy as np
from scipy import stats

from shahid import detect
from shahid.explain import _num, shown_p  # the card's number formats; shahid/explain.py itself is not changed

MIN_BLOCKS, MAX_BLOCKS = 2, 4
SPLIT, CANNOT, NA = "split", "cannot_split", "not_applicable"
NOT_FINITE = "evidence not finite"
TOO_SMALL = "expected energy too small for the balance"
NOT_CLEAR = "no assignment clearly best"
NO_FIT = "best assignment does not fit the balance"


def context(inputs, meters):
    """Per meter (in the order of `meters`): feeder index, feeder line and concentrator, from the context tables.
    Feeder: the maximal zone (no other zone holds all its meters and more) that holds the meter, numbered in
    zone order; zones with the same meters count once (the first id); -1 for a meter in no zone."""
    z = inputs["zones"]
    members = {}
    for zid, ms in z.groupby("zone_id").meter_id:
        members.setdefault(frozenset(ms.astype(str)), int(zid))  # zone ids ascending: the first id is kept
    sets = sorted(members.items(), key=lambda kv: kv[1])
    top = [(ms, zid) for ms, zid in sets if not any(ms < other for other, _ in sets)]
    pos = {m: i for i, m in enumerate(meters)}
    feeder, line = np.full(len(meters), -1), np.full(len(meters), -1)
    for k, (ms, zid) in enumerate(top):
        for m in ms:
            if m in pos and feeder[pos[m]] < 0:
                feeder[pos[m]], line[pos[m]] = k, zid
    conc = inputs["meters"].set_index(inputs["meters"].meter_id.astype(str)).concentrator_id
    return {"meters": list(meters), "feeder": feeder, "line": line,
            "concentrator": np.array([int(conc[m]) for m in meters])}


def blocks(idx, ctx):
    """[((feeder, concentrator), meter indices)] of the group's meter indices, in (feeder, concentrator) order."""
    key = {i: (int(ctx["feeder"][i]), int(ctx["concentrator"][i])) for i in idx}
    return [(k, [i for i in idx if key[i] == k]) for k in sorted(set(key.values()))]


def candidates(E, A, T, t0, bl, tau, ev, p):
    """[(S, location, scale)] for every assignment; S: the indices of the blocks assumed to have lost only data
    (the others lost power), the empty assignment first. S empty: (0, sd_O); S every block: (M, sd_C), both of the
    group's own evidence `ev`; otherwise M_S and the spread s_S from detect.evidence on the union of S
    (s_S^2 = sd_C^2 - sd_O^2 of that call, floored at 0; its R and sd_O are not used, because the blocks outside S
    enter that call as other missing meters), at scale sqrt(sd_O^2 + s_S^2) with the group's sd_O."""
    n, out = len(bl), []
    for mask in itertools.product((0, 1), repeat=n):
        S = tuple(b for b in range(n) if mask[b])
        if not S:
            out.append((S, 0.0, ev["sd_O"]))
        elif len(S) == n:
            out.append((S, ev["M"], ev["sd_C"]))
        else:
            union = np.array(sorted(i for b in S for i in bl[b][1]), dtype=int)
            e = detect.evidence(E, A, T, t0, union, tau, p)
            spread2 = max(0.0, e["sd_C"] ** 2 - e["sd_O"] ** 2)
            out.append((S, e["M"], float(np.sqrt(ev["sd_O"] ** 2 + spread2))))
    return out


def score(R, sd_O, cands, p):
    """(lambda, score) per candidate. lambda(S): log-odds of S against the empty assignment, the detector's
    Student-t log-likelihood ratio plus one prior log-odds per block of S; score(S) = 1 / sum over S' of
    exp(clip(lambda(S') - lambda(S), -50, 50)). The empty candidate must come first. With one block, lambda of
    the "lost data" assignment is detect.score's llr + prior and its score is detect.score's posterior, exactly."""
    nu = p["t_df"]
    prior = np.log(p["prior_comms"] / (1 - p["prior_comms"]))
    base = stats.t.logpdf(R, nu, loc=0, scale=sd_O)
    lam = [0.0 if not S else (stats.t.logpdf(R, nu, loc=loc, scale=scale) - base) + len(S) * prior
           for S, loc, scale in cands]
    post = [float(1 / sum(np.exp(np.clip(other - mine, -50, 50)) for other in lam)) for mine in lam]
    return [float(x) for x in lam], post


def decide(lam, band):
    """(order best first, score of the best against the next alone, confident by the band). Ties keep the
    candidate order, so a tie with the empty assignment leaves it first and the pair score at 0.5."""
    order = sorted(range(len(lam)), key=lambda i: -lam[i])
    pair = float(1 / (1 + np.exp(np.clip(lam[order[1]] - lam[order[0]], -50, 50))))
    return order, pair, pair >= 1 - band


def note(E, A, T, t0, idx, lead, ev, ctx, p, k):
    """The replay group's `split` field (protocol 16). idx: the group's meter indices; lead: its decided lead;
    ev: the group's evidence at that lead; ctx: context(); p: the replay's detector parameters; k: the balance
    guard's multiplier. JSON-ready (plain lists, str keys, Python numbers); `text` is the filled template line."""
    rec = record(E, A, T, t0, idx, lead, ev, ctx, p, k)
    return {**rec, "text": explain(rec)}


def record(E, A, T, t0, idx, lead, ev, ctx, p, k):
    """The note without its sentence: status and block count; when applicable the lead, band, k, the blocks and
    every assignment best first (protocol 16, item 6)."""
    bl = blocks(idx, ctx)
    n = len(bl)
    if not MIN_BLOCKS <= n <= MAX_BLOCKS:
        return {"status": NA, "n_blocks": n}
    head = {"status": CANNOT, "n_blocks": n, "lead": int(lead), "band": float(p["abstain_band"]), "k": k,
            "blocks": [{"feeder": f, "feeder_line": int(ctx["line"][ms[0]]), "concentrator": c, "n_meters": len(ms),
                        "meters": [ctx["meters"][i] for i in ms]} for (f, c), ms in bl]}
    R, M, sO, sC = (ev[x] for x in ("R", "M", "sd_O", "sd_C"))
    if not np.isfinite([R, M, sO, sC]).all():
        return {**head, "reason": NOT_FINITE, "assignments": []}
    if abs(M) < p["min_expected_kwh"]:  # the detector's own guard
        return {**head, "reason": TOO_SMALL, "assignments": []}
    cands = candidates(E, A, T, t0, bl, t0 + p["K"] + lead, ev, p)
    lam, post = score(R, sO, cands, p)
    if not np.isfinite(lam).all():
        return {**head, "reason": NOT_FINITE, "assignments": []}
    order, pair, clear = decide(lam, p["abstain_band"])
    fits = [bool(abs(R - loc) <= k * scale) for _, loc, scale in cands]
    ok = clear and fits[order[0]]
    return {**head, "status": SPLIT if ok else CANNOT, "reason": "" if ok else (NO_FIT if clear else NOT_CLEAR),
            "pairwise_score": pair, "best_score": post[order[0]],
            "assignments": [{"lost_data": list(cands[i][0]), "expected_kwh": float(cands[i][1]),
                             "scale_kwh": float(cands[i][2]), "log_odds": lam[i], "score": post[i], "fits": fits[i]}
                            for i in order]}


# ---------------------------------------------------------------- the template line (I6)
HEAD = "Split note (development only, SIMULATED; not a verdict, the route is unchanged and a person decides): "


def _block(b):
    """One block in words, numbers from the note."""
    m = f"{b['n_meters']} meter{'' if b['n_meters'] == 1 else 's'}"
    where = f"feeder {b['feeder']}" if b["feeder"] >= 0 else "no feeder zone"
    return f"{where} / concentrator {b['concentrator']} ({m})"


def explain(note):
    """The console's one line for a split note: a fixed template filled from the note only (I6, no generated
    text); "" when the note does not apply or is missing. Not part of the logged explanation (D12)."""
    if not note or note.get("status") not in (SPLIT, CANNOT):
        return ""
    names = [_block(b) for b in note["blocks"]]
    if note["status"] == CANNOT:
        why = {NOT_CLEAR: "no split of them into lost power and lost data is clearly best (best against next "
                          f"{shown_p(note.get('pairwise_score'))}, needs {_num(1 - note['band'], 3)})",
               NO_FIT: f"the best split does not fit the transformer balance either (more than {note['k']} spreads away)",
               NOT_FINITE: "the transformer balance cannot be formed",
               TOO_SMALL: "their expected energy is too small for the balance"}
        return (HEAD + f"the silent meters span {note['n_blocks']} blocks ({'; '.join(names)}), but "
                + why.get(note.get("reason"), "no split is given") + ". Cannot split.")
    data = set(note["assignments"][0]["lost_data"])
    power = [x for i, x in enumerate(names) if i not in data]
    only = [x for i, x in enumerate(names) if i in data]
    claim = ("every block lost power" if not only else "every block only lost data" if not power
             else f"{' and '.join(power)} lost power and {' and '.join(only)} only lost data")
    return (HEAD + f"of the {note['n_blocks']} blocks of these meters, the transformer balance fits best if {claim} "
            f"(evidence strength {shown_p(note['pairwise_score'])} against the next split, outside the band "
            f"{_num(note['band'], 3)}; a score, not a frequency).")
