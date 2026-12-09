# Protocol 16 — F1 SPLIT: which blocks of a mixed silent group lost power (development-only, SIMULATED)

Registered 8 Dec 2026, Phase 3 of the final window, task SPLIT (PLAN.md section 4, decisions D8 and D12),
before any code for it exists and before any run of it on a scenario. Frame: protocol 00. Related:
protocol 03 and finding 11 (P5, splitting candidate groups by feeder before scoring).

## Status: development-only
No untouched grid remains (CLAUDE.md I3: rural2 and semiurb4 were spent by P2C-01). This protocol claims
no rate and no frequency. It runs only on the nine SIMULATED demo days of `configs/demo_scenarios.yaml`
(development grid 1-LV-semiurb5--0-sw, one seed). Two of those days motivated the feature and were known
when this rule was written: `feeder_outage` (the 10:00 group of 38 meters, verdict COMMS_FAILURE, route
G1-fits-neither, `results/demo/feeder_outage.json`) and `both_at_once` (the 11:00 group of 52 meters). The
rule below is fixed here, before any split of any scenario has been computed, and is not changed after.

## What it adds, and what it does not change
A note for the operator: for a silent group whose meters span 2 to 4 blocks, which blocks most likely lost
power and which only lost data. It is a field `split` of every replay group (`shahid/demo_day.py`) and one
template line (`shahid/explain.explain_split`) shown on the console's detail card. It is not a verdict and
not a route (D12): the verdict, the posterior, the route, the explanation chained into the decision log and
the log itself are unchanged. `shahid/detect.py`, `shahid/policy.py`, `configs/` and
`results/detector_params.json` are not edited. A person decides (I5).

How it differs from protocol 03 (P5): P5 scores each feeder subset as its own group, each with its own
residual; here the group's single residual R is kept, and every joint assignment of the blocks is scored
against it. Nothing is re-grouped and no subset gets a verdict.

## Method (module `shahid/split.py`; version 1 untouched)
Inputs: the observed arrays (`detect.arrays`) and the context tables only (zones, concentrators), the
same inputs the detector reads. Parameters: the replay's own `p` (`demo_day.frozen_params()` over
`detect.DEFAULTS`), so the band is `thresholds.bayes.abstain_band` of `results/detector_params.json` (0.03)
and `min_expected_kwh` is that of `thresholds.bayes`.

1. **Blocks.** Feeder of a meter: the maximal context zone that contains it (a zone not inside another
   zone; the line-section partition of protocol 03), numbered in zone order; -1 if it is in none. Block:
   a distinct (feeder, concentrator) pair among the group's meters. Applicable to groups with 2 to 4
   blocks; any other group gets `status: not_applicable` with its block count.
2. **Decision time.** The group's decided lead (the lead at which the detector's verdict was taken; L_max
   for an abstention). Reason: the frozen window keeps membership fixed at onset, so a silent meter whose
   later readings arrive is subtracted in R and still counted in M at later leads; the verdict's own lead
   is the evidence the operator is shown.
3. **Evidence.** From the group's evidence at that lead: R and sd_O. For an assignment, S is the set of
   blocks assumed to have lost only data (the rest lost power):
   - S empty: location 0, scale sd_O (the detector's OUTAGE hypothesis);
   - S all blocks: location M, scale sd_C of the group's own evidence (the detector's COMMS hypothesis);
   - otherwise: `detect.evidence` on the union of S at the same decision time; from it only M_S and the
     group spread s_S, with s_S squared = sd_C squared minus sd_O squared of that call (floored at 0); its R
     and sd_O are not used, because the blocks outside S enter that call as other missing meters. Location
     M_S, scale sqrt(sd_O squared + s_S squared), with sd_O from the group's evidence.
4. **Score.** The detector's Student-t likelihood (`t_df`) and its prior, one prior per block: log-odds of S
   against S empty, lambda(S) = [logpdf_t(R; M_S, scale_S) - logpdf_t(R; 0, sd_O)] + |S| logit(prior_comms).
   Score of S: 1 / sum over S' of exp(clip(lambda(S') - lambda(S), -50, 50)). With one block the two
   assignments are exactly `detect.score`'s two hypotheses, and the score of "lost data" is exactly its
   posterior (a test, `tests/test_split.py`, with `==` on synthetic values and on every stored lead of the
   nine committed replays).
5. **Rule (registered).** Best assignment: the highest lambda; next: the second highest. The note is
   confident (`status: split`) only if both hold:
   - (a) the best beats the next by the detector's band: 1 / (1 + exp(clip(lambda(next) - lambda(best),
     -50, 50))) >= 1 - abstain_band (PLAN.md wording; with one block this is the detector's own rule);
   - (b) the best assignment fits the balance: |R - location| <= k scale, with k the balance guard's
     multiplier `guard.k` of `configs/policy_v1_2.yaml` (read, not re-chosen). Reason: in the tails the
     Student-t comparison turns back (F30); a confident split whose own assignment fits neither cause would
     contradict the G1 route and the card's refusal to give a counterfactual there.
   Otherwise `status: cannot_split`, with the reason. Non-finite evidence (a faulty transformer meter), or
   |M| below `min_expected_kwh` (the detector's guard), also gives `cannot_split`.
   Also stored, not used for the rule: the score of the best over all assignments.
6. **Output.** For every group: `status`, `n_blocks`; when applicable also the lead, the band, k, the blocks
   (feeder, feeder line, concentrator, meter count, meters) and every assignment (blocks of S, location,
   scale, lambda, score, fit), best first. The template line is filled from this field only (I6).

## What is measured (development, the nine demo days; evaluation side only)
For every group with 2 to 4 blocks: the status, the best and next assignments and their scores. Truth per
block is read only in `tests/test_split.py`, never in `shahid/split.py`: a meter lost power at the group's
onset if an outage event of the day's scenario in `configs/demo_scenarios.yaml` covers that interval and
the meter is in the event's zone (feeder k: the meters of the replay's feeder k; line l: zone l of the
replay's context); a block lost power if more than half of its meters did (a mixed block is reported as
mixed). This reading is cross-checked against the label-derived files: every labelled outage episode in
`results/demo/<day>_eval.json` must have the same start and meter count, and every evaluated group's
majority truth must equal its `group_truth` there. The groups with 2 to 4 blocks in the committed replays
(before this feature): the 07:45 two-meter group on six days, `all_paths` 07:45, 10:00 and 18:00,
`both_at_once` 11:00, `midday_pv` 13:00 and `feeder_outage` 10:00. Reported as counts: confident and right,
confident and wrong, cannot split. Counts only: nine days on one grid say nothing about a rate.

## Go or no-go (applied by the worker after the one run, not revised)
- **GO** if both hold: (1) the `feeder_outage` 10:00 group gets `status: split` with the feeder-3 block
  lost power and the feeder-2 block lost data; (2) no group with 2 to 4 blocks on any of the nine demo days
  gets `status: split` with an assignment that differs from the per-block truth for any block.
- **NO-GO** otherwise. The feature is dropped: no regenerated replay is committed (the run is restored with
  `git checkout -- results/demo`), the console line and the replay field are not merged, and the negative
  result is recorded in an addendum to this protocol, a PROGRESS.md entry and finding 17.
- `both_at_once` may honestly end in `cannot_split`; that is not a failure.

## The run
One run: `python -m shahid.demo_day` (all nine days) at the commit that adds the field, then
`pytest tests/test_split.py` (equivalence, the go/no-go and the cross-checks). On GO the regenerated replays
and logs go in their own commit; the diff is stated in PROGRESS.md: one new key `split` per group, and the
commit-carrying `detector_version` fields; every other value identical (checked by comparing with the
previous commit's files with those keys removed).

## Addendum A (9 Dec 2026, before any run of the split on a scenario; the rule is unchanged)
Implementation changes ordered by the orchestrator, recorded here because the text above names them:
- **Template location.** The template line is `shahid/split.py` `explain(note)`, a fixed template filled from
  the note only (I6). `shahid/explain.py` is not edited (its importers' certified results stay current,
  invariant 4). `shahid.split.note` stores the filled sentence in the field as `text` (`""` when the note does
  not apply), so the field is the one new key per replay group.
- **Console line cut** (PLAN.md section 7, first cut item: the schedule lost more than four hours). `ui/` is not
  changed. F1 ships as the replay field, the module, its template and `tests/test_split.py`.
- **Truth cross-check.** `all_paths` has no `results/demo/all_paths_eval.json` (the constructed route tour has no
  evaluation file). Its three groups are judged from the event reading alone, without the label-file
  cross-check; the other eight days are cross-checked as registered.

## Addendum B (9 Dec 2026, after the one run): NO-GO, the feature is dropped
The run of section "The run" was made once, at `2df1f8a`, by the orchestrator: `python -m shahid.demo_day` (all
nine days), `python -m shahid.demo_eval` (the eight days with an evaluation file), then `pytest
tests/test_split.py`. Apart from the new `split` key, every regenerated replay, log, anchor and evaluation file
equals the committed one by value (stamps and the commit-carrying `detector_version` ignored), so the field
changed nothing else.
- **Condition 1 fails.** The `feeder_outage` 10:00 group (38 meters; two blocks: feeder 2 with one meter, feeder 3
  with 37) gets `status: cannot_split`, reason "no assignment clearly best". Its best assignment is the true one
  (feeder 3 lost power, feeder 2 lost data), score 0.9355, but it beats the next assignment with 0.9467, below the
  1 - band = 0.97 the rule registers.
- **Condition 2 holds.** No group on the nine days gets `status: split`, so none is split confidently and wrongly.
- **Counts** (the registered measure; nine days on one grid, no rate): of the 12 groups with 2 to 4 blocks (the
  07:45 two-meter group on six days, `all_paths` 07:45, 10:00 and 18:00, `both_at_once` 11:00, `midday_pv` 13:00,
  `feeder_outage` 10:00), confident and right 0, confident and wrong 0, cannot split 12, all for "no assignment
  clearly best".
- **Applied as registered:** NO-GO. The regenerated replays are restored (`git checkout -- results/demo`), the
  replay field and the module are not merged (`shahid/demo_day.py` and `tests/test_no_leak.py` back to `phase2`,
  `shahid/split.py` and `tests/test_split.py` removed in the branch's last commit; the code that produced this
  result stays in the history at `2df1f8a`), and the rule is not revised. Finding 17 records the result.
