# T04 restamp: comparison with 9c990cf (review record)

Task T04, decision D3. The restamp (`python -m shahid.restamp run`, 59 steps, rc 0, `finalize` restored the five
pinned model files) was run at 9c990cf and compared with `python -m shahid.restamp compare --base 9c990cf`.
Everything is SIMULATED. The comparison ignores stamps and wall-clock fields and reads parquet by value.

## Compare log (verbatim)

```
compared 298 files against 9c990cf; 24 differences (images, text and the not-regenerable files are not compared)
  DIFF checker_limits.json - value differs
  DIFF cp4_expected_load.json - value differs
  DIFF demo/both_at_once.json - value differs
  DIFF demo/calm.json - value differs
  DIFF demo/concentrator_comms.json - value differs
  DIFF demo/feeder_outage.json - value differs
  DIFF demo/feeder_outage_morning.json - value differs
  DIFF demo/midday_pv.json - value differs
  DIFF demo/showcase.json - value differs
  DIFF demo/small_group.json - value differs
  DIFF p3/p3_dev.json - value differs
  DIFF studies/classifier_comparison/features/cp5__days.parquet - new file
  DIFF studies/classifier_comparison/features/cp5__episodes.parquet - new file
  DIFF studies/classifier_comparison/features/cp7_heldout_urban6__days.parquet - new file
  DIFF studies/classifier_comparison/features/cp7_heldout_urban6__episodes.parquet - new file
  DIFF studies/classifier_comparison/features/feeder_semiurb5__days.parquet - new file
  DIFF studies/classifier_comparison/features/feeder_semiurb5__episodes.parquet - new file
  DIFF studies/classifier_comparison/features/feeder_urban6__days.parquet - new file
  DIFF studies/classifier_comparison/features/feeder_urban6__episodes.parquet - new file
  DIFF studies/classifier_comparison/features/ff_semiurb5__days.parquet - new file
  DIFF studies/classifier_comparison/features/ff_urban6__days.parquet - new file
  DIFF studies/classifier_comparison/features/rural3_eps__days.parquet - new file
  DIFF studies/classifier_comparison/features/rural3_eps__episodes.parquet - new file
  DIFF studies/classifier_comparison/features/rural3_ff__days.parquet - new file
```

## Explanation of the 24 differences

- **8 `results/demo/*.json` files** differ only in `record.detector_version`: the stored files say
  `bayes@628d9a1`, the regenerated ones say `bayes@9c990cf` (the version is the commit the run was made at).
  The eight `*_eval.json` files are identical.
- **13 `results/studies/classifier_comparison/features/*.parquet` "new file" entries** are working files of the
  classifier study. They are gitignored and not tracked, so they are not part of the commit.
- **`results/p3/p3_dev.json`**: one leaf (`thresholds.d2`) differs at about 1e-13.
- **`results/cp4_expected_load.json`**: 334 leaves differ at a relative size up to about 1e-8.
  Both are floating-point noise from refitting the machine-learning models; no decision, ranking or reported
  figure changes (invariant I7: the difference is documented, see `docs/REPRODUCE.md`).
- **`results/checker_limits.json`** differs for a real reason: it measures the number checker against the
  current ledger, which grew from 374 to 936 values since Phase 1 (the Phase 1 ledger row CHK-01 cites the old
  shares). It must be rerun on `phase2` at the end, before G3, because later tasks add ledger rows
  (`docs/process/ledger_pending/T04.md`).

Nothing in the comparison is left unexplained.
