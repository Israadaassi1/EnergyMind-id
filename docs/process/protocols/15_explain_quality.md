# Protocol 15: automated explanation-quality measure (T33, SIMULATED, development-only)

Registered 2026-12-01, before any code for it exists and before any of its measures has been computed on any
log. Frame: protocol 00. SIMULATED: every explanation measured here comes from replays of simulated SimBench
days; no utility data, no operator, no participant.

## 0. What this is, and what it is not
The people study (protocol 07b) was cut on 29 Nov 2026: no outside participants could be recruited before the
numbers freeze. **It stays cut. This protocol does not replace it and does not measure what it would have
measured.** Nothing here measures usefulness, understanding, trust or whether an operator would act correctly.
Protocol 15 measures properties of the shipped explanation texts that need no people: whether every number in
them can be traced (faithfulness), which templates the population exercises (coverage), whether decided
verdicts state what would change the call (counterfactual present), whether verdicts withheld from the
operator stay withheld in the text, and two text statistics (a readability proxy and length). Every text that
reports these numbers must say so in those terms.

## 1. Population
- **Logs**: every hash-chained decision log committed at the merge commit the orchestrator names after the
  T29 merge: `results/demo/*_log.jsonl` (the replayed development days of `configs/demo_scenarios.yaml`,
  including the constructed day `all_paths` added by T29) and `results/decision_log_demo.jsonl` (the smoke
  demo of `shahid.explain.demo`). Files are read in sorted path order.
- **Unit**: one log entry with an `explanation` field. Every entry counts once, even when two scenarios
  produce the same text.
- **Entry kinds** (counted separately): `verdict` (an entry with no `kind` key: `record`, `explanation`,
  `escalation`), `recheck` (kind `recheck`, T26), `meter_health` (kind `meter_health`, T28). Any other
  `kind` value is counted under its own name and measured with the generic rule of section 2.1.
- **Withheld verdicts**: a verdict entry whose `escalation` has `verdict_withheld: true` (routes
  `U-witness-unsupported` and `U-upstream`, protocol 11 addendum F, T29).
- **Constructed day**: the log whose file name starts with `all_paths`. It is built to reach routes, so it
  inflates coverage; every summary is reported twice, for **all** logs and for **replays only** (all logs
  except `all_paths*`).
- **Integrity first**: each log is checked with `shahid.explain.verify_log_ex` before it is read; a broken
  chain stops the run with a non-zero exit (the population would not be the committed one). The SHA-256 of
  each input log is written into the result.

## 2. Measures (exact definitions)
Numbers are found with the regular expression of `tests/test_explain.py`, `NUM = -?\d+(?:\.\d+)?`, and
compared as strings, as that test does.

### 2.1 Faithfulness share (pass mark 1, see section 3)
An entry is **faithful** when every `NUM` token of its explanation is in its allowed set; the share is
faithful entries / entries, overall and per kind. Untraced tokens are listed per entry in the result. The
allowed set is fixed per kind, re-implemented in `shahid/p15_explain_quality.py` with `shahid.explain`'s own
helpers, by the same rule as `tests/test_explain.py`
(`test_every_number_in_the_counterfactual_comes_from_the_record_or_params`):
- **verdict**: the tokens of `json.dumps(record) + json.dumps(route)`, where `route` is the stored
  `escalation` of the entry (not a recomputed route); the abstention band edges `str(_num(a, 3))` and
  `str(_num(1 - a, 3))` with `a = explain.detector_p()["abstain_band"]` (frozen
  `results/detector_params.json`); the display bounds `0.999` and `0.001` of `explain.shown_p`; when the
  record has unrounded bayes evidence (`explain._raw` not None): the tokens of `shown_p(explain.strength(rec))`,
  and, when `explain.counterfactual(rec, route)` starts with "What would change the call", `str(_num(abs(x)))`
  of every non-GUARD threshold `x` of `explain.flips(*evidence, k)`, with `k` the guard multiplier of the
  route's own profile (`route["profile"]`, else `explain.DEMO_PROFILE`), as `counterfactual` takes it.
- **recheck**: the tokens of the entry's JSON without its chain fields (`hash`, `prev`, `log_id`, `seq`) and
  without `explanation` (the re-check result `at`, `delivered`, `n`, and the entry's `onset`).
- **meter_health**: the tokens of the entry's JSON without its chain fields and without `explanation`, plus
  the run length of the finding's own rule from `configs/p12_monitor.yaml`, formatted as the template
  formats it: `format(rules.r1.min_run, ".0f")` for rule R1, `format(rules.r2.min_run, ".0f")` for rule R2.
  Stated limit: `health_entry` stores neither `stat` nor `thr`, so an M1 or M2 finding (M_HIGH, M_LOW: a
  statistic and a threshold printed with two decimals) cannot be traced from the log alone and would count as
  unfaithful. The replay produces R1 and R2 findings only (`p12_meter_health.replay_findings`).
- **any other kind**: the tokens of the entry's JSON without chain fields and without `explanation`.
- The chain fields are excluded because a hexadecimal hash contains digit runs that could hide an untraced
  number.

### 2.2 Template coverage (no pass mark)
A coverage item **fires** when at least one entry of the population carries it with a non-empty explanation.
Items, read from the configs at the measured commit (as at 800e68d: 22 route rules, 4 finding kinds, 3 entry
kinds, 29 items):
- **Route rules** (22): the version 1 rule ids of `configs/escalation.yaml` (R1-large-outage,
  R2-confident-outage, R3-confident-comms-provisional, R4-comms-other, R5-uncertain) plus `default`, and the
  16 rule ids of `configs/policy_v1_2.yaml` `rules` (A1-integrity, A2-incomplete, G1-fits-neither, W-watch,
  W-outage-watch, W-closed, W-escalated, W-timeout, W-closed-no-verdict, W-outage-closed, W-outage-escalated,
  E-closed, E1-backlog-missing, E2-backlog-shows-no-power, U-witness-unsupported, U-upstream). A verdict entry
  carries `escalation.rule`; a recheck entry carries its `rule` (the re-check outcomes of
  `explain.explain_recheck` map one to one to rule ids through `policy.OUTCOME_RULE`, so they are counted as
  rules, not twice).
- **Meter-health finding kinds** (4): the template keys of `configs/p12_monitor.yaml` (M_HIGH, R2_FROZEN,
  M_LOW, R1_REPLAY); a meter_health entry carries its `finding`.
- **Entry kinds** (3): verdict, recheck, meter_health.
- Reported: share fired per family and pooled, the names of the items that never fired, and a second share
  over the items a replay can reach from complete records under the demo profile `v1_2m`, fixed now from the
  code: the full list minus `W-timeout` and `W-closed-no-verdict` (CP11 profile `mode: close` only,
  `policy.resolve`), `default` (an unknown cause only; `explain_policy` has no head for it), `A2-incomplete`
  (a record missing its decision time, evidence or fields), and the finding kinds `M_HIGH` and `M_LOW` (the
  replay runs rules R1 and R2 only, `p12_meter_health.replay_findings`): 23 items. A rule id added to the
  configs after this registration is counted, and named in the result as added after registration.
- Coverage is a property of the code and of the chosen days, not of the texts' quality: an item that fired
  has a template that produced text, not a good text.

### 2.3 Counterfactual present (no pass mark)
- **Denominator**: verdict entries whose record cause is OUTAGE or COMMS_FAILURE ("decided") and whose
  escalation does not have `verdict_withheld: true`.
- `explain.counterfactual` emits one of three templates, identified by their verbatim prefixes:
  `CHANGE` = "What would change the call"; `GUARD_TAIL` = "No change of the unexplained energy that would flip
  the call is given"; `NO_FLIP` = "With the same expected energy and spreads, no value of the unexplained
  energy changes this call".
- **Headline**: share of the denominator whose text contains any of the three prefixes. **Brief's literal
  share**, reported beside it: share containing `CHANGE`. Count per template.
- Each decided entry with none of the three is assigned one reason, first match in this order, recomputed
  with `shahid.explain`: no unrounded bayes evidence (`_raw` is None); net export (expected energy below 0);
  no score; recomputed verdict differs from the record; computed but missing from the text
  (`counterfactual(rec, route)` is non-empty, a defect).
- UNCERTAIN, non-withheld verdict entries are reported separately with the same template counts and reasons.
- **Withheld** verdict entries are not in the denominator: no cause, strength or counterfactual may appear
  in their text, so an absent counterfactual there is correct (section 2.4).

### 2.4 Withheld compliance (pass mark 1, see section 3)
Share of withheld verdict entries whose text contains none of these strings: "most likely lost power",
"most likely still have power", "leans towards a communication failure", "cannot tell whether these customers
lost power", "Evidence strength", "Confidence in this cause", "would normally use", "that no reporting meter
accounts for", "If power were lost", and the three counterfactual prefixes of section 2.3. With no withheld
entry the share is reported as not measured (n = 0), never as 1.

### 2.5 Readability: Flesch reading ease, computed in-house (no pass mark)
`FRE = 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)` per entry (Flesch 1948
constants), no new dependency. Tokenisation, fixed now:
- **Sentences**: the text is split after every `.`, `!` or `?` that is followed by whitespace or by the end
  of the text; a dot between digits ("0.23", "v1.2") never ends a sentence. Sentences = segments that contain
  at least one word (minimum 1).
- **Words**: whitespace-separated tokens that contain at least one ASCII letter or digit (a lone "—" is not a
  word). Numbers, times and identifiers ("0.23", "03:15", ">0.999", "m026", "v1.2") are words.
- **Syllables of a word**: keep its ASCII letters, lower-cased. No letter (a number or a time): 1 syllable.
  Otherwise count the maximal runs of the vowels `a e i o u y`; subtract 1 when the letters end in "e", the
  count is above 1, and the ending is not consonant + "le" ("whole" 1, "table" 2, "the" 1); minimum 1. Known
  bias, stated now: past tenses in "-ed" are over-counted ("used" counts 2), and letter-only units ("kWh")
  count 1.
- An entry with no word has no score and is excluded (counted).
- Reported per kind and overall: n, minimum, median, maximum of FRE (median is the middle value, the mean of
  the two middle values for an even n), and the same for words per sentence.
- Readability is a proxy for sentence and word length. It does not measure comprehension, usefulness or
  trust; it was built for English prose, not for texts dense with numbers and units.

### 2.6 Length in words (no pass mark)
Words as in section 2.5; per kind and overall: n, minimum, median, maximum.

## 3. Pass marks, fixed before any number is seen
- **Faithfulness share = 1** (every entry, overall). It is a property the code is built to have (invariant
  I6, `tests/test_explain.py`). An entry below it is a defect: it is reported by name the same day; the rule
  of section 2.1 is not widened and no template is changed to restore the share before it is reported.
- **Withheld compliance = 1** (every withheld entry), from invariant I5 and protocol 11 addendum F.
- **No pass mark** for coverage, counterfactual present, readability or length: they are descriptive. No
  threshold for them is set after seeing a result.

## 4. Data roles
- Development replays (`configs/demo_scenarios.yaml`), the smoke demo and one constructed day (`all_paths`,
  T29). All are development data; nothing here is confirmatory, and no held-out or spent grid is used.
- **No label is read.** The module reads the decision logs, the frozen `results/detector_params.json`, and
  `configs/` (escalation table, policy v1.2, monitor templates); it never opens `*_eval.json`, `truth/` or
  `labels/` (the simulation outcomes of `shahid.demo_eval`).
- No parameter, threshold or template is selected from these results. Any later change of a template is
  development-only and is measured again under an addendum to this protocol.

## 5. What each measure can and cannot show
| Measure | Can show | Cannot show |
|---|---|---|
| Faithfulness share | every number printed traces to the record, the route, the frozen parameters or a stated config constant (a property of the code) | that the numbers are right, that the record is right, or that a reader understands them |
| Template coverage | which route rules, finding kinds and entry kinds produced text in the population (a property of the code and of the chosen days) | text quality; the constructed day reaches routes by design |
| Counterfactual present | how often a decided verdict states what would change the call | whether the counterfactual helps anyone; its thresholds are checked by `tests/test_explain.py`, not here |
| Withheld compliance | that withheld verdicts stay withheld in the text | anything about the operator's decision |
| Readability, length | sentence and word length, a proxy | comprehension, usefulness, trust |

None measures usefulness or trust. The people study (protocol 07b) stays cut.

## 6. Run and result
- Command: `python -m shahid.p15_explain_quality`, run **once** by the orchestrator after the T29 merge, on
  the commit it names. It writes `results/p15/explain_quality.json`, stamped (`shahid.stamp`), labelled
  SIMULATED, deterministic (no randomness; files in sorted order). No run on the committed logs before then;
  tests use synthetic logs only.
- Result layout: input logs with SHA-256 and chain status; for each population (all, replays only), each
  measure overall and per kind; per-entry rows (file, seq, kind, rule, words, sentences, syllables, FRE,
  faithful, untraced tokens).
- Proposed ledger rows P15-01 (faithfulness share), P15-02 (counterfactual present), P15-03 (readability
  median with range) are written only after that run, each citing its key in the result.

## 7. Effort ESTIMATE
Code and tests about 3 worker-hours; the run reads about 250 entries and takes seconds.
