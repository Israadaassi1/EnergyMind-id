# Escalation policy v1.2: interface for the console (T02)

Status: DESIGN, registered in `docs/process/protocols/11_policy_v1_2.md`; code in `shahid/policy.py`
(task T01, step 2). Everything it handles is SIMULATED. The detector is frozen version 1; v1.2 only
routes its verdicts. "v1.1" in the claims ledger is CP11's study-code policy, not this one.

## What the console calls

All functions are pure: no file I/O except the two loaders, no labels, no results files, no randomness.
Times are pandas Timestamps (or ISO strings); one interval is `15` minutes. A console that counts in
interval indices converts with `day0 + c * 15 min`.

| Function | Returns |
|---|---|
| `policy.load_config(path="configs/policy_v1_2.yaml", profile="v1_2")` | validated config dict; unknown keys raise `ValueError` |
| `policy.load_table(path="configs/escalation.yaml")` | the v1 table, key-checked (unknown keys raise `ValueError`) |
| `policy.record(row, detector_version)` | `explain.verdict_record(row, ...)` plus `evidence_raw` and `policy_version` |
| `policy.fits_neither(R, M, sd_O, sd_C, k)` | bool: the guard condition, in the u coordinate |
| `policy.route(rec, table, cfg)` | the initial route of one record (fields below) |
| `policy.backlog(readings, meters, onset, now)` | per-meter delivery state built only from readings with `arrival_ts <= now` |
| `policy.recheck(route, backlog, now, cfg)` | state of an open WATCH or R3 case at time `now` |
| `explain.explain_route(rec, route)` | template sentence(s) for the new reasons (G1, W, E1, E2, A1, U) |
| `witness.check(transformer, reporting, gap0, gap_sd, onset, latency, cfg["witness"])` | `{status, reason}` of the transformer meter for one group (addendum F); the caller stores it as `rec["witness"]` |
| `explain.explain_recheck(rec, result)` | template sentence for a re-check outcome |

`explain.verdict_record`, `explain.explain`, `explain.escalate` and the log functions stay as they are.

## Record fields read

| Field | Use |
|---|---|
| `cause` | OUTAGE / COMMS_FAILURE / UNCERTAIN; anything else goes to a person (table default) |
| `probability`, `evidence.n_meters` | v1 table conditions, unchanged |
| `evidence_raw.R`, `.M`, `.sd_O`, `.sd_C` | guard, unrounded. If absent, the rounded `evidence.visible_kwh`, `expected_kwh`, `sd_if_outage_kwh`, `sd_if_comms_kwh` are used and the route says `evidence_precision: "rounded"` |
| `onset`, `decided_at`, `evidence.meters` | re-check clock and the meters it watches |
| `integrity_violation` (optional, bool) | H5: investigation by a person only |
| `witness` (optional, `{status, reason}`) | addendum F: any status other than `ok` routes to a person with no verdict; a record without the key routes as before |

The demo files' groups carry unrounded `leads[decided_lead]` values: pass them as `evidence_raw`.

## Route fields written (stored as the `escalation` field of the log entry)

| Field | Values |
|---|---|
| `rule` | v1 rule id (`R1-...` to `R5-...`, `default`), or `G1-fits-neither`, `W-watch`, `A1-integrity`, `U-witness-unsupported`, `U-upstream` |
| `action`, `handled_by` | text from the tables; `HUMAN`, `AUTOMATED` (provisional) or `WATCH` |
| `urgency` | `immediate`, `deferred` or `provisional` |
| `queue` | `outage`, `uncertain`, `comms`, `integrity` or `provisional`; `planned` only for a runtime-hook route (`configs/runtime_routes.yaml`, handled by a person; none ships in policy v1.2) |
| `reason`, `fits_neither` | e.g. `"evidence fits neither cause"`; `fits_neither` is also set on human routes |
| `v1_rule`, `policy_version`, `profile` | what version 1 would have done; `"v1.2"`; config profile |
| `recheck` | `null`, or `{kind: "watch" or "backlog", onset, due_at, meters}` |
| `verdict_withheld` | `true` on the two U routes only (absent elsewhere): the verdict stays in the record, the operator's text gives no cause, confidence or balance figure |

No OUTAGE verdict is ever closed without a person unless every silent meter delivered positive evidence
of power: a gated OUTAGE (fewer than three meters, profile `v1_2`) is a `WATCH` with `kind:
"watch_outage"`; every other OUTAGE goes to a person at once. No route dispatches a crew or contacts a
customer; H5, unknown causes and incomplete records always go to a person.

## Witness check (protocol 11 addendum F, T27; development-only)

`shahid/witness.py` checks the transformer series of one group before its evidence is used: `silent_with_meters`
(it stopped at the group's own onset), `missing` (a missing reading in the window, or no gap baseline), `frozen`
(the same reading for `witness.frozen_intervals` intervals while its meters moved by more than `k` times the
frozen `gap_sd`), `implausible` (the gap baseline, taken over fully reported intervals, is below `-k` times
`gap_sd`: the witness reads less than all of its customers together), else `ok`. The on-time gap is not tested:
silent or late meters that export make a healthy witness read below its reporting meters. A transformer meter
that reads high passes. Applied right after A1:

| Rule | Condition | Handled by | Urgency | Queue | Action |
|---|---|---|---|---|---|
| `U-witness-unsupported` | `witness.status` is not `ok` and not `silent_with_meters` (an unknown status counts) | HUMAN | immediate | uncertain | "The transformer meter cannot serve as a witness ({reason}); no verdict is given; a person decides with the meter data." |
| `U-upstream` | `witness.status` is `silent_with_meters` | HUMAN | immediate | outage | "The transformer meter and its customers went silent together: a possible upstream or transformer event; one item for the operator, who decides on any dispatch." |

No stored record carries a `witness` field, so every stored route and every P11 number is unchanged. The console
replay does not call the check yet (T29 wires it).

## Driving the re-check from the replay clock

1. When an item is decided, call `route`. If `recheck` is null the item is final.
2. A `backlog` re-check (R3) is due at `onset + 32` intervals, counted from the silence onset, not from the
   decision. A `watch` (fewer than three meters) is due at `decided_at + 4` intervals.
3. On every clock tick `now` while the case is open: `b = policy.backlog(readings, route["recheck"]["meters"],
   onset, now)`, then `r = policy.recheck(route, b, now, cfg)`. `r["state"]` is `pending`, `closed` or
   `escalated`. Show `due_at - now` as the countdown.
4. `escalated` happens at once if delivered backlogs show no power (E2; under `v1_2m` at least half of the
   tested meters), otherwise at `due_at` when half
   or fewer of the meters have delivered their onset-interval reading (E1, W). `closed` happens as soon as
   more than half have delivered, but (addendum E, protocol 11) not while a meter whose late readings so far
   are all near zero has fewer than 2 of them: it waits until that meter has 2 (E2 can then judge it) or
   delivers a reading with power, and goes to a person at `due_at` if that never happens. A reading with unknown
   energy is not near zero; the console's replays store the delivered energy (T26), so every delivered reading counts with its value. A `watch_outage` is decided only at its `due_at`: it closes if every
   meter's onset-interval reading arrived with an energy clearly above zero (more than `0.005` kWh in
   absolute value), otherwise it goes to a person at once as a possible outage (earlier if E2 fires).
   Append the outcome as a new log entry (append-only); never edit the first entry.
   E2 never fires on a real outage in the evaluation data (the simulator emits no power-fail status and
   outage meters upload nothing), but it does fire on genuine communication failures when one silent
   meter's backlog is near zero (a low-consumption customer at night); those cases go to a person.
   Protocol 11 addendum C records this correction; the rule is not changed.
5. Pending provisional items are not human work: show them in their own lane with the countdown. An
   escalated item enters the alarm lane as a possible outage.
6. In the demo files, `arrival[t][m]` is the arrival interval within the day, `-1` for never; a reading
   for interval `t` of meter `m` exists at clock `c` when `0 <= arrival[t][m] <= c`. A case due after the
   end of the replayed day stays pending and is shown so.

## Known version 1 behaviours (documented, not fixed; detector v1 is frozen)

- The minimum expected-energy gate is off for the shipped method (`min_expected_kwh: 0.0` in
  `results/detector_params.json`; `shahid/detect.py`, `score`).
- A silent meter's own late readings that arrive before the decision enter the known sum, while the
  expected energy still counts the whole group: the residual is pulled towards the outage side.
- A meter with no same-slot history in the window is counted as `0` kWh expected with zero variance
  (`detect.evidence`; the "Mean of empty slice" warnings).
- The F30 tails: with unequal spreads the Student-t log likelihood ratio tends to a positive constant in
  both tails, so a residual far beyond the outage side becomes a confident communication verdict. The
  property "P(comms) does not decrease as R rises up to M" fails for v1 and is kept in the tests as a
  strict expected failure; the routed v1.2 outcome must satisfy it.
- Every decided verdict has probability at least `0.97` (band `0.03`), so the `min_probability: 0.95`
  conditions of R2 and R3 can never be false; the probability is also rounded before that comparison.
- `configs/escalation.yaml` R3 promises an automatic re-check; before v1.2 no product code ran it, and the
  console timer counted from the decision.

## Profiles (for tests and side-by-side reports)

| Profile | Gate | OUTAGE gated | Re-check | Guard |
|---|---|---|---|---|
| `v1` | off | no | none (R3 closes) | off |
| `cp11_v1_1` | closes on resume | yes, like the others | decision `+ 4` intervals, every non-gated COMMS | off |
| `v1_2` (primary) | escalates | yes, closes only on evidence of power from every meter | onset `+ 32` intervals, R3 only | on |
| `v1_2_strict` | escalates | no | onset `+ 32` intervals, R3 only | on |
| `v1_2m` (console) | as `v1_2` | as `v1_2` | as `v1_2`; E2 needs at least half of the tested meters | on |

The console uses `v1_2m` (the default of `load_config()`), labelled as defined after stage B showed E2
escalating genuine communication failures (protocol 11 addendum D); the stage C variants are its first
check. E2 under `v1_2m` escalates only when at least half of the silent meters whose backlog can be tested
show no power (a tie goes to a person); for one or two meters it is the same as `v1_2`. `v1_2` stays the
registered primary for reporting; `v1_2_strict` is the price comparison (small outages reach a person
without the watch delay). `v1` and `cp11_v1_1` exist so that tests can show the code reproduces version 1
and the study code (CP11, CP12) exactly. Curve profiles (re-check horizon, watch length) are reported,
never selected.

**Stage C outcome for `v1_2m` (partly new: scenario-1 variants of urban6 and rural2; SIMULATED;
`results/p11/policy_eval.json`, ledger rows P11-19 to P11-25).** On its first independent check `v1_2m`
closed no real outage automatically and left no outage meter inside a closed group on any of the six
variant families. Its feeder-event false outage rate was `0.0057` (urban6 variant) and `0.0143` (rural2
variant), against `0.0886` and `0.44` for `v1_2` (values after protocol 11 addendum E, development-only).
Its operator load on the variant fault-free years was
`4.9413` and `5.0806` human items per transformer-day, equal to `v1_2` and above the Phase 1 promise of
`1.93`. A misrouted outage still waits for the full re-check (`8` hours), and 1-2-meter outages reach a
person after a median of `2.5` hours.
