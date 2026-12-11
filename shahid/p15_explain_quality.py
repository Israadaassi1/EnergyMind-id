"""Protocol 15 (T33): automated explanation-quality measure of the shipped decision logs. SIMULATED.

Protocol: docs/process/protocols/15_explain_quality.md (registered before this code). Measures faithfulness share,
template coverage, counterfactual present, withheld compliance, Flesch reading ease (in-house syllable rule) and
length in words, overall and per entry kind, for all logs and for replays only. NOT a usefulness or trust measure:
the people study (protocol 07b) stays cut. Reads the decision logs, the frozen detector parameters and configs/ only;
no label, no *_eval.json. Development-only.

  python -m shahid.p15_explain_quality      -> results/p15/explain_quality.json (stamped, deterministic)
"""
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

import yaml

from shahid import explain
from shahid.stamp import stamp, write_json

PROTOCOL = "docs/process/protocols/15_explain_quality.md"
OUT = Path("results/p15/explain_quality.json")
LABEL = "SIMULATED"
NOTE = ("Properties of the explanation texts only: faithfulness, coverage, counterfactual, withheld compliance, "
        "a readability proxy and length. Not a usefulness or trust measure; the people study (protocol 07b) stays cut.")
NUM = re.compile(r"-?\d+(?:\.\d+)?")  # the rule of tests/test_explain.py
BOUNDS = ("0.999", "0.001")  # display bounds of explain.shown_p
CHAIN = ("hash", "prev", "log_id", "seq")
CF = {"CHANGE": "What would change the call",
      "GUARD_TAIL": "No change of the unexplained energy that would flip the call is given",
      "NO_FLIP": "With the same expected energy and spreads, no value of the unexplained energy changes this call"}
WITHHELD_FORBIDDEN = ("most likely lost power", "most likely still have power", "leans towards a communication failure",
                      "cannot tell whether these customers lost power", "Evidence strength", "Confidence in this cause",
                      "would normally use", "that no reporting meter accounts for", "If power were lost",
                      *CF.values())
UNREACHABLE = ("W-timeout", "W-closed-no-verdict", "default", "A2-incomplete", "M_HIGH", "M_LOW")  # section 2.2
REGISTERED_RULES = ("R1-large-outage", "R2-confident-outage", "R3-confident-comms-provisional", "R4-comms-other",
                    "R5-uncertain", "default", "A1-integrity", "A2-incomplete", "G1-fits-neither", "W-watch",
                    "W-outage-watch", "W-closed", "W-escalated", "W-timeout", "W-closed-no-verdict", "W-outage-closed",
                    "W-outage-escalated", "E-closed", "E1-backlog-missing", "E2-backlog-shows-no-power",
                    "U-witness-unsupported", "U-upstream")  # protocol 15 section 2.2, configs at 800e68d
REGISTERED_FINDINGS = ("M_HIGH", "R2_FROZEN", "M_LOW", "R1_REPLAY")
ENTRY_KINDS = ("verdict", "recheck", "meter_health")
DECIDED = ("OUTAGE", "COMMS_FAILURE")


# ------------------------------------------------------------------ readability (protocol 15, section 2.5)
_SENT_END = re.compile(r"(?<=[.!?])(?=\s|$)")
_VOWELS = re.compile(r"[aeiouy]+")


def words(text):
    return [w for w in text.split() if re.search(r"[A-Za-z0-9]", w)]


def sentences(text):
    return max(1, sum(1 for s in _SENT_END.split(text) if words(s)))


def syllables(word):
    """Vowel runs (y a vowel) of the word's ASCII letters, minus a silent final e (not consonant + "le"); no letter: 1."""
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    n = len(_VOWELS.findall(w))
    if n > 1 and w.endswith("e") and not (w.endswith("le") and len(w) > 2 and w[-3] not in "aeiouy"):
        n -= 1
    return max(1, n)


def flesch(text):
    """(FRE, words, sentences, syllables); FRE None without a word."""
    ws = words(text)
    if not ws:
        return None, 0, 0, 0
    s, y = sentences(text), sum(syllables(w) for w in ws)
    return 206.835 - 1.015 * len(ws) / s - 84.6 * y / len(ws), len(ws), s, y


# ------------------------------------------------------------------ faithfulness (protocol 15, section 2.1)
def kind_of(entry):
    return entry.get("kind", "verdict")


def _fields(entry):
    return {k: v for k, v in entry.items() if k not in CHAIN and k != "explanation"}


def allowed(entry, monitor):
    """Allowed number tokens of one entry, per kind (verdict: the rule of tests/test_explain.py)."""
    kind = kind_of(entry)
    if kind != "verdict":
        out = set(NUM.findall(json.dumps(_fields(entry))))
        if kind == "meter_health":
            r = (monitor.get("rules") or {}).get(str(entry.get("rule", "")).lower()) or {}
            if "min_run" in r:
                out.add(format(r["min_run"], ".0f"))
        return out
    rec, route = entry["record"], entry["escalation"]
    a = explain.detector_p()["abstain_band"]
    out = set(NUM.findall(json.dumps(rec) + json.dumps(route))) | {str(explain._num(a, 3)), str(explain._num(1 - a, 3))}
    out |= set(BOUNDS)
    ev = explain._raw(rec)
    if ev is not None:
        out |= set(NUM.findall(explain.shown_p(explain.strength(rec))))
        if explain.counterfactual(rec, route).startswith(CF["CHANGE"]):
            f = explain.flips(*ev, _k(route))
            out |= {str(explain._num(abs(x))) for st in f.values() for x, v in st if v != "GUARD"}
    return out


def _k(route):
    return explain._policy_cfg(route.get("profile") or explain.DEMO_PROFILE)["guard"]["k"]


def untraced(entry, monitor):
    ok = allowed(entry, monitor)
    return [n for n in NUM.findall(entry.get("explanation") or "") if n not in ok]


# ------------------------------------------------------------------ counterfactual (protocol 15, section 2.3)
def cf_form(text):
    return next((k for k, p in CF.items() if p in text), None)


def cf_absence(entry):
    """Reason a verdict text has no counterfactual, first match in the protocol's order."""
    rec, route = entry["record"], entry["escalation"]
    ev = explain._raw(rec)
    if ev is None:
        return "no unrounded evidence"
    if ev[1] < 0:
        return "net export"
    verdict, p, _ = explain._score(*ev)
    if p is None:
        return "no score"
    if verdict != rec.get("cause"):
        return "recomputed verdict differs"
    if explain.counterfactual(rec, route):
        return "computed but missing from the text"
    return "none of the listed reasons"  # cannot happen with explain.counterfactual as at registration


# ------------------------------------------------------------------ assembly
def _share(k, n):
    return {"n": n, "k": k, "share": round(k / n, 4) if n else None}


def _dist(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0, "min": None, "median": None, "max": None}
    return {"n": len(xs), "min": round(min(xs), 2), "median": round(statistics.median(xs), 2), "max": round(max(xs), 2)}


def rule_of(entry):
    kind = kind_of(entry)
    if kind == "verdict":
        return (entry.get("escalation") or {}).get("rule")
    if kind == "meter_health":
        return entry.get("finding")
    return entry.get("rule")


def coverage_items():
    """(route rules, finding kinds) from the configs at the measured commit."""
    v1 = yaml.safe_load(open("configs/escalation.yaml", encoding="utf8"))
    v12 = yaml.safe_load(open("configs/policy_v1_2.yaml", encoding="utf8"))
    mon = yaml.safe_load(open("configs/p12_monitor.yaml", encoding="utf8"))
    rules = [r["id"] for r in v1["rules"]] + ["default"] + list(v12["rules"])
    return rules, list(mon["templates"])


def coverage(rows, rules, findings):
    fired_rules = {r["rule"] for r in rows if r["kind"] in ("verdict", "recheck") and r["nonempty"]}
    fired_find = {r["rule"] for r in rows if r["kind"] == "meter_health" and r["nonempty"]}
    fired_kind = {r["kind"] for r in rows if r["nonempty"]}
    fam = {"route_rules": (rules, fired_rules), "finding_kinds": (findings, fired_find),
           "entry_kinds": (list(ENTRY_KINDS), fired_kind)}
    out, all_items, all_fired = {}, [], set()
    for name, (items, fired) in fam.items():
        hit = [i for i in items if i in fired]
        out[name] = {**_share(len(hit), len(items)), "never_fired": [i for i in items if i not in fired]}
        all_items += [(name, i) for i in items]
        all_fired |= {(name, i) for i in hit}
    out["pooled"] = _share(len(all_fired), len(all_items))
    reach = [x for x in all_items if x[1] not in UNREACHABLE]
    out["pooled_reachable_v1_2m"] = {**_share(sum(x in all_fired for x in reach), len(reach)),
                                     "excluded": list(UNREACHABLE)}
    out["added_after_registration"] = ([r for r in rules if r not in REGISTERED_RULES]
                                       + [f for f in findings if f not in REGISTERED_FINDINGS])
    return out


def summarise(rows, rules, findings):
    kinds = sorted({r["kind"] for r in rows})
    by = {"overall": rows, **{k: [r for r in rows if r["kind"] == k] for k in kinds}}
    out = {"counts": {k: len(v) for k, v in by.items()}, "faithfulness": {}, "readability_fre": {},
           "words_per_sentence": {}, "length_words": {}}
    for k, rs in by.items():
        out["faithfulness"][k] = _share(sum(r["faithful"] for r in rs), len(rs))
        out["readability_fre"][k] = {**_dist([r["fre"] for r in rs]), "no_words": sum(r["fre"] is None for r in rs)}
        out["words_per_sentence"][k] = _dist([r["words"] / r["sentences"] for r in rs if r["words"]])
        out["length_words"][k] = _dist([r["words"] for r in rs if r["words"]])
    out["faithfulness"]["pass_mark"] = 1
    out["faithfulness"]["passed"] = None if not rows else out["faithfulness"]["overall"]["k"] == len(rows)
    out["faithfulness"]["unfaithful"] = [{"file": r["file"], "seq": r["seq"], "kind": r["kind"],
                                          "untraced": r["untraced"]} for r in rows if not r["faithful"]]
    for group, cond in (("decided", lambda r: r["cause"] in DECIDED), ("uncertain", lambda r: r["cause"] == "UNCERTAIN")):
        rs = [r for r in rows if r["kind"] == "verdict" and not r["withheld"] and cond(r)]
        forms = {f: sum(r["cf"] == f for r in rs) for f in CF}
        reasons = {}
        for r in rs:
            if r["cf"] is None:
                reasons[r["cf_absence"]] = reasons.get(r["cf_absence"], 0) + 1
        out[f"counterfactual_{group}"] = {"any": _share(sum(r["cf"] is not None for r in rs), len(rs)),
                                          "change_literal": _share(forms["CHANGE"], len(rs)),
                                          "by_template": forms, "absent_by_reason": dict(sorted(reasons.items()))}
    wh = [r for r in rows if r["withheld"]]
    ok = sum(not r["withheld_leaks"] for r in wh)
    out["withheld_compliance"] = {**_share(ok, len(wh)), "pass_mark": 1,
                                  "passed": None if not wh else ok == len(wh),
                                  "leaks": [{"file": r["file"], "seq": r["seq"], "strings": r["withheld_leaks"]}
                                            for r in wh if r["withheld_leaks"]]}
    out["coverage"] = coverage(rows, rules, findings)
    return out


def entry_row(name, entry, monitor):
    text = entry.get("explanation") or ""
    kind, route = kind_of(entry), entry.get("escalation") or {}
    fre, nw, ns, ny = flesch(text)
    bad = untraced(entry, monitor)
    withheld = kind == "verdict" and bool(route.get("verdict_withheld"))
    cause = (entry.get("record") or {}).get("cause") if kind == "verdict" else None
    cf = cf_form(text) if kind == "verdict" else None
    return {"file": name, "seq": entry.get("seq"), "kind": kind, "rule": rule_of(entry), "cause": cause,
            "withheld": withheld, "nonempty": bool(text.strip()), "words": nw, "sentences": ns, "syllables": ny,
            "fre": None if fre is None else round(fre, 2), "faithful": not bad, "untraced": bad, "cf": cf,
            "cf_absence": cf_absence(entry) if kind == "verdict" and not withheld and cf is None else None,
            "withheld_leaks": [s for s in WITHHELD_FORBIDDEN if s in text] if withheld else []}


# Protocol 15, section 1: the population is the decision logs committed at the merge named after T29. A day added
# later (SURGEDAY, 11 Dec 2026: surge_or_bad_reading) is outside it, so a rerun keeps the registered population
# (tests/test_p15.py checks this list against the stamped result).
POPULATION = tuple(f"results/demo/{n}_log.jsonl" for n in (
    "all_paths", "both_at_once", "calm", "concentrator_comms", "feeder_outage", "feeder_outage_morning", "midday_pv",
    "showcase", "small_group"))


def default_logs():
    return list(POPULATION) + ["results/decision_log_demo.jsonl"]


def main(paths=None, out=OUT):
    paths = [Path(p) for p in (paths or default_logs())]
    paths = sorted(paths, key=lambda p: p.as_posix())
    monitor = yaml.safe_load(open("configs/p12_monitor.yaml", encoding="utf8"))
    rules, findings = coverage_items()
    logs, rows = [], []
    for p in paths:
        if p.name.endswith("_eval.json"):
            raise ValueError(f"{p}: evaluation files hold simulation outcomes and are never read here")
        ok, reason, line = explain.verify_log_ex(p)
        if not ok:
            raise SystemExit(f"{p}: chain broken ({reason}, line {line}); the population is not the committed one")
        data = p.read_bytes()
        logs.append({"path": p.as_posix(), "sha256": hashlib.sha256(data).hexdigest(), "chain": reason,
                     "constructed_day": p.name.startswith("all_paths")})
        for line_ in data.decode("utf8").splitlines():
            if line_.strip():
                e = json.loads(line_)
                if "explanation" in e:
                    rows.append(entry_row(p.as_posix(), e, monitor))
    replays = {lg["path"] for lg in logs if not lg["constructed_day"]}
    doc = {"stamp": stamp({"logs": [lg["path"] for lg in logs], "protocol": PROTOCOL}, "python -m shahid.p15_explain_quality"),
           "label": LABEL, "note": NOTE, "protocol": PROTOCOL, "logs": logs,
           "all": summarise(rows, rules, findings),
           "replays_only": summarise([r for r in rows if r["file"] in replays], rules, findings),
           "entries": rows}
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, doc)
    a = doc["all"]
    print(f"{LABEL}: {len(rows)} entries in {len(logs)} logs; faithfulness {a['faithfulness']['overall']['share']} "
          f"(pass mark 1: {a['faithfulness']['passed']}); withheld compliance {a['withheld_compliance']['share']}; "
          f"-> {out}")
    return doc


if __name__ == "__main__":
    main(sys.argv[1:] or None)
