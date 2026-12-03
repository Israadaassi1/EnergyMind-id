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


def ticket(rec, route, kind=None, text=None):
    """The ticket for one verdict record and its route (explain.escalate or policy.route output). text: the
    explanation to carry (default: re-generated from the record)."""
    kind = kind or kind_for(route)
    if kind not in KINDS:
        raise ValueError(f"unknown ticket kind {kind!r}; allowed {KINDS}")
    e, rc = rec["evidence"], route.get("recheck")
    ident = json.dumps([rec, route, kind], sort_keys=True, default=str)
    if text is None:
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


# ---- runtime tickets (T42): written by the runtime-hook sink while a day is written, never by hand ----------------
ENTRY_KINDS = ("verdict", "recheck")


def _plain(o):
    return o.item() if hasattr(o, "item") else str(o)


def runtime_ticket(rec, route, text, entry_hash, entry_kind, kind=None):
    """The ticket of one chained log entry. Same fields as ticket(), but the explanation is the text the log holds
    (so a verdict the route withholds is never explained here), the id hashes the item without the detector version
    tag (so it is the same on every commit) and log_entry_hash ties the file to the entry in the hash-chained log."""
    if entry_kind not in ENTRY_KINDS:
        raise ValueError(f"unknown entry kind {entry_kind!r}; allowed {ENTRY_KINDS}")
    if route.get("verdict_withheld"):
        raise ValueError("a withheld verdict has no cause the ticket schema can carry: no ticket (T42 patch request)")
    t = ticket(rec, route, kind, text)
    stable = {k: v for k, v in rec.items() if k != "detector_version"}
    ident = json.dumps([entry_kind, t["kind"], stable, route], sort_keys=True, default=_plain)
    t.update(ticket_id=hashlib.sha256(ident.encode()).hexdigest()[:16],
             log_entry_hash=entry_hash, entry_kind=entry_kind)
    return json.loads(json.dumps(t, default=_plain))


def write_runtime(outdir, t):
    """Write a runtime ticket as <outdir>/<ticket_id>.json. Same content again: the same bytes, nothing rewritten.
    A file of that name with other content is an error, never overwritten. Returns the path."""
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{t['ticket_id']}.json"
    body = json.dumps(t, indent=2, sort_keys=True) + "\n"
    if path.exists():
        if path.read_bytes().decode("utf8").replace("\r\n", "\n") != body:
            raise FileExistsError(f"{path} exists with other content; clear the outbox or use another folder")
        return path
    tmp = path.with_suffix(".tmp")
    tmp.write_text(body, encoding="utf8", newline="\n")
    os.replace(tmp, path)
    return path
