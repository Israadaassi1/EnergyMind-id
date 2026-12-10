"""Business model: a null unit cost gives a formula, never a number; workload follows the ledger rates."""
import copy
import json

import yaml

from shahid import business_model as bm


def test_null_costs_are_formulas_or_ranges_and_filled_costs_are_numbers():
    cfg = yaml.safe_load(open(bm.CFG_PATH, encoding="utf8"))
    c = bm.costs(cfg)
    for sect in ("one_off", "recurring_per_year"):
        for name, v in c[sect].items():
            assert v["formula"], name
            if v["tnd"] is None and "tnd_low" in v:  # a range gives a low and a high case, never one number
                assert v["tnd_low"] <= v["tnd_high"], name
    # an entry that stays null without a range prints its formula only
    nulls = [k for sec in cfg.values() for k, e in sec.items()
             if isinstance(e, dict) and "value" in e and e["value"] is None and not e.get("range")]
    for k in nulls:
        assert cfg_has_no_number(c, k), k
    filled = copy.deepcopy(cfg)
    for k, v in {"share_substations_without_lv_meter": 0.5, "transformer_lv_meter_unit": 2.0,
                 "transformer_lv_meter_install": 1.0}.items():
        filled["unit_costs"][k]["value"] = v
    n = cfg["design"]["pilot_district_substations"]["value"]
    assert bm.costs(filled)["one_off"]["transformer_lv_meters"]["tnd"] == round(n * 0.5 * 3.0, 2)


def cfg_has_no_number(c, key):
    """A null entry without a range must not produce a number in the lines that use it."""
    lines = {"transformer_lv_meter_unit": c["one_off"]["transformer_lv_meters"],
             "operator_training_per_person": c["one_off"]["operator_training"]}
    cell = lines.get(key)
    return cell is None or (cell["tnd"] is None and "tnd_low" not in cell)


def test_range_gives_low_and_high_not_one_number():
    cfg = yaml.safe_load(open(bm.CFG_PATH, encoding="utf8"))
    cell = bm.costs(cfg)["one_off"]["integration"]
    d, r = cfg["unit_costs"]["integration_person_days"]["range"], cfg["unit_costs"]["engineer_day_rate"]["range"]
    assert cell["tnd"] is None
    assert (cell["tnd_low"], cell["tnd_high"]) == (round(d[0] * r[0], 2), round(d[1] * r[1], 2))


def test_three_labour_rates_are_ordered_and_truck_roll_follows():
    cfg = yaml.safe_load(open(bm.CFG_PATH, encoding="utf8"))
    u = cfg["unit_costs"]
    assert u["operator_hourly_cost"]["value"] < u["operator_hourly_cost_mid"]["value"] <         u["operator_hourly_cost_high"]["value"]
    t = bm.truck_roll(cfg)["tnd_by_rate"]
    assert t["low_legal_minimum"] < t["mid"] < t["high"]


def test_workload_uses_the_confirmatory_rates():
    cfg = yaml.safe_load(open(bm.CFG_PATH, encoding="utf8"))
    gate = {k: json.load(open("results/p2/confirm.json"))[k]["gate"] for k in bm.GRIDS}
    w = bm.workload(cfg, gate)["rural2/ff_1pct/v1"]
    rate = gate["rural2"]["ff_1pct"]["v1"]["human_items_per_transformer_day"]
    assert w["human_items_per_transformer_year"] == rate * cfg["design"]["days_per_year"]["value"]
    b = w["by_review_minutes"]["5"]
    assert b["district_cost"]["tnd"] == round(b["hours_per_district_year"] * cfg["unit_costs"]["operator_hourly_cost"]["value"], 2)


def test_v1_2_costs_use_the_policy_rates_and_v1_matches_the_confirmatory_row():
    cfg = yaml.safe_load(open(bm.CFG_PATH, encoding="utf8"))
    gate = {k: json.load(open("results/p2/confirm.json"))[k]["gate"] for k in bm.GRIDS}
    w12 = bm.workload_v1_2(cfg)
    fam = json.load(open(bm.P11, encoding="utf8"))["families"]
    for grid in bm.GRIDS:
        assert w12[f"{grid}/ff_1pct/v1_2"]["human_items_per_transformer_day"] == \
            fam[f"conf_{grid}_ff/table"]["load"]["v1_2"]["human_items"]["per_day"]
        # P11-11: the policy tables reproduce P2C-04, so version 1 costs the same from either source
        assert abs(w12[f"{grid}/ff_1pct/v1"]["human_items_per_transformer_day"]
                   - gate[grid]["ff_1pct"]["v1"]["human_items_per_transformer_day"]) < 1e-9
        assert w12[f"{grid}/ff_1pct/v1_2"]["by_review_minutes"]["5"]["district_cost_three_rates"]["mid"] < \
            w12[f"{grid}/ff_1pct/v1"]["by_review_minutes"]["5"]["district_cost_three_rates"]["mid"]


def test_bonus_table_has_a_low_high_and_formula_on_every_line_and_old_cells_are_unchanged():
    cfg = yaml.safe_load(open(bm.CFG_PATH, encoding="utf8"))
    c = bm.costs(cfg, bm.workload_v1_2(cfg))
    t = c["bonus_table"]
    assert set(t) == {"budget", "solution_implementation", "production", "continuous_training", "integration",
                      "deployment_cost"}
    for name, line in t.items():
        assert line["formula"] and line["tnd_low"] <= line["tnd_high"], name
    ct, dc, b = t["continuous_training"], t["deployment_cost"], t["budget"]
    assert 0 < ct["tnd_low"] < ct["tnd_high"] and "LOWER BOUND" in dc["note"]
    parts = ("solution_implementation", "deployment_cost", "production", "continuous_training")
    assert abs(b["tnd_low"] - sum(t[k]["tnd_low"] for k in parts)) < 0.05
    assert b["without_operator_review_time"]["tnd_low"] < b["tnd_low"]
    # the pre-T19 cells stay as they were (BIZ-04, BIZ-05, BIZ-06)
    assert (c["one_off"]["integration"]["tnd_low"], c["one_off"]["integration"]["tnd_high"]) == (1596.0, 8145.0)
    assert (c["recurring_per_year"]["hosting"]["tnd_low"], c["recurring_per_year"]["hosting"]["tnd_high"]) == \
        (155.04, 966.0)
    assert c["meter_reference_low_tnd"] == 490.04
    assert c["brief_cost_table"]["budget"]["tnd"] is None
    assert t["integration"]["tnd_low"] == 1596.0 and t["integration"]["tnd_high"] == 8145.0
