"""File outbox: one JSON ticket per routed item, written into a folder (schemas/ticket.schema.json).

Origin: ORIGINAL. Status: IMPLEMENTED; DESIGN CHOICE for the field set; SIMULATED, no utility system.
A utility's outage-management system reads the folder; SHAHID opens no connection. The kinds are the ones
docs/ACTION_CATALOGUE.md allows. A crew visit or a disconnection is never a kind: it is a person's decision
outside SHAHID (invariant I5). An outage, an integrity case or anything not automated always needs a person.
"""
import hashlib
import json
import os
from pathlib import Path

from shahid import explain

KINDS = ("concentrator_ticket", "maintenance_ticket", "human_review", "integrity_queue")


def kind_for(route):
    """The ticket kind of a route. maintenance_ticket (meter fault, H4) has no detector yet: pass it by hand."""
    if route.get("queue") == "integrity":
        return "integrity_queue"
    if route["handled_by"] == "AUTOMATED":
        return "concentrator_ticket"
    return "human_review"


def ticket(rec, route, kind=None):
    """The ticket for one verdict record and its route (explain.escalate or policy.route output)."""
    kind = kind or kind_for(route)
    if kind not in KINDS:
        raise ValueError(f"unknown ticket kind {kind!r}; allowed {KINDS}")
    e, rc = rec["evidence"], route.get("recheck")
    ident = json.dumps([rec, route, kind], sort_keys=True, default=str)
    text = " ".join(x for x in (explain.explain(rec), explain.explain_route(rec, route)) if x)
    return {
        "schema_version": 1, "simulated": True,
        "ticket_id": hashlib.sha256(ident.encode()).hexdigest()[:16], "kind": kind,
        "cause": rec["cause"], "probability": rec["probability"], "onset": rec["onset"],
        "n_meters": e["n_meters"], "meters": list(e["meters"]),
        "rule": route["rule"], "handled_by": route["handled_by"], "action": route["action"],
        "explanation": text,
        "provisional": route["handled_by"] == "AUTOMATED" or route.get("urgency") == "provisional" or bool(rc),
        "recheck_due_at": rc["due_at"] if rc else None,
        "human_decision_required": route["handled_by"] != "AUTOMATED",
    }


def write(outdir, rec, route, kind=None):
    """Write the ticket as <outdir>/<ticket_id>.json (same item, same file) and return its path."""
    t = ticket(rec, route, kind)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{t['ticket_id']}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(t, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    os.replace(tmp, path)  # a reader never sees half a ticket
    return path
