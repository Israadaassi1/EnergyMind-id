"""T42 runtime hook: the decision log's routed entries become outbox tickets while a day is written.

Origin: ORIGINAL. Status: IMPLEMENTED; SIMULATED. Only a sink (runs only when the day has an outbox folder: argument
or env SHAHID_OUTBOX). It changes no record, route, explanation or log entry and never appends to the log; each
ticket carries the hash of its log entry. Tickets are written through shahid.outbox, kind from outbox.kind_for
(integrity_queue, concentrator_ticket for a provisional automated comms case, human_review otherwise). No ticket for
meter-health entries or runtime flags (the sink is not called for them), for a WATCH route (nothing to decide yet:
the escalated re-check gets the ticket), for a re-check that closed or is still pending, or for a route that
withholds the verdict (U- routes: the ticket schema requires a cause, so none is written; patch request). I5: no
ticket kind dispatches a crew or disconnects a customer; every explanation is the logged template text (I6).
"""
from shahid import outbox


def sink(kind, rec, route, text, entry_hash, ctx):
    if route.get("verdict_withheld") or route.get("handled_by") == "WATCH":
        return
    if kind == "recheck" and route.get("state") != "escalated":
        return
    outbox.write_runtime(ctx["outbox"], outbox.runtime_ticket(rec, route, text, entry_hash, kind))


HOOK = {"sink": sink}
