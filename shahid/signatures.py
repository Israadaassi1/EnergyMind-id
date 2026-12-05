"""Anonymous failure signatures: the `events[]` of a sharing bulletin, built from what an operator confirmed.

Origin: ORIGINAL (Phase 1 promise 5, "a bulletin of frozen thresholds and anonymous failure signatures"; the schema
field existed with no producer). Status: IMPLEMENTED; SIMULATED; a demonstration, never a measurement (no rate).

Producer. A node's confirmed events come from its own operator log, never from ground truth (I3): the last
decision an operator took on a verdict counts when it is APPROVED (the cause shown) or OVERRIDDEN with a
replacement cause; a fast approval (flagged `fast` by ui/oplog.py, the rubber-stamp signal) confirms nothing, and a
later deferral or escalation withdraws an earlier confirmation. Only OUTAGE and communication failure are signatures; UNCERTAIN, UNSUPPORTED, UPSTREAM,
DEFERRED and ESCALATED leave nothing. Each event keeps four coarse fields (cause, decision lead, size class,
confirmed): no time, no item hash, no user, no reason and no meter id leaves the node
(schemas/bulletin.schema.json `$defs.event`, closed; docs/SHARING_PROTOCOL.md section 1).

Consumer. Peers' signatures are context for a person: counts by cause, size class and lead, from accepted
bulletins only. They never enter the detector, a verdict, a route or a re-check (I5): `peer_note` returns a
template sentence and nothing else reads the counts (I6).
"""
from collections import Counter

CAUSE = {"OUTAGE": "OUTAGE", "COMMS_FAILURE": "COMMS"}   # console class -> bulletin cause; anything else is not shared
DECISIONS = ("APPROVED", "OVERRIDDEN", "DEFERRED", "ESCALATED")  # operator decisions; OPENED is not one
SIMULATED_PEERS = "SIMULATED exchange: the two other nodes send fixed placeholders, not operator decisions."


def size_class(n_meters):
    """The schema's coarse group size: '1-2', '3-9' or '10+'."""
    n = int(n_meters)
    if n < 1:
        raise ValueError("a silent group has at least one meter")
    return "1-2" if n <= 2 else "3-9" if n <= 9 else "10+"


def events_from_log(oplog_entries, items):
    """Confirmed events of one node.

    oplog_entries: operator-log entries in log order (dicts with 'action', 'item', optional 'replacement').
    items: {item hash: {"cause": class the operator was shown, "lead": decision lead, "n_meters": group size}}.
    Returns a list of schema events, sorted, so the same decisions give the same bulletin."""
    last = {}
    for e in oplog_entries:
        if e.get("action") in DECISIONS and e.get("item") in items:
            last[e["item"]] = e
    out = []
    for h, e in last.items():
        if e["action"] == "APPROVED" and not e.get("fast"):
            cause = CAUSE.get(items[h]["cause"])
        elif e["action"] == "OVERRIDDEN":
            cause = CAUSE.get(e.get("replacement"))
        else:
            cause = None
        if cause is None:
            continue
        out.append({"cause": cause, "lead": int(items[h]["lead"]), "size_class": size_class(items[h]["n_meters"]),
                    "confirmed": True})
    return sorted(out, key=lambda v: (v["cause"], v["size_class"], v["lead"]))


def peer_counts(bulletins, exclude=None):
    """Counter of (cause, size_class, lead) over the confirmed events of the given (accepted) bulletins, leaving
    out the node `exclude` (a node does not learn from itself)."""
    c = Counter()
    for b in bulletins:
        if b.get("node") == exclude:
            continue
        for v in b.get("events") or []:
            if v.get("confirmed"):
                c[(v["cause"], v["size_class"], int(v["lead"]))] += 1
    return c


def peer_note(counts, n_meters, lead):
    """Template sentence for a person about one silent group: what peers confirmed for the same size class and
    lead. Context only (I5, I6)."""
    sc = size_class(n_meters)
    o, m = counts.get(("OUTAGE", sc, int(lead)), 0), counts.get(("COMMS", sc, int(lead)), 0)
    if o == m == 0:
        return f"No peer has shared a confirmed event of {sc} meters at this decision point."
    return (f"Peers confirmed {o} outage{'s' if o != 1 else ''} and {m} communication failure{'s' if m != 1 else ''} "
            f"of {sc} meters at this decision point. Context only: it does not change this verdict.")
