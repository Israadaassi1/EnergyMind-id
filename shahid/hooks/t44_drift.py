"""T44 (audit RM-A16): protocol 12's weekly drift rules M1 and M2 on the runtime path, as a FLAG, never a verdict.

Trigger: ctx["runtime"]["drift_monitor"] truthy (shahid.runtime_hooks: the day hook runs only on a runtime config).
What runs: M1 (weekly D2, |z| > theta1) and M2 (two one-sided CUSUMs of the same z, k from the config, alarm above
theta2) exactly as protocol 12 defines them (docs/process/protocols/12_meter_health.md, section 3), with the functions
of shahid.p12_meter_health (d2_weeks, standardise, zscores, cusum, week_findings, week_role_mask) and the missing-
reading fill of shahid.cp8_single_meter.impute. The thresholds theta1 and theta2 are read from results/p12/dev.json,
where protocol 12 froze them; nothing is refitted and no threshold is chosen here (I3).

Reading set (DESIGN CHOICE): the delivered readings E and transformer readings T of the full weeks that end at 00:00
of the replayed day (rows day0 - W*672 .. day0; the first day0 mod 7 days are left out), never a label or a truth
table. Only readings that had arrived by 00:00 (arrival A <= day0) are read; a stored reading delivered later counts
as missing and is filled like one (cp8_single_meter.impute), so the flag is known at 00:00, as its at_interval 0 says,
and is chained before the day's verdicts in time order. (The R1/R2 review, shahid.demo_day.meter_health, reads every
reading of its week, including late ones; its stored findings stay as they are, I7.) Weeks are counted from the start of
that history, not from 2016-01-01 as in the protocol, and the week roles (training: w mod 4 in the train list of
configs/p12_study.yaml, from rules.start_week of configs/p12_monitor.yaml on) are applied to that count; c_i and s_i
are the meter's own label-free calibration on its training weeks of the history, as protocol 12 does on each grid.
The scored week is the last one (the week before the replayed day); M2's sums start at 0 at the start week.

Minimum history: the smallest number of full weeks with at least two training weeks before the scored week (with one
training week the spread is 0 and standardise scores no meter). With the current configs that is 7 weeks, so the
15-day demo world never triggers anything. With less history, a transformer series with a non-finite value or a
non-finite D2 coefficient, the hook ABSTAINS: it adds nothing at all.

Disclosure (I4): in protocol 12's simulated evaluation drift was not detectable by this monitor (ledger P12-03 and
P12-05). Every flag says so, and that it is a prompt to look, not evidence of drift. A flag never feeds integrity
marking, never uses protocol 12's routing table (no maintenance ticket, no low-trust annotation), never changes a
verdict or a route (no record, route or explain hook), and nothing is dispatched (I5). Texts are templates (I6).
SIMULATED.
"""
import json
from pathlib import Path

import numpy as np
import yaml

from shahid import p12_meter_health as P12
from shahid.cp8_single_meter import impute

ROOT = Path(__file__).resolve().parents[2]
MONITOR = ROOT / "configs" / "p12_monitor.yaml"
STUDY = ROOT / "configs" / "p12_study.yaml"
THRESHOLDS = ROOT / "results" / "p12" / "dev.json"  # frozen by protocol 12 (`thresholds`); read only
KIND = "drift_flag"
RULES = {"M1": "rule M1, the weekly D2 statistic of the transformer balance",
         "M2": "rule M2, the cumulative sum (CUSUM) of that weekly statistic"}
DIRECTION = {"M_LOW": "lower", "M_HIGH": "higher"}
TEXT = ("Meter {meter} (SIMULATED): {rule_text} of the weekly meter-health monitor (protocol 12) fires for the week "
        "before this day: its readings are {direction} than the transformer balance supports. In the simulated "
        "evaluation of protocol 12, drift was not detectable by this monitor (ledger P12-03, P12-05), so this flag is "
        "a prompt to look at the meter, not evidence of drift. It changes no verdict and no route, and nothing is done "
        "automatically: a person reads it and decides.")


def _yaml(p):
    with open(p, encoding="utf8") as f:
        return yaml.safe_load(f)


def thresholds():
    """theta1 and theta2 as protocol 12 froze them in results/p12/dev.json (read at call time, never written)."""
    with open(THRESHOLDS, encoding="utf8") as f:
        th = json.load(f)["thresholds"]
    return {"theta1": float(th["theta1"]), "theta2": float(th["theta2"])}


def min_weeks(mcfg, scfg):
    """Full weeks of history the monitor needs: at least two training weeks before the scored (last) week."""
    start, train = mcfg["rules"]["start_week"], scfg["week_roles"]["train"]
    W = start + 1
    while P12.week_role_mask(W - 1, start, train).sum() < 2:
        W += 1
    return W


def findings(Eh, Th, ids, mcfg, scfg, th):
    """M1/M2 findings of the last full week of the history (Eh: delivered readings, weeks x 672 rows; Th: transformer
    readings), as (meter id, rule, finding kind) from p12_meter_health.week_findings; [] when the monitor abstains.
    Only meter, rule and direction are kept: protocol 12's route and explanation (a maintenance ticket) are dropped."""
    start = mcfg["rules"]["start_week"]
    B = P12.d2_weeks(Th, impute(Eh))
    W = len(B)
    if W < min_weeks(mcfg, scfg) or not np.isfinite(B).all():
        return []
    c, s, scored = P12.standardise(B, P12.week_role_mask(W, start, scfg["week_roles"]["train"]))
    Z = P12.zscores(B, c, s, scored)
    m1 = np.abs(Z[-1]) > th["theta1"]
    al, st, dr, _ = P12.cusum(Z[start:], mcfg["rules"]["m2"]["k"], th["theta2"])
    none = np.zeros(len(ids), bool)
    fs = P12.week_findings(W - 1, ids, Z[-1], m1, al[-1], dr[-1], st[-1], none, none, th, mcfg)
    return [(str(f["meter"]), str(f["rule"]), str(f["kind"])) for f in fs if f["rule"] in RULES]


def flag(meter, rule, kind):
    return {"kind": KIND, "meters": [meter], "rule": rule, "at_interval": 0,
            "text": TEXT.format(meter=meter, rule_text=RULES[rule], direction=DIRECTION[kind])}


def day(E, A, T, meters, inputs, day0, ctx):
    """Flags of the weekly M1/M2 review before the replayed day (known at 00:00, at_interval 0); None to abstain."""
    rt = ctx.get("runtime") if ctx else None
    if not (isinstance(rt, dict) and rt.get("drift_monitor")):
        return None
    mcfg, scfg = _yaml(MONITOR), _yaml(STUDY)
    W = int(day0) // P12.WEEK
    if W < min_weeks(mcfg, scfg):
        return None
    a = int(day0) - W * P12.WEEK
    Th = np.asarray(T[a:day0], dtype=float)
    if not np.isfinite(Th).all():
        return None
    return [flag(*f) for f in findings(known_by(E, A, a, day0), Th, list(meters), mcfg, scfg, thresholds())] or None


def known_by(E, A, a, day0):
    """Readings of rows a .. day0 as known at 00:00 of the replayed day: NaN where the reading arrived after day0."""
    Eh = np.array(E[a:day0], dtype=float)
    Eh[~(np.asarray(A[a:day0], dtype=float) <= day0)] = np.nan
    return Eh


HOOK = {"day": day, "kinds": (KIND,), "lanes": ("FLAGS",)}
