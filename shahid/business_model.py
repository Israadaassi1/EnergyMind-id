"""Business-case model: operator workload, avoided false outage verdicts, compute and storage sizing,
and one-off and recurring cost tables in TND.

Reads only `configs/business.yaml`, existing result files cited by the ledger (`results/p2/confirm.json`,
rows P2C-04) and committed dataset files. Writes `results/business/business.json` (stamped).
Status: every output is an ESTIMATE built on SIMULATED rates, except the timing, which is MEASURED on
this machine. A unit cost that is null in the config is reported as a formula, never as a number.

Run: python -m shahid.business_model   (--retime remeasures the compute timing)
Origin: ORIGINAL.
"""
import json
import os
import platform
import sys
import time
from pathlib import Path

import yaml

from shahid import detect
from shahid.stamp import stamp, write_json

CFG_PATH = "configs/business.yaml"
OUT = Path("results/business/business.json")
DATA = "dataset/episodes_semiurb5_seed101"
GRIDS = ["rural2", "semiurb4"]
SCENARIOS = {"ff_1pct": "1% random data loss (nominal)", "loss10": "10% random data loss"}
POLICIES = ["v1", "v1+gate-close", "v1+gate-escalate"]


def val(cfg, key):
    for sect in cfg.values():
        if key in sect:
            return sect[key]["value"]
    raise KeyError(key)


def rng(cfg, key):
    """(low, high) for an entry: a plain value gives (v, v); a null value with a range gives the range;
    a null value without a range gives None (no public source: the formula is printed instead)."""
    for sect in cfg.values():
        if key in sect:
            e = sect[key]
            if e["value"] is not None:
                return (e["value"], e["value"])
            r = e.get("range")
            return None if not r else (r[0], r[1])
    raise KeyError(key)


def combine(cfg, keys, fn):
    """Low and high case of fn(*inputs); every input is monotone increasing, so low uses all lows.
    None when any input has neither a value nor a range."""
    rs = [rng(cfg, k) for k in keys]
    if any(r is None for r in rs):
        return None
    return fn(*[r[0] for r in rs]), fn(*[r[1] for r in rs])


def money(amount_expr, value, span=None):
    """A cost cell: the number when every input is known; a low-high case when an input is a range
    (never a single invented number); otherwise the formula only."""
    cell = {"tnd": None if value is None else round(value, 2), "formula": amount_expr}
    if value is None and span is not None:
        cell["tnd_low"], cell["tnd_high"] = round(span[0], 2), round(span[1], 2)
    return cell


def _row(cfg, per_day):
    """Review hours and cost per district-year for one rate of human items per transformer-day."""
    days, minutes, n_sub = val(cfg, "days_per_year"), val(cfg, "review_minutes_per_item"), \
        val(cfg, "pilot_district_substations")
    rate = val(cfg, "operator_hourly_cost")
    rates = {"low_legal_minimum": rate, "mid": val(cfg, "operator_hourly_cost_mid"),
             "high": val(cfg, "operator_hourly_cost_high")}
    items_year = per_day * days
    row = {"human_items_per_transformer_day": per_day,
           "human_items_per_transformer_year": items_year, "by_review_minutes": {}}
    for m in minutes:
        h_tr = items_year * m / 60
        h_dist = h_tr * n_sub
        row["by_review_minutes"][str(m)] = {
            "hours_per_transformer_year": h_tr,
            "hours_per_district_year": h_dist,
            "hours_per_district_day": h_dist / days,
            "district_cost": money("hours_per_district_year x operator_hourly_cost",
                                   None if rate is None else h_dist * rate),
            "district_cost_three_rates": {
                k: round(h_dist * v, 2) for k, v in rates.items()}}
    return row


def workload(cfg, gate):
    return {f"{grid}/{scen}/{pol}": _row(cfg, gate[grid][scen][pol]["human_items_per_transformer_day"])
            for grid in GRIDS for scen in SCENARIOS for pol in POLICIES}


P11 = "results/p11/policy_eval.json"


def workload_v1_2(cfg):
    """The same costs for the wired policy v1.2 (protocol 11, P11-09, P11-16): fault-free year at 1% loss,
    the basis of P2C-04 (P11-11 shows the two reproduce each other exactly)."""
    fam = json.load(open(P11, encoding="utf8"))["families"]
    return {f"{grid}/ff_1pct/{prof}": _row(cfg, fam[f"conf_{grid}_ff/table"]["load"][prof]["human_items"]["per_day"])
            for grid in GRIDS for prof in ("v1", "v1_2", "v1_2m")}


def avoided(gate):
    out = {}
    for grid in GRIDS:
        for scen in SCENARIOS:
            g = gate[grid][scen]
            base = g["v1"]["false_outage_verdicts_per_transformer_year"]
            out[f"{grid}/{scen}"] = {
                pol: {"false_outage_verdicts_per_transformer_year": g[pol]["false_outage_verdicts_per_transformer_year"],
                      "avoided_vs_v1": base - g[pol]["false_outage_verdicts_per_transformer_year"]}
                for pol in POLICIES}
    return out


def timing(budget):
    """MEASURED: frozen detector on the committed episode dataset (whole simulated year, one transformer)."""
    params = json.load(open("results/detector_params.json"))
    p = {**params["fitted"], **params["thresholds"]["bayes"]}
    inputs = detect.load_inputs(DATA)
    n_meters, n_rows = len(inputs["meters"]), len(inputs["trafo"])
    t0 = time.perf_counter()
    table = detect.evidence_table(inputs, p)
    verdicts = detect.decide_table(table, "bayes", p)
    secs = time.perf_counter() - t0
    assert secs <= budget, f"benchmark exceeded its {budget} s budget"
    days = n_rows / 96
    return {"status": "MEASURED", "dataset": DATA, "meters": n_meters, "simulated_days": days,
            "silent_groups_scored": len(verdicts), "wall_seconds": secs,
            "seconds_per_transformer_year": secs * 365 / days,
            "cpu": platform.processor(), "logical_cpus": os.cpu_count(), "os": platform.platform(),
            "note": "single process; includes evidence and decision for every silent group of the year"}


def storage(cfg):
    """ESTIMATE from committed parquet sizes (one transformer, one simulated year)."""
    d = Path(DATA)
    n_meters = len(detect.load_inputs(DATA)["meters"])
    days = 366  # the committed dataset covers the 2016 profile year
    mr = (d / "observed/meter_readings.parquet").stat().st_size
    tr = (d / "observed/transformer.parquet").stat().st_size
    log = Path("results/decision_log_demo.jsonl")
    log_entries = sum(1 for _ in log.open(encoding="utf8"))
    per_meter_year = mr / n_meters * 365 / days
    return {"status": "ESTIMATE", "basis": "committed parquet sizes (energy, arrival time, voltage per reading)",
            "bytes_meter_readings_per_meter_year": per_meter_year,
            "mb_per_1000_meter_years": per_meter_year * 1000 / 1e6,
            "bytes_transformer_series_per_transformer_year": tr * 365 / days,
            "bytes_per_decision_log_entry": log.stat().st_size / log_entries,
            "hosting_cost": money("hosting_monthly x 12", None)}


def truck_roll(cfg):
    """Cost of one crew visit: labour at the three hourly rates plus diesel. Crew, hours and distance are
    DESIGN CHOICES (not observed), so this is an ESTIMATE range, far below US utility figures."""
    g = lambda k: val(cfg, k)
    fuel = g("truck_roll_km") * g("truck_roll_litres_per_100km") / 100 * g("diesel_pump_price")
    lab = lambda r: g("truck_roll_crew") * g("truck_roll_hours") * r
    cases = {"low_legal_minimum": g("operator_hourly_cost"), "mid": g("operator_hourly_cost_mid"),
             "high": g("operator_hourly_cost_high")}
    return {"status": "ESTIMATE", "fuel_tnd": round(fuel, 2),
            "formula": "crew x hours x hourly_cost + km x litres_per_100km / 100 x diesel_pump_price",
            "tnd_by_rate": {k: round(lab(r) + fuel, 2) for k, r in cases.items()}}


def costs(cfg, w12=None):
    g = lambda k: val(cfg, k)
    n = g("pilot_district_substations")
    f = lambda keys, fn: combine(cfg, keys, fn)
    def cell(expr, keys, fn):
        sp = f(keys, fn)
        v = None if sp is None or any(cfg_null(cfg, k) for k in keys) else sp[0]
        return money(expr, v, sp if v is None else None)
    one_off = {
        "transformer_lv_meters": cell("substations x share_without_lv_meter x (meter_unit + install)",
                                      ["share_substations_without_lv_meter", "transformer_lv_meter_unit",
                                       "transformer_lv_meter_install"], lambda sh, u, i: n * sh * (u + i)),
        "integration": cell("integration_person_days x engineer_day_rate",
                            ["integration_person_days", "engineer_day_rate"], lambda d, r: d * r),
        "operator_training": cell("pilot_operators x operator_training_per_person",
                                  ["pilot_operators", "operator_training_per_person"], lambda o, t: o * t)}
    recurring = {
        "operator_review_time": money("hours_per_district_year x operator_hourly_cost (main recurring cost; "
                                      "hours and three-rate cost in workload)", None),
        "hosting": cell("12 x hosting_monthly", ["hosting_monthly"], lambda h: 12 * h),
        "storage": cell("GB stored x 12 x storage_per_gb_month (size in storage)", ["storage_per_gb_month"],
                        lambda p: 0 * p),
        "recalibration_review": money("(days_per_year / recalibration_interval_days) x review person-days x "
                                      "engineer_day_rate (review person-days: ask STEG)", None),
        "operator_refresher_training": money("pilot_operators x operator_training_per_person x refresher share", None)}
    brief = {  # the labels of the brief's bonus line; unknown parts stay formulas ("ask STEG")
        "budget": {"formula": "deployment + solution implementation + production (first year)",
                   "tnd": None, "note": "not a single number: meter unit price and training price are unknown (ask STEG)"},
        "solution_implementation": {"formula": "integration + historical replay and calibration (Phase A)",
                                    **one_off["integration"]},
        "production": {"formula": "hosting + storage + operator review time (workload, three rates)",
                       "hosting_tnd_per_year": recurring["hosting"],
                       "operator_review_time": "see workload.*.district_cost_three_rates"},
        "continuous_training": {"formula": "recalibration review + operator refresher training",
                                "recalibration_review": recurring["recalibration_review"],
                                "refresher": recurring["operator_refresher_training"]},
        "integration": one_off["integration"],
        "deployment_cost": {"formula": "transformer LV meters (with installation) + operator training",
                            "meters": one_off["transformer_lv_meters"], "training": one_off["operator_training"]}}
    return {"currency": "TND", "usd_rate_tnd_per_usd": g("bct_tnd_per_usd"),
            "usd_lines": "none: no cost has a USD source", "one_off": one_off, "recurring_per_year": recurring,
            "brief_cost_table": brief, "truck_roll": truck_roll(cfg),
            "meter_reference_low_tnd": g("meter_reference_low_tnd"),
            "bonus_table": bonus_table(cfg, w12)}



def _line(formula, low, high, note):
    return {"status": "ESTIMATE", "tnd_low": round(low, 2), "tnd_high": round(high, 2),
            "formula": formula, "note": note}


def bonus_table(cfg, w12=None):
    """T19: a low and a high ESTIMATE with its formula on each of the brief's six cost lines (TND).
    Labour at the legal minimum (low) and the high rate (high); every ASSUMPTION is in configs/business.yaml.
    The meter price is unknown: the deployment line uses the hardware floor (BIZ-06), so it is a lower bound.
    Added beside `brief_cost_table`, which stays as it was. w12 = workload_v1_2(cfg); without it the budget
    leaves out operator review time."""
    n, cyc = val(cfg, "pilot_district_substations"), val(cfg, "days_per_year") / val(cfg, "recalibration_interval_days")
    r_lo, r_hi = val(cfg, "operator_hourly_cost"), val(cfg, "operator_hourly_cost_high")
    day_lo, day_hi = rng(cfg, "engineer_day_rate")
    ops_lo, ops_hi = rng(cfg, "pilot_operators")
    (rv_lo, rv_hi), (rf_lo, rf_hi) = rng(cfg, "recalibration_review_person_days"),         rng(cfg, "operator_refresher_hours_per_year")
    (it_lo, it_hi), (rp_lo, rp_hi) = rng(cfg, "operator_initial_training_hours"), rng(cfg, "replay_person_days")
    (pd_lo, pd_hi) = rng(cfg, "integration_person_days")
    (h_lo, h_hi), (ins_lo, ins_hi) = rng(cfg, "hosting_monthly"), rng(cfg, "transformer_lv_meter_install")
    floor = val(cfg, "meter_reference_low_tnd")
    t = {}
    t["integration"] = _line("integration_person_days x engineer_day_rate", pd_lo * day_lo, pd_hi * day_hi,
                             "three adapters; ASSUMPTION person-days")
    t["solution_implementation"] = _line(
        "integration + replay_person_days x engineer_day_rate",
        pd_lo * day_lo + rp_lo * day_lo, pd_hi * day_hi + rp_hi * day_hi, "adds the Phase A replay; one-off")
    rc = (cyc * rv_lo * day_lo, cyc * rv_hi * day_hi)
    rf = (ops_lo * rf_lo * r_lo, ops_hi * rf_hi * r_hi)
    t["continuous_training"] = _line(
        "(days_per_year / recalibration_interval_days) x recalibration_review_person_days x engineer_day_rate"
        " + pilot_operators x operator_refresher_hours_per_year x operator_hourly_cost",
        rc[0] + rf[0], rc[1] + rf[1],
        f"per year; recalibration {round(rc[0], 2)} to {round(rc[1], 2)}, refresher {round(rf[0], 2)} to "
        f"{round(rf[1], 2)} (operator time only, no course fee)")
    meters = (n * (floor + ins_lo), n * (floor + ins_hi))
    tr = (ops_lo * it_lo * r_lo, ops_hi * it_hi * r_hi)
    t["deployment_cost"] = _line(
        "substations x (meter_reference_low_tnd + transformer_lv_meter_install)"
        " + pilot_operators x operator_initial_training_hours x operator_hourly_cost",
        meters[0] + tr[0], meters[1] + tr[1],
        "LOWER BOUND, once: assumes every substation lacks a meter (share 1; with share 0 the meter part is 0) "
        f"and the meter at its hardware floor, not a price; meters {round(meters[0], 2)} to "
        f"{round(meters[1], 2)}, training time {round(tr[0], 2)} to {round(tr[1], 2)} (no course fee)")
    host = (12 * h_lo, 12 * h_hi)
    review = None if w12 is None else (
        min(w["by_review_minutes"]["5"]["district_cost_three_rates"]["low_legal_minimum"] for k, w in w12.items()
            if k.endswith("/v1_2")),
        max(w["by_review_minutes"]["5"]["district_cost_three_rates"]["high"] for k, w in w12.items()
            if k.endswith("/v1_2")))
    t["production"] = _line(
        "12 x hosting_monthly + storage (included in hosting) + operator review time of policy v1.2",
        host[0] + (review or (0, 0))[0], host[1] + (review or (0, 0))[1],
        f"per year; hosting {round(host[0], 2)} to {round(host[1], 2)}; "
        + ("operator review time, 5 min per item, semiurb4 at the legal minimum to rural2 at the high rate: "
           f"{round(review[0], 2)} to {round(review[1], 2)}" if review else "operator review time not included"))
    first = ["solution_implementation", "deployment_cost", "production", "continuous_training"]
    note = ("first year; the sum of the lines above. Meters are at the hardware floor and course fees are "
            "unknown, so the high figure is NOT an upper bound")
    t["budget"] = _line("solution_implementation + deployment_cost + production + continuous_training",
                        sum(t[k]["tnd_low"] for k in first), sum(t[k]["tnd_high"] for k in first), note)
    t["budget"]["without_operator_review_time"] = {
        "tnd_low": round(t["budget"]["tnd_low"] - (review or (0, 0))[0], 2),
        "tnd_high": round(t["budget"]["tnd_high"] - (review or (0, 0))[1], 2)}
    return t


def cfg_null(cfg, key):
    return rng(cfg, key) is not None and val(cfg, key) is None


def compute_block(cfg):
    """The timing is a measurement: a cost-only rerun keeps the stored one (ledger BUS-04); --retime remeasures."""
    if OUT.exists() and "--retime" not in sys.argv:
        return json.load(open(OUT))["compute"]
    return timing(val(cfg, "timing_budget_seconds"))


def main():
    cfg = yaml.safe_load(open(CFG_PATH, encoding="utf8"))
    gate = {k: json.load(open("results/p2/confirm.json"))[k]["gate"] for k in GRIDS}
    w12 = workload_v1_2(cfg)
    out = {"stamp": stamp({"business": cfg, "source_rows": "P2C-04 (results/p2/confirm.json *.gate); "
                                                            "P11-09, P11-16 (results/p11/policy_eval.json)"},
                          "python -m shahid.business_model"),
           "label": "ESTIMATE on SIMULATED rates, except timing (MEASURED); unknown unit costs are formulas",
           "workload": workload(cfg, gate), "workload_v1_2": w12,
           "false_outage_verdicts": avoided(gate),
           "compute": compute_block(cfg), "storage": storage(cfg), "costs": costs(cfg, w12)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    write_json(OUT, out)
    print(json.dumps({k: out[k] for k in ["compute", "storage"]}, indent=1))


if __name__ == "__main__":
    main()
