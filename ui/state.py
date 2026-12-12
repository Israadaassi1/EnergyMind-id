"""Pure logic of the operator UI preview (no Streamlit): scenario loading, replay cursor, queues.

A scenario is the stored replay of one simulated day (results/demo/<name>.json, shahid.demo_day).
The cursor c is the number of 15-minute intervals elapsed in the day. A silent group with onset
interval o becomes visible at o + K (the detector's silence rule) and shows its evidence at lead
min(c - o - K, L_max); its verdict is final once c >= o + K + decided_lead.
"""
import functools
import hashlib
import json
import math
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "results" / "demo"
LIVE = ROOT / "ui" / "live"   # shahid.live writes the injected day here (git-ignored); never results/ (I7)
LIVE_NAME = "live"
K, L_MAX, INTERVALS = 2, 4, 96
AUDIT_SHARE = 0.2      # DESIGN CHOICE (A-UI-AUDIT): share of automatic closures sent to audit (T34: re-check and watch closures too)
QUEUE_ORDER = ("OUTAGE", "UNCERTAIN", "COMMS_FAILURE")
LANES = ("PROVISIONAL", "AUDIT", "SUPERVISOR", "METER_HEALTH")  # beside the three queues, never merged into them
OPTIONAL_LANES = ("PLANNED", "FLAGS")  # runtime-hook lanes (shahid.runtime_hooks): shown only when they hold an item
POLICY_PROFILE = "v1_2m"  # must equal shahid.explain.DEMO_PROFILE (the profile of the stored logs; tests check)
POLICY_LABEL = ("policy v1.2m (profile v1_2m), re-check run on the delivered readings and their energy, as in the "
                "stage B/C evaluation; defined after stage B, development-only; first independent check: scenario-1 variants")
QKEY = {"outage": "OUTAGE", "uncertain": "UNCERTAIN", "comms": "COMMS_FAILURE", "integrity": "UNCERTAIN",
        "provisional": "PROVISIONAL", "planned": "PLANNED"}  # policy queue name -> console lane
REQUIRED = ("configs/policy_v1_2.yaml","configs/demo_scenarios.yaml", "configs/escalation.yaml", "results/detector_params.json", "results/cp10.json")


def missing_files():
    """Files the console needs and does not find, as repository-relative paths (plain message in the app)."""
    miss = [r for r in REQUIRED if not (ROOT / r).exists()]
    if not DEMO.is_dir() or not any(DEMO.glob("*.json")):
        miss.append("results/demo/*.json (python -m shahid.demo_day)")
    return miss


def folder(name):
    """Where a scenario's replay lives: the stored days in results/demo, the injected day in ui/live (T40)."""
    return LIVE if name == LIVE_NAME else DEMO


def version(name):
    """Modification time of the scenario's replay: the console's cache key, so a new injection is read anew."""
    p = folder(name) / f"{name}.json"
    return p.stat().st_mtime_ns if p.exists() else None


def scenarios():
    d = yaml.safe_load(open(ROOT / "configs" / "demo_scenarios.yaml", encoding="utf8"))
    out = {k: v["description"] for k, v in d["scenarios"].items() if (DEMO / f"{k}.json").exists()}
    if (LIVE / f"{LIVE_NAME}.json").exists():
        out[LIVE_NAME] = "Live injection (SIMULATED): the last day recomputed with injected events"
    return out


def load(name):
    """Scenario with its decision log verified on load: scn['log_check'] = (ok, reason, line). A short or
    unreadable log never raises; its groups get a placeholder hash and the check says what is wrong."""
    from shahid.explain import verify_log_ex
    from shahid import runtime_hooks
    scn = json.loads((folder(name) / f"{name}.json").read_text(encoding="utf8"))
    lp = folder(name) / f"{name}_log.jsonl"
    ok, reason, line = verify_log_ex(lp)
    log, scn["rechecks"], scn["meter_health_log"], scn["hook_log"] = [], {}, [], {}  # verdict entries (one per silent
    # group), kind "recheck" entries, kind "meter_health" entries (T28), and runtime-hook flags by kind (never verdicts)
    hook_kinds = runtime_hooks.entry_kinds()
    for x in (lp.read_bytes().decode("utf8", errors="replace").splitlines() if lp.exists() else []):
        try:
            e = json.loads(x)
        except ValueError:
            e = None
        if isinstance(e, dict) and e.get("kind") == "recheck" and isinstance(e.get("result"), dict):
            scn["rechecks"][e.get("group")] = e
        elif isinstance(e, dict) and e.get("kind") == "meter_health":
            scn["meter_health_log"].append(e)
        elif isinstance(e, dict) and e.get("kind") in hook_kinds:
            scn["hook_log"].setdefault(e["kind"], []).append(e)
        else:
            log.append(e["hash"] if isinstance(e, dict) and isinstance(e.get("hash"), str) else None)
    if len(log) != len(scn["groups"]):
        ok, reason, line = False, f"decision log has {len(log)} entries for {len(scn['groups'])} silent groups", len(log)
    scn["log_check"] = (ok, reason, line)
    day0 = pd.Timestamp(scn["trace"][0]["interval_start"])
    # H5 at runtime: a meter with a replay finding (class H5) marks every silent group that contains it. The review is
    # that of the previous week, available from 00:00 (A-MH-REVIEW), so the static route is correct.
    marked = {e["meter"] for e in scn["meter_health_log"] if e["class"] == "H5"}
    for i, g in enumerate(scn["groups"]):
        g["index"], g["scenario"] = i, name
        g["hash"] = log[i] if i < len(log) and log[i] else f"unlogged-{name}-{i}"
        g["onset_i"] = int((pd.Timestamp(g["onset"]) - day0) / pd.Timedelta(minutes=15))
        g["decided_i"] = g["onset_i"] + K + g["decided_lead"]
        g["v1_escalation"], g["policy_rec"], g["route"] = _routed(g, marked)
        g["escalation"] = g["route"]  # the initial route: a superset of the version 1 fields
    scn["day0"] = day0
    return scn


@functools.lru_cache(1)
def policy_cfg():
    from shahid import policy
    return policy.load_config(ROOT / "configs" / "policy_v1_2.yaml", POLICY_PROFILE)


def _routed(g, marked=frozenset()):
    """Initial route under the console profile (shahid.policy), then the runtime hooks (shahid.runtime_hooks.reroute,
    as for the logged route). The record is the stored verdict record plus the unrounded evidence of the decided
    lead; nothing here reads a label."""
    from shahid import policy, runtime_hooks
    ev = g["leads"][g["decided_lead"]]
    rec = {**g["record"], "evidence_raw": {k: ev[k] for k in ("R", "M", "sd_O", "sd_C")}}
    from shahid import demo_day
    rec = demo_day.mark_integrity(rec, marked, g["meters"])  # same rule as the logged route; A1-integrity, a person only (I5)
    table = policy.load_table(ROOT / "configs" / "escalation.yaml")
    return g["escalation"], rec, runtime_hooks.reroute(rec, policy.route(rec, table, policy_cfg()))


WITHHELD = {"U-witness-unsupported": "UNSUPPORTED", "U-upstream": "UPSTREAM"}  # routes that give no verdict (T27, T29)


def withheld(g):
    """True when the route withholds the verdict (addendum F): the console shows no cause, strength, balance figure or
    expected energy for this group, in any view, whatever the record holds."""
    return bool(g["route"].get("verdict_withheld"))


def shown(g, c=None):
    """The class the console displays for a group: its verdict, 'UNSUPPORTED' or 'UPSTREAM' when the route withholds it,
    and 'UNCERTAIN' while the evidence is still forming (c given). The one place that decides what a group is called."""
    if c is not None and status(g, c) != "decided":
        return "UNCERTAIN"
    return WITHHELD.get(g["route"]["rule"], g["verdict"]) if withheld(g) else g["verdict"]


def thresholds():
    p = json.loads((ROOT / "results" / "detector_params.json").read_text(encoding="utf8"))
    return {"abstain_band": p["thresholds"]["bayes"]["abstain_band"],
            "prior_comms": p["fitted"]["prior_comms"]}


def resolution_snr():
    """Measured resolution limit (SNR at P(correct) = 0.9, nominal development cell, ledger CP10-T3)."""
    b = json.loads((ROOT / "results" / "cp10.json").read_text(encoding="utf8"))["boundary"]
    return b["cp6_nominal"]["snr"]["x90_logistic"]


def resolution(g, limit):
    """Signal-to-noise of the group at its decided lead, as in the resolution-limit analysis
    (expected silent energy / its predictive sd); below the measured limit = not resolvable."""
    ev = g["leads"][g["decided_lead"]]
    sd = math.sqrt(max(ev["sd_C"] ** 2 - ev["sd_O"] ** 2, 0.0))
    snr = abs(ev["M"]) / sd if sd else float("inf")
    return {"snr": snr, "limit": limit, "below": snr < limit}


def trust_flag(g, c, action):
    """Over- and under-trust flag written into the operator log with the action (T34), or None. Never for a withheld
    group (no cause, strength or balance is shown for it, so an action on it is neither). No threshold is chosen
    here (I6): 'strong' is the console's own display rule (shahid.explain.shown_p reads '>0.999' or '<0.001') or a
    balance at or beyond the measured resolution limit (resolution_snr, ledger CP10-T3), the latter for a decided
    cause only. 'fits neither' is the route's own G1 rule."""
    if withheld(g):
        return None
    if action == "APPROVED":
        return "approved_fits_neither" if g["route"]["rule"] == "G1-fits-neither" else None
    if action == "OVERRIDDEN":
        from shahid.explain import shown_p
        p = strength(g, c)
        strong = p is not None and shown_p(p) in (">0.999", "<0.001")
        beyond = g["verdict"] != "UNCERTAIN" and not resolution(g, resolution_snr())["below"]
        return "override_strong" if strong or beyond else None
    return None


def explanation(g):
    """The verdict explanation, built from the verdict record and its route (templates only, I6); it names the
    policy version and carries the guard and re-check sentences, so it never contradicts the route."""
    from shahid import explain, runtime_hooks
    return runtime_hooks.explain(g["policy_rec"], g["route"], explain.explain_policy(g["policy_rec"], g["route"]))


def time_of(scn, i):
    return scn["day0"] + pd.Timedelta(minutes=15 * i)


def status(g, c):
    """'hidden', 'forming' (evidence accumulating) or 'decided' at cursor c."""
    if c < g["onset_i"] + K:
        return "hidden"
    return "decided" if c >= g["decided_i"] else "forming"


def lead_at(g, c):
    return max(0, min(c - g["onset_i"] - K, L_MAX))


def visible(scn, c):
    return [g for g in scn["groups"] if status(g, c) != "hidden"]


def acted(oplog_entries):
    """Item hash -> last operator action (opening an item is logged but is not a decision)."""
    out = {}
    for a in oplog_entries:
        if a["action"] != "OPENED":
            out[a["item"]] = a["action"]
    return out


def audit_key(g):
    """Sample key from stable record fields (scenario, onset, meters, verdict), not from the entry hash, which
    depends on the code version that wrote the log."""
    s = "|".join([g["scenario"], str(g["onset"]), ",".join(sorted(g["meters"])), g["verdict"]])
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16) % 100


def in_audit_sample(g, closed=False, share=AUDIT_SHARE):
    """Deterministic sample (by stable record fields) of automatic closures: comms verdicts the initial route handled
    automatically, and any group a re-check or watch closed (`closed`, from `case`). T34: the first population alone
    held 1 to 3 items per day, none under the key. A withheld group (no verdict given) is never sampled."""
    return (not withheld(g) and (closed or (g["verdict"] == "COMMS_FAILURE" and g["route"]["handled_by"] == "AUTOMATED"))
            and audit_key(g) < share * 100)


def _readings(scn, g):
    """Readings of the group's meters in the re-check window, as delivered in the replay, with their energy."""
    from shahid import demo_day
    return demo_day.delivered_readings(scn, g["meters"], g["onset_i"], policy_cfg()["recheck"]["after_intervals"])


def case(scn, g, c):
    """The live computation (_live) until the replay time c reaches the logged re-check outcome of the group
    (a kind "recheck" entry of the decision log); from then on the logged result stands."""
    e = scn["rechecks"].get(g["index"])
    if e and c >= int(round((pd.Timestamp(e["at"]) - scn["day0"]) / pd.Timedelta(minutes=15))):
        r = e["result"]
        esc = r["state"] == "escalated"
        return {"state": r["state"], "result": r, "entered_i": _at_i(scn, r) if esc else g["decided_i"],
                "lane": QKEY[r["queue"]] if esc else None}
    return _live(scn, g, c)


def _at_i(scn, r):
    return int(round((pd.Timestamp(r["at"]) - scn["day0"]) / pd.Timedelta(minutes=15)))


def _live(scn, g, c):
    """State of a decided group at replay time c: 'final', 'pending' (provisional, re-check open), 'closed' (the
    re-check closed it) or 'escalated' (the re-check sent it to a person), with its lane. Driven by
    shahid.policy.recheck on the readings delivered by c; the clock runs from the silence onset."""
    from shahid import policy
    route = g["route"]
    if route["recheck"] is None:
        return {"state": "final", "lane": QKEY[route["queue"]], "entered_i": g["decided_i"], "result": None}
    memo = scn.setdefault("_cases", {})
    if (g["index"], c) not in memo:
        now, rc = time_of(scn, c), route["recheck"]
        b = policy.backlog(_readings(scn, g), rc["meters"], rc["onset"], now, policy_cfg())
        r = policy.recheck(route, b, now, policy_cfg())
        out = {"state": r["state"], "result": r, "lane": None, "entered_i": g["decided_i"]}
        if r["state"] == "pending":
            out["lane"] = "PROVISIONAL"  # automatic or watched: not human work until the re-check says so
        elif r["state"] == "escalated":
            out["lane"] = QKEY[r["queue"]]
            out["entered_i"] = _at_i(scn, r)
        memo[(g["index"], c)] = out
    return memo[(g["index"], c)]


def policy_notes(g, cs, c, with_route=True):
    """Template sentences (shahid.explain, invariant I6) for the item detail: the guard, the watch, the
    provisional re-check with its due time, and the re-check outcome. Numbers come from the record and route."""
    from shahid import explain
    route, notes = g["route"], [t for t in (explain.explain_route(g["policy_rec"], g["route"]),) if t and with_route]
    rc = route["recheck"]
    if rc and cs["state"] == "pending":
        due_i = g["onset_i"] + round((pd.Timestamp(rc["due_at"]) - pd.Timestamp(g["onset"])) / pd.Timedelta(minutes=15))
        notes.append(f"Re-check due at {rc['due_at']}, {due_i - c} interval(s) from now; until then this is not human work.")
    if cs["state"] in ("closed", "escalated"):
        notes.append(explain.explain_recheck(g["policy_rec"], cs["result"]))
    return notes


ACTION_HEAD = {"AUTOMATED": "Automatic, no person needed now", "WATCH": "Watch, no person needed yet",
               "HUMAN": "A person decides"}
TICKET_NAME = {"concentrator_ticket": "a communications ticket for the data team"}


def action_line(g, cs):
    """What the rule does with a decided item, for the item card: who acts, the route's own action text (verbatim
    from the route, configs/escalation.yaml through policy v1.2; I6) and, for a route handled automatically, the
    ticket kind shahid.outbox.kind_for gives it. The T42 hook writes that ticket only when a day is written with an
    outbox folder; the committed replays write none, so the line says so. I5: an automatic line never names a crew
    or a customer action. cs: state.case of the group (an escalated re-check hands the case to a person)."""
    from shahid import outbox
    r = g["route"]
    code = r["rule"].split("-")[0]
    if cs is not None and cs["state"] == "escalated":
        return {"who": "HUMAN", "rule": code, "ticket": None,
                "text": f"A person decides (rule {code}): the automatic re-check sent this case to a person."}
    who = r["handled_by"]
    ticket = outbox.kind_for(r) if who == "AUTOMATED" and not r.get("verdict_withheld") else None
    head = "Closed automatically by the re-check" if cs is not None and cs["state"] == "closed" else ACTION_HEAD[who]
    text = f"{head} (rule {code}): {r['action']}"
    if ticket:
        text += (f" Ticket kind `{ticket}` ({TICKET_NAME.get(ticket, ticket)}): this replay sends it nowhere; a day "
                 "written with an outbox folder (`SHAHID_OUTBOX`) writes it there as a file. Nothing automatic sends "
                 "a crew or acts on a customer.")
    return {"who": who, "rule": code, "ticket": ticket, "text": text}


HEALTH_STATUS = {"H5": "investigator only", "H4_OR_H5": "a person decides, nothing automatic",
                 "H4": "maintenance ticket proposed; a person decides any visit"}


def health_items(scn, c):
    """The weekly meter-health review (T28) as lane items from the review time on: one per chained
    kind "meter_health" entry, text from configs/p12_monitor.yaml templates (I6). Read-only: no route, outbox
    or customer is touched here (I5)."""
    return [{"meter": e["meter"], "week": e["week"], "rule": e["rule"], "class": e["class"], "who": e["route"]["human"],
             "status": HEALTH_STATUS[e["class"]], "text": e["explanation"], "hash": e["hash"]}
            for e in scn.get("meter_health_log", []) if c >= scn.get("meter_health", {}).get("at_interval", 0)]


def queues(scn, c, oplog_entries):
    """The three queues, never merged, plus the audit sample and the supervisor lane. Decided items only. The
    optional lanes: PLANNED (groups a runtime hook routed to queue "planned") and FLAGS (runtime-hook flags)."""
    from shahid import runtime_hooks
    last = acted(oplog_entries)
    done = {h for h, a in last.items() if a in ("APPROVED", "OVERRIDDEN", "ESCALATED")}
    q = {k: [] for k in (*QUEUE_ORDER, *LANES, *OPTIONAL_LANES)}
    for g in visible(scn, c):
        if status(g, c) != "decided":
            continue
        if last.get(g["hash"]) == "ESCALATED":  # an escalation moves to the supervisor lane, it does not vanish
            q["SUPERVISOR"].append(g)
            continue
        if g["hash"] in done:
            continue
        cs = case(scn, g, c)
        if in_audit_sample(g, cs["state"] == "closed"):
            q["AUDIT"].append(g)
        if cs["state"] != "closed":  # a re-check that closed the item takes it out of every queue
            q[cs["lane"]].append(g)
    q["METER_HEALTH"] = health_items(scn, c)
    q["FLAGS"] = runtime_hooks.ui_items(scn, c)
    return q


def tally(scn, c):
    dec = [g for g in visible(scn, c) if status(g, c) == "decided"]
    counts = {k: sum(shown(g) == k for g in dec) for k in QUEUE_ORDER}
    lat = sorted(g["decided_lead"] + K for g in dec)
    return {"counts": counts, "decided": len(dec),
            "abstention_share": counts["UNCERTAIN"] / len(dec) if dec else None,
            "median_latency": lat[len(lat) // 2] if lat else None,
            "forming": sum(status(g, c) == "forming" for g in scn["groups"])}


# ---- console redesign (phase2-dashboard-v2): everything below is derived from the replay files ---------------
def spec(name):
    """Scenario entry of configs/demo_scenarios.yaml: description, shows, default_cursor. The live day keeps its
    own entry in its replay file (key "live", written by shahid.live)."""
    if name == LIVE_NAME:
        return _live_spec(version(name))
    d = yaml.safe_load(open(ROOT / "configs" / "demo_scenarios.yaml", encoding="utf8"))["scenarios"][name]
    return {"description": d["description"], "shows": d.get("shows", []),
            "default_cursor": int(d.get("default_cursor", 40))}


@functools.lru_cache(4)
def _live_spec(_version):
    """The live day's entry, read once per written file (_version: its modification time)."""
    doc = json.loads((LIVE / f"{LIVE_NAME}.json").read_text(encoding="utf8"))
    lv = doc.get("live", {})
    return {"description": doc.get("description", ""), "shows": lv.get("shows", []),
            "default_cursor": int(lv.get("default_cursor", 40)), "injected": lv.get("injected", []),
            "base": lv.get("base")}


def feeder_of(scn, g):
    """Feeder index shared by the group's meters (network topology), or None when they span feeders."""
    f = {scn["feeder"][scn["meter_id"].index(m)] for m in g["meters"]}
    return f.pop() if len(f) == 1 and -1 not in f else None


def closed(log):
    return {h for h, a in acted(log).items() if a in ("APPROVED", "OVERRIDDEN", "ESCALATED")}


def stats_at(scn, c):
    """Reporting counts known at replay time c (results/demo trace, shahid.demo_day.cursor_stats)."""
    return scn["trace"][max(0, min(c, INTERVALS - 1))]


def kpis(scn, c, log):
    """Values of the six KPI tiles at replay time c, with the 1-hour-earlier comparator where defined."""
    q, q0 = queues(scn, c, log), queues(scn, max(c - 4, 0), log)
    dec = sorted((g for g in visible(scn, c) if status(g, c) == "decided"), key=lambda g: g["decided_i"])
    lat = sorted(g["decided_lead"] + K for g in dec)
    share, k = [], 0
    for i, g in enumerate(dec, 1):  # abstention share after each decision, in time order
        k += shown(g) == "UNCERTAIN"
        share.append(k / i)
    s, s0 = stats_at(scn, c), stats_at(scn, max(c - 4, 0))
    quart = (lambda p: lat[min(len(lat) - 1, int(p * len(lat)))]) if lat else (lambda p: None)
    return {"queue": {key: len(q[key]) for key in QUEUE_ORDER}, "queue_before": {key: len(q0[key]) for key in QUEUE_ORDER},
            "decided": len(dec), "abstained": k, "share_series": share,
            "forming": sum(status(g, c) == "forming" for g in scn["groups"]),
            "recheck": len(q["PROVISIONAL"]),
            "latency_median": quart(0.5), "latency_q1": quart(0.25), "latency_q3": quart(0.75),
            "latency_series": [g["decided_lead"] + K for g in dec],
            "n_meters": scn["n_meters"], "reporting": s["n_reporting"], "reporting_before": s0["n_reporting"],
            "late": s["n_late"], "outstanding": s["n_outstanding"],
            "reporting_series": [t["n_reporting"] for t in scn["trace"][: c + 1]],
            "audit": len(q["AUDIT"])}


def matrix(scn, c, log):
    """Decided items per class: awaiting (open in a queue) and resolved (closed by an operator action)."""
    done = closed(log)
    dec = [g for g in visible(scn, c) if status(g, c) == "decided"]
    return {k: {"awaiting": sum(shown(g) == k and g["hash"] not in done for g in dec),
                "resolved": sum(shown(g) == k and g["hash"] in done for g in dec)} for k in QUEUE_ORDER}


def strength(g, c):
    """Current evidence strength for the group's own verdict (a score, not a frequency): 1 - comms score for an
    outage, the comms score otherwise; None for a group whose verdict is withheld."""
    if withheld(g):
        return None
    p = g["leads"][g["decided_lead"] if status(g, c) == "decided" else lead_at(g, c)]["posterior_comms"]
    return None if p is None else (1 - p if g["verdict"] == "OUTAGE" and status(g, c) == "decided" else p)


def meter_view(scn, c):
    """Per meter at replay time c: intervals since its last known reading (lag) and its last voltage."""
    rel, V = scn["arrival"], scn["voltage_v"]
    out = []
    for m in range(scn["n_meters"]):
        s = next((s for s in range(c - 1, -1, -1) if 0 <= rel[s][m] <= c), None)
        out.append({"lag": c - 1 - s if s is not None else c, "voltage_v": V[s][m] if s is not None else None})
    return out


def jump(scn, text):
    """Jump-search: a meter id ('m042'), a group number ('7' or '#7') or a time ('hh:mm').
    Returns (group or None, cursor or None, hint)."""
    t = (text or "").strip().lower().lstrip("#")
    if not t:
        return None, None, ""
    if t.startswith("m") and t[1:].isdigit():
        mid = f"m{int(t[1:]):03d}"
        if mid not in scn["meter_id"]:
            return None, None, f"no meter {mid} on this grid"
        hits = [g for g in scn["groups"] if mid in g["meters"]]
        if not hits:
            return None, None, f"{mid} was never silent on this day"
        g = hits[-1]
        return g, g["onset_i"] + K, ""
    if t.isdigit():
        i = int(t)
        g = next((x for x in scn["groups"] if x["index"] == i), None)
        return (g, g["onset_i"] + K, "") if g else (None, None, f"no silent group {i} (0 to {len(scn['groups']) - 1})")
    if ":" in t:
        try:
            h, mnt = (int(x) for x in t.split(":"))
            assert 0 <= h < 24 and 0 <= mnt < 60
        except (ValueError, AssertionError):
            return None, None, "time as hh:mm"
        c = (h * 60 + mnt) // 15
        g = next((x for x in scn["groups"] if x["onset_i"] <= c < x["onset_i"] + K + L_MAX + 1), None)
        return g, (max(c, g["onset_i"] + K) if g else c), ""
    return None, None, "type a meter id (m042), a group number (7) or a time (10:15)"


def next_event(scn, c):
    """Replay time at which the next silent group becomes visible after c, or None."""
    return min((g["onset_i"] + K for g in scn["groups"] if g["onset_i"] + K > c), default=None)


def shift_report(name, scn, c, log):
    """Markdown shift summary at replay time c: decisions, open queues, operator actions, chain head."""
    from theme import BANNER, SHORT, fmt_hm, fmt_int, fmt_p  # theme is pure (no Streamlit)
    by_hash = {g["hash"]: g for g in scn["groups"]}
    dec = sorted((g for g in visible(scn, c) if status(g, c) == "decided"), key=lambda g: g["decided_i"])
    q = queues(scn, c, log)
    lines = [f"# SHAHID shift report — {name}", "", f"**{BANNER}**", "",
             f"Replayed day {scn['day0']:%Y-%m-%d}, report at replay time {fmt_hm(c)}; frozen detector version 1.", "",
             "## Decisions", "", "| Decided | Onset | Meters | Verdict | Comms strength | Handled by | Rule |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {fmt_hm(g['decided_i'])} | {fmt_hm(g['onset'])} | {fmt_int(g['n_meters'])} | {SHORT[shown(g)] if withheld(g) else g['verdict']} | "
              f"{'—' if withheld(g) else fmt_p(g['posterior_comms'])} | {g['escalation']['handled_by']} | {g['escalation']['rule']} |" for g in dec]
    lines += ["", "## Open at hand-over", ""] + [f"- {k}: {fmt_int(len(q[k]))}" for k in (*QUEUE_ORDER, *LANES, *OPTIONAL_LANES)
                                                         if k not in OPTIONAL_LANES or q[k]]
    lines += ["", "## Operator actions", "", "| Time (UTC) | Action | User | Item onset | Seconds | Reason |", "|---|---|---|---|---|---|"]
    for e in log:
        g = by_hash.get(e["item"])
        lines.append(f"| {e['timestamp']} | {e['action']} | {e['user']} | {fmt_hm(g['onset']) if g else 'other scenario'} | "
                     f"{e.get('seconds', '')} | {e.get('reason', '')}{' (replacement: ' + e['replacement'] + ')' if e.get('replacement') else ''} |")
    lines += ["", f"Operator-log chain head: `{log[-1]['hash'] if log else 'genesis (no action)'}`", ""]
    return "\n".join(lines)
