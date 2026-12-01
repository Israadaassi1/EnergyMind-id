"""G2/G3 artefacts: verdict record, template explanation, append-only decision log, escalation.

Origin: ORIGINAL. Status: IMPLEMENTED (no UI). The escalation table is a DESIGN CHOICE that has not
been validated with operators.

Every number in an explanation is copied from the verdict record, or computed by the frozen detect.score
from the record's unrounded evidence and results/detector_params.json (the evidence strength and the
counterfactual, T30); tests/test_explain.py enforces this. The decision log is append-only JSON lines; each entry carries the SHA-256 of the previous
entry, so any edit or deletion breaks the chain (`verify_log`).
"""
import contextlib
import functools
import hashlib
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import yaml

GENESIS = "0" * 64
DEMO_PROFILE = "v1_2m"  # policy profile of the console, the demo logs and the demo (configs/policy_v1_2.yaml)
ROOT = Path(__file__).resolve().parents[1]
STRENGTH = ("a score from zero to one, not a frequency: the likelihood ratio of the two causes combined with "
            "the prior")  # A2.2: what the posterior is; P2D-09 found the mid-range uncalibrated
_WORD = {"OUTAGE": "called an outage", "COMMS_FAILURE": "called a communication failure", "UNCERTAIN": "abstained"}


def _num(x, nd=2):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), nd)


def shown_p(x):
    """A probability as a person reads it: three decimals, and the ends read '>0.999' and '<0.001', never a
    rounded 1.0 or 0.0 (the record keeps the number; the console and the explanation share this rule).
    A missing, non-finite or out-of-range value reads '—'."""
    if x is None or not np.isfinite(x) or not 0 <= x <= 1:  # a bad value shows as missing, not as certain
        return "—"
    if x >= 0.9995:
        return ">0.999"
    if x <= 0.0005:
        return "<0.001"
    return f"{x:.3f}"


def verdict_record(row, detector_version):
    """Build the auditable record from one detector output row (pandas Series or dict)."""
    r = dict(row)
    p_comms = r.get("p_comms")
    p_comms = None if p_comms is None or (isinstance(p_comms, float) and np.isnan(p_comms)) \
        else float(p_comms)
    verdict = r["verdict"]
    if verdict == "OUTAGE":
        runner_up, p_cause = "COMMS_FAILURE", None if p_comms is None else 1 - p_comms
    elif verdict == "COMMS_FAILURE":
        runner_up, p_cause = "OUTAGE", p_comms
    else:
        runner_up, p_cause = None, None
    return {
        "onset": str(r["onset"]), "decided_at": str(r["decided_at"]),
        "latency_intervals": int(r["latency_intervals"]), "method": r["method"],
        "detector_version": detector_version,
        "cause": verdict, "probability": _num(p_cause, 3), "runner_up": runner_up,
        "abstain_reason": r.get("abstain_reason") or None,
        "evidence": {
            "n_meters": int(r["n_meters"]), "meters": list(r["meters"]),
            "window_intervals": int(r["n_intervals"]),
            "visible_kwh": _num(r["R"]), "expected_kwh": _num(r["M"]),
            "visible_share": _num(r.get("visible_share")),
            "sd_if_outage_kwh": _num(r["sd_O"]), "sd_if_comms_kwh": _num(r["sd_C"]),
            "gap_baseline_kwh": _num(r["gap0"], 3),
        },
    }


def explain(rec):
    """Deterministic plain-language explanation. Every number comes from `rec`."""
    e = rec["evidence"]
    head = {
        "OUTAGE": "These customers most likely lost power.",
        "COMMS_FAILURE": "These customers most likely still have power; only their data stopped.",
        "UNCERTAIN": "The system cannot tell whether these customers lost power.",
    }[rec["cause"]]
    lines = [
        f"{e['n_meters']} meters stopped reporting at {rec['onset']}. {head}",
        f"Over the {e['window_intervals']} intervals checked, these meters would normally use "
        f"{e['expected_kwh']} kWh. The transformer still shows {e['visible_kwh']} kWh that no "
        f"reporting meter accounts for (visible share {e['visible_share']}).",
        f"If power were lost, that figure should be close to zero (typical spread {e['sd_if_outage_kwh']} "
        f"kWh). If only data were lost, it should be near {e['expected_kwh']} (typical spread "
        f"{e['sd_if_comms_kwh']} kWh).",
    ]
    if rec["probability"] is not None:
        lines.append(f"Confidence in this cause: {shown_p(rec['probability'])}. "
                     f"The alternative considered was {rec['runner_up']}.")
    if rec["abstain_reason"]:
        lines.append(f"Reason for not deciding: {rec['abstain_reason']}.")
    lines.append(f"Decided at {rec['decided_at']}, {rec['latency_intervals']} intervals after "
                 f"the meters went silent, by method {rec['method']}.")
    return " ".join(lines)


def explain_route(rec, route):
    """Policy v1.2 (protocol 11): template sentences for the new routes. Every number comes from `rec` or
    `route`; no generated text. Returns "" for an unchanged version 1 route."""
    e = rec.get("evidence") or {}
    rid = route.get("rule")
    lines = []
    if rid == "G1-fits-neither":
        comms = ("a net export" if (e.get("expected_kwh") or 0) < 0 else f"about {e.get('expected_kwh')} kWh")
        lines.append(f"The transformer balance fits neither cause: {e.get('visible_kwh')} kWh is unexplained, "
                     f"while an outage predicts about zero (spread {e.get('sd_if_outage_kwh')} kWh) and a "
                     f"communication failure {comms} (spread "
                     f"{e.get('sd_if_comms_kwh')} kWh). Sent to an operator at once as a possible outage; it is "
                     f"not closed as a communication failure.")
    elif route.get("fits_neither"):
        lines.append("The balance also fits neither cause well.")
    if rid in ("W-watch", "W-outage-watch"):
        lines.append(f"Only {e.get('n_meters')} meters went silent, too few to decide from the balance. The "
                     f"system waits until {route['recheck']['due_at']} for their late readings.")
        if rid == "W-outage-watch":
            lines.append("The case is closed only if every meter delivers a reading that shows energy; "
                         "otherwise an operator is alerted as a possible outage.")
    if rid == "U-witness-unsupported":  # addendum F; the reason and its numbers come from rec["witness"]
        lines.append(f"The transformer meter cannot serve as a witness: {route.get('reason')}. No verdict is given; "
                     f"a person decides with the meter data.")
    if rid == "U-upstream":
        lines.append("The transformer meter went silent together with these meters: a possible upstream or "
                     "transformer event, shown as one item. No verdict is given; the operator decides what to do.")
    if rid == "A1-integrity":
        lines.append("An integrity violation was flagged: a person investigates; the system takes no action.")
    if rid == "A2-incomplete" or route.get("reason") == "unknown cause":
        lines.append(f"Sent to operator review: {route.get('reason')}.")
    if route.get("recheck") and route["recheck"]["kind"] == "backlog":
        lines.append(f"Provisional: re-checked against the stored readings by {route['recheck']['due_at']}.")
    return " ".join(lines)


@functools.lru_cache(None)
def detector_p():
    """Frozen version 1 parameters of the bayes (lr_band) method, merged as detect.detect gets them."""
    from shahid import detect
    p = json.loads((ROOT / "results" / "detector_params.json").read_text(encoding="utf8"))
    return {**detect.DEFAULTS, **p["fitted"], **p["thresholds"]["bayes"]}


def _raw(rec):
    """(R, M, sd_O, sd_C) unrounded from the record, or None when missing, non-finite or not a bayes record."""
    raw = rec.get("evidence_raw") or {}
    ev = [raw.get(k) for k in ("R", "M", "sd_O", "sd_C")]
    if rec.get("method") != "bayes" or not all(isinstance(v, (int, float)) and np.isfinite(v) for v in ev) \
            or min(ev[2], ev[3]) <= 0:  # a spread of zero has no score (and would stall the counterfactual search)
        return None
    return tuple(float(v) for v in ev)


def _score(R, M, sd_O, sd_C):
    """detect.score itself (frozen), so the explanation can never drift from the detector."""
    from shahid import detect
    return detect.score({"R": R, "M": M, "sd_O": sd_O, "sd_C": sd_C}, "bayes", detector_p())


def strength(rec):
    """Evidence strength for a communication failure: detect.score's posterior recomputed from the record's
    unrounded evidence (identical to the logged one). Without that evidence, the record's rounded probability
    of the called cause is turned into the same quantity; None when neither exists."""
    ev = _raw(rec)
    if ev is not None:
        return _score(*ev)[1]
    p = rec.get("probability")
    return None if p is None else {"COMMS_FAILURE": p, "OUTAGE": 1 - p}.get(rec.get("cause"))


@functools.lru_cache(4096)
def flips(R, M, sd_O, sd_C, k):
    """Where the verdict of detect.score changes as the unexplained energy R moves away from its observed value,
    M, sd_O and sd_C held fixed (A2.4). Returns {"below": [...], "above": [...]}, each a list of (x, verdict just
    beyond x); a side ends at the first decided verdict other than the observed one, or with (x, "GUARD") at the
    edge of guard G1 (policy.fits_neither, so its formula is not re-derived). Beyond that edge the Student-t
    tails turn the score back (finding F30) and the guard, not the score, applies: nothing past it is searched.
    Each change is solved with brentq on detect.score's posterior minus the band edge it crosses.
    shortcut: two crossings of the same band edge inside one search step (a dip that barely crosses the edge)
    are missed; each edge has at most two crossings on the whole line (the t-density ratio gives a quadratic)
    and the step is 1/25 of the smaller spread near either centre; upgrade: bracket with that quadratic."""
    from scipy.optimize import brentq
    from shahid import policy
    a = detector_p()["abstain_band"]
    post = lambda x: _score(x, M, sd_O, sd_C)[1]  # noqa: E731
    verdict = lambda x: _score(x, M, sd_O, sd_C)[0]  # noqa: E731
    outside = lambda x: policy.fits_neither(x, M, sd_O, sd_C, k)  # noqa: E731
    cause0, out = verdict(R), {}
    for side, sgn in (("below", -1.0), ("above", 1.0)):
        steps, x, cur = [], R, cause0
        while True:
            h = max(min(sd_O, sd_C), min(abs(x), abs(x - M))) / 25  # fine near the two centres, coarser far out
            y, edge = x + sgn * h, False
            if outside(y):  # the guard edge lies in (x, y]: bisect the boolean guard to the last point inside
                lo, hi = x, y
                for _ in range(60):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if outside(mid) else (mid, hi)
                y, edge = lo, True
            vy = verdict(y)
            if vy != cur:
                levels = {frozenset({"OUTAGE", "UNCERTAIN"}): [a], frozenset({"UNCERTAIN", "COMMS_FAILURE"}): [1 - a],
                          frozenset({"OUTAGE", "COMMS_FAILURE"}): [a, 1 - a]}[frozenset({cur, vy})]
                roots = sorted((brentq(lambda t, e=e: post(t) - e, min(x, y), max(x, y), xtol=1e-12), e)
                               for e in levels)
                roots = roots if sgn > 0 else roots[::-1]
                for i, (r, _) in enumerate(roots):
                    steps.append((r, vy if i == len(roots) - 1 else "UNCERTAIN"))
                cur = vy
                if vy not in ("UNCERTAIN", cause0):
                    break
            if edge:
                steps.append((y, "GUARD"))
                break
            x = y
        out[side] = steps
    return out


def _cond(x, side):
    """The condition 'R below/above x' in words; a negative R is a shortfall, never printed as negative energy."""
    v = _num(abs(x))
    if side == "below":
        return (f"if the unexplained energy were below {v} kWh" if x > 0 else
                f"if the transformer showed a shortfall of more than {v} kWh")
    return (f"if the unexplained energy were above {v} kWh" if x >= 0 else
            f"if the shortfall were less than {v} kWh")


def counterfactual(rec, route):
    """A2.4: what would change the call, from the record's unrounded evidence and the frozen parameters
    (templates only, I6). "" when it cannot be stated honestly: no unrounded evidence, a net export (the balance
    is not a clean test), no score, or a recomputed verdict that differs from the record's."""
    ev = _raw(rec)
    if ev is None or ev[1] < 0:
        return ""
    verdict, p, _ = _score(*ev)
    if p is None or verdict != rec.get("cause"):
        return ""
    from shahid import policy
    k = _policy_cfg(route.get("profile") or DEMO_PROFILE)["guard"]["k"]
    if policy.fits_neither(*ev, k):  # F30: in this tail the score turns back; the guard applies, not the score
        return ("No change of the unexplained energy that would flip the call is given: the balance fits neither "
                "cause, this far from both expected values the score is no guide, and the balance guard flags it "
                "instead.")
    f = flips(*ev, k)
    if all(len(s) == 1 and s[0][1] == "GUARD" for s in f.values()):
        return ("With the same expected energy and spreads, no value of the unexplained energy changes this call "
                "before the balance would fit neither cause (balance guard).")
    sides = []
    for side, steps in f.items():
        bits = []
        for x, v in steps:
            if v == "GUARD":
                bits.append("past that the balance would fit neither cause (balance guard)" if bits else
                            f"no {'lower' if side == 'below' else 'higher'} value changes it before the balance "
                            f"would fit neither cause (balance guard)")
            else:
                bits.append(f"{_WORD[v]} {_cond(x, side)}")
        sides.append(", ".join(bits))
    return "What would change the call (same expected energy and spreads, same decision time): " + \
        "; ".join(sides) + "."


_STAMP = re.compile(r"\d{4}-\d\d-\d\d (\d\d:\d\d):\d\d")


def _hm(ts):
    """hh:mm of a 'YYYY-MM-DD hh:mm:ss' stamp (the console shows times of day)."""
    return str(ts)[11:16] if len(str(ts)) >= 16 else str(ts)


def explain_policy(rec, route):
    """The explanation stored with a routed verdict (policy v1.2): templates only (I6), every number from `rec`,
    `route`, or the frozen detect.score on the record's unrounded evidence (strength, counterfactual). Times as hh:mm; a net-export or negative residual is put in words, never as a negative energy
    or share; the head follows the route, so a group sent to a person never reads as settled."""
    e, auto = rec["evidence"], route.get("handled_by") == "AUTOMATED"
    if route.get("verdict_withheld"):  # addendum F: no cause, confidence or balance figure for the operator
        return " ".join([f"{e['n_meters']} meters stopped reporting at {_hm(rec['onset'])}.",
                         _STAMP.sub(lambda m: m.group(1), explain_route(rec, route)),
                         (f"Checked at {_hm(rec['decided_at'])}. " if rec.get("decided_at") else "")
                         + f"Routed by policy {route['policy_version']}."])
    exp, vis, share = e.get("expected_kwh"), e.get("visible_kwh"), e.get("visible_share")
    head = {
        "OUTAGE": "These customers most likely lost power.",
        "COMMS_FAILURE": ("Provisionally, these customers most likely still have power and only their data stopped."
                          if auto else
                          "The detector leans towards a communication failure, but this is not closed "
                          "automatically: a person decides."),
        "UNCERTAIN": "The system cannot tell whether these customers lost power.",
    }[rec["cause"]]
    net_export = exp is not None and exp < 0
    lines = [f"{e['n_meters']} meters stopped reporting at {_hm(rec['onset'])}. {head}"]
    if net_export:
        lines.append(f"Over the {e['window_intervals']} intervals checked, these meters together would be net "
                     f"exporters (solar generation), not users, so the balance is not a clean test.")
    else:
        lines.append(f"Over the {e['window_intervals']} intervals checked, these meters would normally use "
                     f"{exp} kWh.")
    if vis is not None and vis >= 0:
        lines.append(f"The transformer still shows {vis} kWh that no reporting meter accounts for"
                     + (f" (visible share {share})." if share is not None and 0 <= share <= 1 else "."))
    else:
        lines.append("The transformer shows less than the reporting meters add up to.")
    lines.append(f"If power were lost, that figure should be close to zero (typical spread "
                 f"{e['sd_if_outage_kwh']} kWh). If only data were lost, it should be "
                 + ("the net export of these meters" if net_export else f"near {exp} kWh")
                 + f" (typical spread {e['sd_if_comms_kwh']} kWh).")
    s = strength(rec)
    if rec["cause"] in ("OUTAGE", "COMMS_FAILURE") and s is not None:
        lines.append(f"Evidence strength for a communication failure: {shown_p(s)} ({STRENGTH}). "
                     f"The alternative considered was {rec['runner_up']}.")
    elif rec["cause"] == "UNCERTAIN" and s is not None:  # A2.1: replaces the "posterior ... inside band" reason
        a = detector_p()["abstain_band"]
        lines.append(f"Evidence strength for a communication failure: {shown_p(s)} ({STRENGTH}), inside the "
                     f"abstention band {_num(a, 3)} to {_num(1 - a, 3)}, so the detector makes no call"
                     + (": a person decides." if route.get("handled_by") == "HUMAN" else "."))
    elif rec["abstain_reason"]:
        lines.append(f"Reason for not deciding: {rec['abstain_reason']}.")
    if cf := counterfactual(rec, route):
        lines.append(cf)
    if route_text := explain_route(rec, route):
        lines.append(_STAMP.sub(lambda m: m.group(1), route_text))  # shortcut: hh:mm only; a re-check due after midnight shows no date
    lines.append(f"Decided at {_hm(rec['decided_at'])}, {rec['latency_intervals']} intervals after the meters "
                 f"went silent, by the likelihood-ratio detector. Routed by policy {route['policy_version']}.")
    return " ".join(lines)


def routed_record(row, detector_version):
    """Verdict record plus the unrounded evidence the policy guard reads (what policy.record builds); a
    non-finite value is left out, since the log refuses NaN and the guard then falls back to the rounded evidence."""
    from shahid import policy
    if all(np.isfinite(row[k]) for k in ("R", "M", "sd_O", "sd_C")):
        return policy.record(row, detector_version)
    return verdict_record(row, detector_version)


def policy_route(rec, profile=DEMO_PROFILE):
    """policy.route of one verdict record under the demo profile (shahid.policy imports this module, so the
    import is local)."""
    from shahid import policy
    return policy.route(rec, _table(), _policy_cfg(profile))


@functools.lru_cache(None)
def _table():
    from shahid import policy
    return policy.load_table()


@functools.lru_cache(None)
def _policy_cfg(profile):
    from shahid import policy
    return policy.load_config(profile=profile)


def explain_recheck(rec, result):
    """Template sentence for a re-check outcome of policy v1.2 (numbers from `result`)."""
    o, at, k, n = result.get("outcome"), result.get("at"), result.get("delivered"), result.get("n")
    text = {
        "watch_resolved_comms": f"Closed at {at}: {k} of {n} meters delivered their reading for the silent "
                                f"interval, so they had power.",
        "comms_confirmed": f"Communication failure confirmed at {at}: {k} of {n} silent meters delivered their "
                           f"stored readings.",
        "watch_outage_closed": f"Outage verdict withdrawn at {at}: all {n} meters delivered a reading that shows "
                               f"energy.",
        "watch_escalated": f"Sent to an operator at {at}: only {k} of {n} meters delivered their reading for the "
                           f"silent interval during the watch.",
        "watch_timeout": f"Sent to an operator at {at}: the meters were still silent ({k} of {n} delivered).",
        "watch_closed_no_verdict": f"Closed without a verdict at {at} ({k} of {n} delivered).",
        "watch_outage_escalated": f"Operator alerted at {at} as a possible outage: {k} of {n} meters delivered "
                                  f"a reading, and every meter must show energy to close.",
        "comms_unconfirmed_timeout": f"Sent to an operator at {at} as a possible outage: {k} of {n} silent meters "
                                     f"delivered their stored readings, and more than half are needed to close.",
        "e2_no_power": f"Sent to an operator at {at} as a possible outage: a meter's delivered readings show no "
                       f"energy.",
    }
    return text.get(o, "")


def load_escalation(path="configs/escalation.yaml"):
    return yaml.safe_load(open(path))


def escalate(rec, table):
    """First matching rule wins. Returns {'rule', 'action', 'handled_by'}."""
    e = rec["evidence"]
    for rule in table["rules"]:
        w = rule["when"]
        if "cause" in w and rec["cause"] != w["cause"]:
            continue
        if "min_probability" in w and (rec["probability"] or 0) < w["min_probability"]:
            continue
        if "max_meters" in w and e["n_meters"] > w["max_meters"]:
            continue
        if "min_meters" in w and e["n_meters"] < w["min_meters"]:
            continue
        return {"rule": rule["id"], "action": rule["action"], "handled_by": rule["handled_by"]}
    d = table["default"]
    return {"rule": "default", "action": d["action"], "handled_by": d["handled_by"]}


def _canon(entry):
    """Canonical JSON of an entry. allow_nan=False: a NaN must fail loudly, never write invalid JSON."""
    return json.dumps(entry, sort_keys=True, allow_nan=False)


def _hash(entry):
    return hashlib.sha256(_canon(entry).encode()).hexdigest()


@contextlib.contextmanager
def _locked(path, timeout=30.0):
    """Exclusive lock while appending: one byte far past the end of the log itself (msvcrt on Windows,
    flock elsewhere), so no extra lock file is left in the results folder."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+b") as f:
        t0 = time.time()
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(1 << 40)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() - t0 > timeout:
                    raise TimeoutError(f"could not lock {path}")
                time.sleep(0.01)
        try:
            yield
        finally:
            if os.name == "nt":
                import msvcrt
                f.seek(1 << 40)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def anchor_path(path):
    return Path(str(path) + ".anchor")


def read_anchor(path):
    """The head anchor {format, log_id, count, head} stored next to the log, or None (absent or unreadable)."""
    try:
        a = json.loads(anchor_path(path).read_text(encoding="utf8"))
        return a if isinstance(a, dict) and {"count", "head", "log_id"} <= set(a) else None
    except (OSError, ValueError):
        return None


def _write_anchor(path, log_id, count, head):
    p = anchor_path(path)
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps({"format": 2, "log_id": log_id, "count": count, "head": head}, sort_keys=True),
                   encoding="utf8")
    os.replace(tmp, p)


def append_entry(path, fields, log_id=None, anchor=True, fresh_ok=True):
    """Append one hash-chained entry (format 2: seq, log_id, prev, hash) under a file lock and refresh the
    head anchor. Returns the entry. Refuses to extend a log that is already broken.
    log_id applies to a new log only. fresh_ok=False also refuses to start a new log while an anchor records earlier entries (deleted log)."""
    path = Path(path)
    with _locked(path):
        lines = path.read_text(encoding="utf8").split("\n") if path.exists() else []
        lines = [x for x in lines if x != ""]
        if lines:
            ok, reason, line = _verify(path, check_anchor=False)
            if not ok:
                raise ValueError(f"log is broken, not appending: {reason} (line {line})")
            last = json.loads(lines[-1])
            prev, seq = last["hash"], len(lines)
            log_id = last.get("log_id") or "legacy-" + json.loads(lines[0])["hash"][:12]
        else:
            a = read_anchor(path)
            if a and a["count"] > 0 and not fresh_ok:
                raise ValueError(f"log is missing but its anchor records {a['count']} entries")
            prev, seq = GENESIS, 0
            log_id = log_id or hashlib.sha256(_canon(fields).encode()).hexdigest()[:16]
        entry = {**fields, "seq": seq, "log_id": log_id, "prev": prev}
        entry["hash"] = _hash(entry)
        with open(path, "a", encoding="utf8", newline="\n") as f:  # append-only
            f.write(_canon(entry) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if anchor:
            _write_anchor(path, log_id, seq + 1, entry["hash"])
    return entry


def append_log(path, rec, explanation, escalation):
    """Append one decision-log entry; returns its hash."""
    return append_entry(path, {"record": rec, "explanation": explanation, "escalation": escalation})["hash"]


def _verify(path, check_anchor=True):
    path = Path(path)
    a = read_anchor(path) if check_anchor else None
    if not path.exists():
        if check_anchor and anchor_path(path).exists():
            if a and a["count"] > 0:
                return False, f"log is missing; its anchor records {a['count']} entries (deleted)", 0
            if not a:
                return False, "log is missing and its anchor is unreadable", None
        return True, "empty", None
    lines = path.read_bytes().decode("utf8", errors="replace").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    prev, hashes, log_id, fmt2 = GENESIS, [], None, False
    for i, line in enumerate(lines):
        try:
            e = json.loads(line)
            h, p = e.pop("hash"), e["prev"]
            assert isinstance(h, str) and isinstance(p, str)
        except (ValueError, KeyError, AttributeError, TypeError, AssertionError):
            return False, "malformed line (not a JSON entry with prev and hash)", i
        if p != prev:
            return False, "prev hash does not match: an entry was deleted, inserted or reordered", i
        try:
            ok_hash = _hash(e) == h
        except (ValueError, TypeError):
            return False, "entry cannot be serialised", i
        if not ok_hash:
            return False, "hash does not match: the entry was edited", i
        if "seq" in e:
            if e["seq"] != i:
                return False, f"sequence number {e['seq']} where {i} was expected", i
            if log_id is not None and e.get("log_id") != log_id:
                return False, "log_id changed inside the log", i
            log_id, fmt2 = e.get("log_id"), True
        elif fmt2:
            return False, "format-1 entry after a format-2 entry", i
        prev = h
        hashes.append(h)
    if a is not None:
        n = a["count"]
        if len(hashes) < n:
            return False, f"truncated: the log has {len(hashes)} entries, its anchor records {n}", len(hashes)
        if n > 0 and hashes[n - 1] != a["head"]:
            return False, "rewritten: the entry the anchor records as head is not in this chain", n - 1
        if n > 0 and fmt2 and log_id != a["log_id"]:
            return False, "rewritten: log_id differs from the anchor", 0
        return True, "anchored: count and head match the anchor", None
    if not lines:
        return True, "empty", None
    if not fmt2:
        return True, "format 1, no anchor: proves no entry was edited in place, not that nothing was deleted", None
    return True, "no anchor: proves no entry was edited in place, not that nothing was deleted", None


def verify_log_ex(path):
    """Total verifier: (ok, reason, line) on any input; never raises. Checks the head anchor when one exists."""
    try:
        return _verify(path)
    except Exception as err:  # noqa: BLE001 - a verifier must report, not crash
        return False, f"unreadable: {type(err).__name__}", None


def verify_log(path):
    """(True, None) or (False, line index); same contract as before, now total."""
    ok, _, line = verify_log_ex(path)
    return (True, None) if ok else (False, line)


def demo(config="configs/smoke.yaml", out="results/decision_log_demo.jsonl"):
    """Run the frozen primary detector on one scenario and write a fresh demo decision log.

    Run: python -m shahid.explain   (prints the explanations of the decided labelled episodes)
    """
    from shahid import detect, scenario
    from shahid.cp5_compare import primary_method
    from shahid.stamp import git_commit
    params = json.load(open("results/detector_params.json"))
    method = primary_method()
    p = {**params["fitted"], **params["thresholds"][method]}
    d = scenario.main(config)
    verdicts = detect.detect(detect.load_inputs(d), p, method)
    version = f"{method}@{git_commit()}"  # before touching the tracked demo log
    Path(out).unlink(missing_ok=True)  # a demo log starts empty; production logs only append
    big = verdicts[verdicts.n_meters >= 3]
    for _, row in big.iterrows():
        rec = routed_record(row, version)
        route = policy_route(rec)
        text = explain_policy(rec, route)
        append_log(out, rec, text, route)
        print(text, "\n ->", {k: route[k] for k in ("rule", "action", "handled_by")}, "\n")
    print("log valid:", verify_log(out), "entries:", len(big))


if __name__ == "__main__":
    demo()
