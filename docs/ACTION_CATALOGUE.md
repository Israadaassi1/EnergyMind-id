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
| H1 | Physical event (outage, sag, overload, PV over-voltage) | Raise an alert with evidence and localise the zone | Approve any crew dispatch | Alert is reversible; a dispatch is not | Customers are served sooner if the outage is real; a false alert wastes a crew visit | Partly. Verdict OUTAGE (`shahid/detect.py:153`) goes to a human by rules R1 and R2 (`configs/escalation.yaml:14-21`). Only outages are detected; sag, overload and PV over-voltage are not. |
| H2 | Planned load shedding | Inform only; no alarm | Nothing | Not applicable | None | Partly built: transformer and meters silent together give one item for the operator (rule U-upstream, `shahid/policy.py`, protocol 11 addendum F), not one item per meter group; without an announcement a planned cut is not told apart from a fault. Development-only; shown in the console (Upstream item), demonstrated on the constructed all-paths day, never measured. Built (T43, development-only, never measured): an announced planned-work entry (runtime key `planned_work`: meters, from_interval, to_interval, source) routes a silent group whose meters are all announced and whose onset lies in the window (both ends included) to rule P-planned-work (`configs/runtime_routes.yaml`; inform only, handled by a person, no crew), never a communication-failure verdict (it keeps its re-check and escalation, I5) and never in place of the integrity, fits-neither or no-verdict routes or the communication re-check; a group only partly announced or outside the window keeps its route (`shahid/hooks/t43_consistency.py`, `tests/test_t43_consistency.py`). The announcement is a runtime config entry, not a real feed. |
| H3 | Communication failure | Provisional data-quality flag and a concentrator ticket; explicitly no crew | Review when the rule says so; every case the re-check hands back | Reversible: the flag is a label and the re-check can reopen the case | Low: no visit is sent | Partly. Verdict COMMS_FAILURE (`shahid/detect.py:151`), rules R3 (automatic, provisional, `configs/escalation.yaml:28-32`) and R4 (human, `:33-36`). The 8-hour re-check is executed by policy v1.2 (`shahid/policy.py`, `recheck`), counted from the silence onset; the replay console runs it on its clock (`ui/state.py`, profile v1_2m, development-only), and its item card names the rule's action and the ticket kind, `concentrator_ticket`, which no committed replay writes (`ui/state.py`, `action_line`). A tie or too few delivered onset readings hands the case to a person. Not run with real operators (SIMULATED). |
| H4 | Meter fault (drift, bias, stuck, offline) | Reduce trust in the meter and open a maintenance ticket | Replace or reconfigure the meter | Trust reduction is reversible; a replacement is not | Low: billing data may be flagged | Partly built: produced by the weekly review in the replay (rules R2 frozen and, for the meter's own history, R1; T28: `shahid/demo_day.py`, the console lane "Meter health"), the rest in study code. Under-reporting of about half is detected by the weekly meter-health monitor of protocol 12 (`shahid/p12_meter_health.py`, `configs/p12_monitor.yaml`): high readings (M_HIGH) and frozen registers lead to "lower trust and open a maintenance ticket"; a person decides any visit or replacement. Negative results stay: drift of 2% per week is not detected (H12b, P12-03, P12-05) and the half under-reporting result did not hold within 14 days on the variant (P12-05). The console shows the review's template text and "maintenance ticket proposed"; nothing is written to the outbox. M1 and M2 are not in the console (the 15-day demo world is shorter than their training weeks). The per-meter regression of P2C-06 also detects little. |
| H5 | Integrity violation (tampering, falsified data) | Nothing. It may only place the case in a human queue | The whole investigation and any action | Not applicable: no automatic action exists | High if wrongly accused, so the AI takes no step against a customer | Partly built: produced by the weekly review in the replay. Policy v1.2 routes any record flagged as an integrity violation to a person only (rule A1-integrity, `shahid/policy.py`, `configs/policy_v1_2.yaml`). The protocol 12 monitor routes a replayed-day pattern (R1_REPLAY) to H5 and low readings (M_LOW) to "H4 or H5", both to a human with no automatic action (`configs/p12_monitor.yaml`; P12-02). Energy data cannot tell a meter fault from tampering, so nothing is decided automatically. Any other unmatched case reaches the human default rule (`configs/escalation.yaml:41-43`). In the replay, a meter with a replay finding (R1_REPLAY) marks every silent group that contains it (integrity flag, rule A1-integrity); low readings (M_LOW) need M1 or M2 and are not produced there. The replay rule found 0.547 of replayed days in development (P12-02). |
| H6 | Compound (physical event plus data fault) | Treat the event on the H1 path and isolate the faulty meter on the H4 path | Same as H1 and H4 | As H1 and H4 | As H1 and H4 | Partly. The "neither cause fits" guard of policy v1.2 sends a case where both hypotheses fail to a person (rule G1-fits-neither, `shahid/policy.py`), and the feeder split (P2C-02) exists in study code. A faulty witness is caught before its evidence is used: a missing, frozen or implausibly low transformer meter gives "unsupported" and goes to a person with no verdict (rule U-witness-unsupported, `shahid/witness.py`, protocol 11 addendum F; development-only, no measured detection rate, shown in the console as Unsupported (all-paths day); a transformer meter that reads high passes). The meter-fault half runs through the H4 monitor above (rules R1 and R2 only in the console replay). |
| HU | Uncertain | Abstain, state the reason, ask for more data | Review the case with its evidence | Fully reversible | None until a human acts | Partly. Verdict UNCERTAIN with a reason (`shahid/detect.py:127`, `:138`, `:154`) goes to a human by rule R5 (`configs/escalation.yaml:37-40`). The re-check on late readings is executed by policy v1.2 for open cases (`shahid/policy.py`, `recheck`); "request more data" is shown to the operator as text, not sent anywhere. |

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

H0 (normal state) has no detector, and H2 (planned load shedding) the U-upstream item, which cannot tell a planned cut from a fault, and an announced planned-work entry that routes to inform only (T43). H4 and H5 are covered by the meter-health monitor (protocol 12): its replay and frozen rules run in the console replay (T28), its drift rules M1 and M2 in study code and, at replay time, as a flag only (T44), and H6 only by the "neither cause fits" guard. H1 is limited to outages. Sag, overload and PV over-voltage are not detected. The shipped
decision is only "power lost or data lost" for groups of silent meters.

## 4. Added by policy v1.2 (T01, merged)

- The 8-hour re-check that reopens a provisional communication verdict, counted from the silence onset.
- The "neither cause fits" guard: a group where both hypotheses fail goes to a human.
- The witness check (addendum F, T27): a missing, frozen or implausible transformer meter gives "unsupported" with no verdict, and a transformer silent together with its meters gives one upstream item; both go to a human. Development-only.
- The small-group gate (meter count, not feeder): a one- or two-meter silence is watched for an hour and then goes to a person if its onset reading does not arrive; no real outage is closed without a person (P11-01). A runtime-hook route (T43 planned work) may replace that watch for a group that is not a communication verdict, sending it to a person at once; a communication verdict keeps its watch or re-check.

Code: `shahid/policy.py`; details in `docs/policy_v1_2.md`. The console runs profile v1_2m, which is development-only (`ui/state.py`, `POLICY_PROFILE`). All SIMULATED; none validated with operators.

## 5. Authority in one sentence

SHAHID annotates, tickets and notifies; a person dispatches, disconnects, investigates and decides.
