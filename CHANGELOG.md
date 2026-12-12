# Changes since Phase 1

Phase 1 (the proposal) is frozen: [SHAHID_Phase1_Proposal.pdf](SHAHID_Phase1_Proposal.pdf) and `proposal/` are
unchanged. Every result is SIMULATED on public SimBench networks; there is no utility data. Each number that differs
from the Phase 1 paper is in the report's section "Changes since Phase 1", with its reason. This page lists what was
built, what was tested and failed, and what was withdrawn.

## Built in Phase 2

- **Escalation policy v1.2** ([docs/policy_v1_2.md](docs/policy_v1_2.md), `shahid/policy.py`,
  [configs/escalation.yaml](configs/escalation.yaml)). The frozen verdict is routed, never changed. Evidence that
  fits neither cause goes to a person; one- and two-meter silences are watched before anyone is alerted; a
  provisional communication-failure verdict is re-checked from the silence onset and goes to a person if the
  stored readings do not arrive. No route dispatches a crew or acts on a customer.
- **Operator console** ([ui/README.md](ui/README.md)): replayed simulated days
  ([configs/demo_scenarios.yaml](configs/demo_scenarios.yaml), `results/demo/`), the operator queues, the
  meter-health lane, the Collective and Trust views, and live injection of a simulated event (only events the frozen
  detector can decide).
- **Run on your own files** (`python -m shahid.run`, [docs/INTEGRATION.md](docs/INTEGRATION.md)): the frozen pipeline on
  a utility's own Parquet or CSV files, one day at a time, behind the integration guard that the input contract
  required (LIMITATIONS item 36): unknown meters and timestamps are dropped and reported, and a mapping error stops
  the run before anything is scored. It calls the existing pipeline and changes no method code; `tests/test_run.py`
  shows the same verdicts as the frozen detector on the committed dataset. SIMULATED data only.
- **Research paper** ([submission/Research_Paper.pdf](submission/Research_Paper.pdf), source `docs/paper/`): the method, every
  frozen evaluation and the robust balance (protocol 17, `scripts/paper_robust_balance.py`, `results/paper/`), a
  post-hoc study on four networks, not in the console. Its numbers trace to ledger rows PAPER-01 to PAPER-12.
- **Web demo** ([web/shahid_demo.html](web/shahid_demo.html), `shahid/web_demo.py`, `ui/web/`): one offline page with
  no install. It replays the stored days on an animated 3D city map, offers a library of precomputed injected events (power cuts, concentrator
  failures, one-meter data losses) computed by the Live injection pipeline, and re-checks the decision-log hash chain
  in the browser. It computes no new verdict; `tests/test_web_demo.py` checks the page against the stored files.
- **Decision log, format 2** (`shahid/explain.py`): hash-chained entries with a head anchor; every explanation is a
  template filled from the verdict record, with no generated text.
- **Meter-health monitor** (protocol 12, `shahid/p12_meter_health.py`): half under-reporting is caught on
  development data but not in time on a labelled variant of another network; slow drift is not caught (negative results,
  reported).
- **Collective defence** (protocol 13): a test of poisoned shape parameters shared between simulated nodes, and a
  bulletin that three simulated nodes exchange through files (a demonstration, not a measurement).
- **Integration** ([docs/INTEGRATION.md](docs/INTEGRATION.md)): input and output contracts, JSON Schemas in
  `schemas/`, the ticket outbox, and the guard to put before `detect.arrays`.
- **Models** ([models/MANIFEST.yaml](models/MANIFEST.yaml), `models/cards/`): the frozen fitted artefacts with
  hashes, checked by `python -m shahid.models verify`.
- **Reproduction** ([docs/REPRODUCE.md](docs/REPRODUCE.md)): one command per stage, `python -m shahid.reproduce`,
  the quick check `python -m shahid.verify_repro`, the fresh-clone check `scripts/check_quickstart.sh`, and the
  replay check `scripts/verify/scenarios.sh`.
- **Report** (`report/`, IEEE LaTeX), **presentation** (`submission/Presentation.pdf`) and **demo video** (the console short cut, built by
  `video/build.py --cut short`; [video/README.md](video/README.md)).
- **Robust balance** (protocol 17, `scripts/paper_robust_balance.py`, `results/paper/`): a change to the evidence that keeps
  missed outages near 0.01 under simulated theft and wrong customer maps, at the price of more abstention. A study, not
  in the console (P17-01 to P17-04).

## Tested and not adopted, or not met

- **Detector version 2** failed its confirmatory test (missed outages rose), so version 1 stays frozen
  (`results/p2/confirm.json`).
- **The Phase 1 load promise** (human items per transformer-day) is not met under policy v1.2; safety was kept.
- **Neighbour voltage comparison** and **per-meter drift detection** are negative results.
- **A note splitting a mixed silence between its feeder and concentrator blocks** was built and tested once on the
  replay days (development-only, protocol `16_split_note.md`). It never reached a confident split, so by its
  registered rule it was dropped ([docs/LIMITATIONS.md](docs/LIMITATIONS.md) item 38).
- **Not run:** the people study of the explanations (no participants), operator trials, and a retrospective test
  with STEG (no utility data).

## Withdrawn

- **The numbers of the reporting-interval and Tunisia studies**, because their code is lost and they cannot be
  regenerated ([docs/process/LOST_HISTORY.md](docs/process/LOST_HISTORY.md)).
  Their ledger rows stay, marked "NOT REPRODUCIBLE: code lost"; only their findings are reported, in words.

## Integrity

The original git history is lost, so the order of the Phase 1 runs cannot be proven from git. Phase 2 protocols
were committed before their runs, checked from git, except protocols 00 to 08 and 10, whose order cannot be
proven because the history was lost, and protocol 17, which entered git together with its first results. Every number in the judge-facing documents traces to a row of
[docs/CLAIMS_LEDGER.md](docs/CLAIMS_LEDGER.md) or to a reasoned entry in
[docs/number_allowlist.yaml](docs/number_allowlist.yaml).
