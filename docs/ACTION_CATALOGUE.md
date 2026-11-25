# SHAHID action catalogue: what each verdict class may trigger, and who decides

**Status.** Design document with a plain "implemented or design-only" column. Everything here is about the
SIMULATED prototype; there is no utility deployment. The class list and default authorities come from the
project handbook (the verdict classes and the authority table). Nothing in this file is a measured result.

**Two rules that never change (invariant I5).**

1. The system never dispatches a crew and never disconnects a customer. It annotates data, opens tickets and
   notifies people. Dispatch is always a human decision.
2. An integrity violation (H5) goes to a human investigator only. No automatic action follows it.

A communication-failure verdict that closes a case on its own stays provisional. It is re-checked and, if the
backlog of readings does not arrive within 8 hours, it is escalated to a human.

## 1. The catalogue

Code references are to this repository (`file:line`, checked 25 Nov 2026).

| Class | Meaning | SHAHID may do alone | Needs a human | Reversibility | Impact on customers | Implemented or design-only |
|---|---|---|---|---|---|---|
| H0 | Normal | Nothing | Nothing | Not applicable | None | Design-only. The detector scores only silent groups of meters (`shahid/detect.py:123-154`); there is no "normal" class. |
| H1 | Physical event (outage, sag, overload, PV over-voltage) | Raise an alert with evidence and localise the zone | Approve any crew dispatch | Alert is reversible; a dispatch is not | Customers are served sooner if the outage is real; a false alert wastes a crew visit | Partly. Verdict OUTAGE (`shahid/detect.py:153`) goes to a human by rules R1 and R2 (`configs/escalation.yaml:7-14`). Only outages are detected; sag, overload and PV over-voltage are not. |
| H2 | Planned load shedding | Inform only; no alarm | Nothing | Not applicable | None | Design-only. The prototype has no feed of planned work. |
| H3 | Communication failure | Provisional data-quality flag and a concentrator ticket; explicitly no crew | Review when the rule says so; every case the re-check hands back | Reversible: the flag is a label and the re-check can reopen the case | Low: no visit is sent | Partly. Verdict COMMS_FAILURE (`shahid/detect.py:151`), rules R3 (automatic, provisional, `configs/escalation.yaml:21-25`) and R4 (human, `:26-29`). The 8-hour re-check is written as rule text and a field (`recheck_after_intervals`); the console shows it as pending (`ui/state.py:84-87`), but executing it is **in progress (T01)**. |
| H4 | Meter fault (drift, bias, stuck, offline) | Reduce trust in the meter and open a maintenance ticket | Replace or reconfigure the meter | Trust reduction is reversible; a replacement is not | Low: billing data may be flagged | Design-only. Single-meter faults are not detected by the prototype (P2C-06). |
| H5 | Integrity violation (tampering, falsified data) | Nothing. It may only place the case in a human queue | The whole investigation and any action | Not applicable: no automatic action exists | High if wrongly accused, so the AI takes no step against a customer | Design-only as a class: nothing detects it. Protection is by default: any case not matched by R1-R4 reaches the human default rule (`configs/escalation.yaml:34-36`). The explicit H5 text is proposed in `docs/process/ledger_pending/T08.md`. |
| H6 | Compound (physical event plus data fault) | Treat the event on the H1 path and isolate the faulty meter on the H4 path | Same as H1 and H4 | As H1 and H4 | As H1 and H4 | Design-only at runtime. A feeder split exists only in study code. The "neither cause fits" guard that sends such cases to a human is **in progress (T01)**. |
| HU | Uncertain | Abstain, state the reason, ask for more data | Review the case with its evidence | Fully reversible | None until a human acts | Partly. Verdict UNCERTAIN with a reason (`shahid/detect.py:127`, `:138`, `:154`) goes to a human by rule R5 (`configs/escalation.yaml:30-33`). "Request more data" is not an action yet: the re-check on late readings is **in progress (T01)**. |

## 2. Shipped verdicts and rules mapped to the classes

| Shipped verdict | Class | Rule | Who handles it |
|---|---|---|---|
| OUTAGE, 20 or more silent meters | H1 | R1 large outage | Human |
| OUTAGE, probability at least 0.95 | H1 | R2 confident outage | Human |
| COMMS_FAILURE, probability at least 0.95, at most 40 meters | H3 | R3 provisional | Automated (annotation and ticket only), then re-check |
| COMMS_FAILURE, any other case | H3 | R4 | Human |
| UNCERTAIN | HU | R5 | Human |
| Anything else | none | default | Human |

## 3. What the prototype does not detect at all

H0 (normal state), H2 (planned load shedding), H4 (meter faults), H5 (tampering) and H6 (compound events) have
no detector. H1 is limited to outages. Sag, overload and PV over-voltage are not detected. The shipped
decision is only "power lost or data lost" for groups of silent meters.

## 4. Work in progress (T01), not yet implemented

- The 8-hour re-check that reopens a provisional communication verdict.
- The "neither cause fits" guard: a group where both hypotheses fail goes to a human.
- The feeder gate: whole-feeder silence is escalated and not closed automatically.

These three items appear in this table as "in progress (T01)" and are updated in wave 3 once T01 is merged.

## 5. Authority in one sentence

SHAHID annotates, tickets and notifies; a person dispatches, disconnects, investigates and decides.
