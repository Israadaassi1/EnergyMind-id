# Integration contract

Status: IMPLEMENTED as files and schemas; SIMULATED. No utility system, network or hardware was involved, and
no outage-management system has read the outbox. Nothing here is a measured result.

## Prerequisites

1. An independent energy meter on the low-voltage side of each MV/LV transformer (whether STEG substations
   have one is not public; [LIMITATIONS.md](LIMITATIONS.md) item 6).
2. Customer meter readings every 15 minutes, each with the time it reached the head-end.
3. A communication path that eventually delivers the backlog of readings of meters that were silent: the
   provisional communication verdict is re-checked against it ([ACTION_CATALOGUE.md](ACTION_CATALOGUE.md)).

## Input contract (what SHAHID reads)

| Schema | Content | Source |
|---|---|---|
| [schemas/reading.schema.json](../schemas/reading.schema.json) | one customer reading: `meter_id`, `interval_start`, `energy_kwh`, `arrival_ts` | `observed/meter_readings.parquet` |
| [schemas/transformer_reading.schema.json](../schemas/transformer_reading.schema.json) | one transformer reading: `interval_start`, `energy_kwh` | `observed/transformer.parquet` |

Static context (meter to concentrator, PV size, zones) is described in [data_contract.md](data_contract.md).
Timestamps are timezone-naive. A reading that never arrived has no row.

## Output contract (what SHAHID writes)

| Schema | Content | Produced by |
|---|---|---|
| [schemas/verdict.schema.json](../schemas/verdict.schema.json) | the verdict record (cause, probability, evidence in kWh) and its route (rule, handled by, urgency, queue, re-check) | `shahid.explain.verdict_record`, `shahid.policy.route` |
| [schemas/ticket.schema.json](../schemas/ticket.schema.json) | one ticket per routed item, with the template explanation | `shahid.outbox.write` |
| [schemas/bulletin.schema.json](../schemas/bulletin.schema.json) | the sharing bulletin between nodes: six-value shape parameters, optional coarse events (from operator decisions, `shahid/signatures.py`), HMAC-SHA256 signature; no meter id, reading or customer field (closed schema; exchanged as files between three simulated nodes, no network transport, see [SHARING_PROTOCOL.md](SHARING_PROTOCOL.md)) | `shahid.bulletin`, `shahid.collective` |

Ticket kinds, as the action catalogue allows them:

| Kind | Written when | Who acts |
|---|---|---|
| `concentrator_ticket` | a confident communication verdict handled automatically; always provisional, with a re-check time | the communications team, no crew |
| `human_review` | every other routed item: outages, uncertain cases, small groups under watch, reviews | an operator |
| `integrity_queue` | a case flagged as an integrity violation (H5) | an investigator only |
| `maintenance_ticket` | meter faults (H4); no detector writes it yet | a meter technician |

## Guard before `detect.arrays`

`detect.arrays` looks every reading's `interval_start` up in the transformer index and every `meter_id` in the
meter list with `get_indexer`. An unknown value gives -1, and the reading is then written into the last row or
the last column (`shahid/detect.py:46-51`) without an error. Simulated input always matches, so no result in
this repository is affected ([LIMITATIONS.md](LIMITATIONS.md) item 36, CR-01). A real head-end feed can contain a
meter that is not in `context/meters.parquet` or a timestamp outside the transformer series. Detector v1 is
frozen, so the integration must add the guard before the call:

1. Reject, or drop and log, every reading whose `meter_id` is not in the meter context.
2. Reject, or drop and log, every reading whose `interval_start` is not in the transformer series.
3. Stop the run if either happens often enough to suggest a mapping error, instead of scoring it.

## How an outage-management system reads the outbox

`shahid.outbox.write(folder, record, route)` writes `<ticket_id>.json` atomically (a temporary file, then a
rename), so a reader never sees a half-written ticket, and the same item always gives the same file name.
A system polls the folder, validates each file against `ticket.schema.json`, creates its own work order
from `kind`, `meters`, `explanation` and `action`, and archives the file. SHAHID opens no connection, so
there is no network client to secure and no acknowledgement to wait for.

At replay time the tickets are written by a runtime hook (`shahid/hooks/t42_outbox.py`) only when an outbox folder is given (`demo_day.write_day(..., outbox=...)` or `SHAHID_OUTBOX`; a folder under `results/` or under the day's own folder is refused). Each routed verdict and each escalated re-check gives one ticket with the logged explanation, the hash of its decision-log entry (`log_entry_hash`) and the entry kind; the id is stable across commits and a ticket is never overwritten. A withheld verdict, a watch and a runtime flag give no ticket (`tests/test_t42_outbox.py`).

## What stays human

SHAHID never dispatches a crew and never disconnects a customer; neither is a ticket kind. Every outage and
every integrity case carries `human_decision_required: true`, and a person decides on any visit. A
communication verdict stays provisional until its re-check; if the backlog does not arrive within 8 hours it
goes to a person ([configs/escalation.yaml](../configs/escalation.yaml)). `tests/test_schemas.py` checks that
stored records, routes and tickets validate and that no ticket breaks these rules.
