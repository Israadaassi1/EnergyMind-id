# Pending ledger rows: SPLIT (F1, protocol 16, development-only)

No row yet. Protocol 16 claims no rate (I3: no untouched grid remains), and the go/no-go run
(`python -m shahid.demo_day`, all nine demo days, then `pytest tests/test_split.py`) has not been run: the
compute hold of 8-9 Dec. Nothing here may be cited until that run is done.

After the run, one row will be proposed here, either:
- GO: "F1 split note on the nine SIMULATED demo days (development-only): feeder_outage 10:00 named feeder 3
  lost power, feeder 2 lost data; confident-and-wrong count 0; cannot-split count n", source the regenerated
  `results/demo/*.json` (`groups[].split`), with the counts read from those files; or
- NO-GO: the negative result, the same counts, source protocol 16 addendum B and finding 17.
