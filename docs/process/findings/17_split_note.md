# Finding 17 — The split note never reached a confident split (protocol 16, development-only, SIMULATED)

Protocol 16 with addenda A and B. Source: one run at commit `2df1f8a` on the nine demo days of
`configs/demo_scenarios.yaml`; the regenerated replays were not committed (NO-GO), so the numbers below are in
addendum B and nowhere else. No ledger row: nothing here is reported as a result in the report or the pitch.

## What was tried
For a silent group whose meters span 2 to 4 feeder-and-concentrator blocks, every assignment of blocks to "lost
power" or "lost data" was scored with the frozen detector's own terms (`shahid/split.py` at `2df1f8a`), and the
note was confident only if the best assignment beat the next by the abstention band and fitted the balance.

## What happened
- The one case the feature was built for, the `feeder_outage` 10:00 group, ranked the true split first (feeder 3
  lost power, feeder 2 lost data) but not clearly enough: it beat the next assignment with 0.9467, below the 0.97
  the band requires. Its note therefore says the split cannot be made.
- None of the 12 groups with 2 to 4 blocks on the nine days was split confidently, so none was split wrongly.
- With the field, every other value of the replays, logs and evaluation files stayed identical.

## Reading
The second-ranked assignment of that group (both blocks lost data) also fits the balance, and the log-odds gap
between the two is too small for the registered confidence. Why the gap is that small was not studied further.
The rule was registered before the run and is not revised after it (I3). The feature is dropped;
the operator still sees the frozen verdict, its route and the evidence, and decides (D12).
