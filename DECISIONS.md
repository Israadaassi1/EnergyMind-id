# DECISIONS.md — final window (from 8 Dec 2026)

One entry per decision: the choice, the one alternative rejected, the tradeoff. Dated; entries stay as
written (a later decision supersedes by number). Earlier decisions: D1-D8 in `docs/PHASE2_PLAN.md` and
`docs/process/SESSION_LOG.md`; method records in `docs/process/decisions/`.

## W1 (8 Dec, Phase 0): merge the 8 Dec rule text into CLAUDE.md, keep the project rules
- **Choice:** CLAUDE.md = the 8 Dec text (corrected where the repository differs, see its Reconciliation
  table) followed by the earlier rules that do not contradict it: I1-I8, commands, compute limits, the
  oh-my-claudecode restrictions, worktree naming, gates.
- **Rejected:** replace CLAUDE.md with the 8 Dec text only.
- **Tradeoff:** a longer file, but tests, logs and documents cite I3, I5 and I7 by label, and the compute
  and plugin limits were each learnt from a failure (SESSION_LOG 25-29 Nov).

## W2 (8 Dec, Phase 0): what "current" means for a number (invariant 4) — TEAM LEAD TO CONFIRM
- **Choice:** a number may reach the report or pitch only from a CURRENT results file: (a) regenerated in
  this window from the current code, and committed or found equal by value to the committed file; or
  (b) stamped at a commit after which neither its producing code (the module and the `shahid/` modules it
  imports) nor its config changed. A file that is neither is STALE and listed in GAPS.md; each stale file
  feeding a report or pitch number is regenerated (then (a)) or its number removed. Example: the five
  scenario replays are stamped `a28029b`, `shahid/demo_day.py` changed after it (SEAM, FOLLOWUP, REVIEW2,
  REVIEW3), and their regeneration on 8 Dec equals them by value: current under (a).
- **Rejected:** regenerate every result in this window. The 26-28 Nov restamp spent more than eight hours
  each in `cp5_compare` and `cp6_sweep` (`docs/process/SESSION_LOG.md`); with one heavy job at a time
  that would hold the only compute slot until about the freeze and leave nothing for tests and scenarios.
- **Tradeoff:** relies on a dependency reading of the producer; a change outside `shahid/` that alters a
  result (a package version, the SimBench data) is not caught. `requirements.lock`, `requirements-ui.lock`
  and `requirements.txt` are unchanged since 25 Nov (`a1b707f`) and the regenerated scenario replays
  matched (PROGRESS.md, 8 Dec), which limits that risk.

## W3 (8 Dec, Phase 0): `phase2` is the branch that always runs; `main` is not touched
- **Choice:** invariant 1 names `phase2`; `main` (`240f646`, 14 Nov) stays as it is.
- **Rejected:** merge `phase2` into `main` now so that the text holds as written.
- **Tradeoff:** a reader of `origin` sees the old `main` by default; moving `main` is a push-level decision
  for the team lead (I8), and the judges get the one-commit export, not either branch.

## W4 (8 Dec, Phase 0): a scenario passes when it reproduces its committed replay
- **Choice:** pass = in a scratch clone, `demo_day` and `demo_eval` exit 0, the regenerated replay, log and
  evaluation equal the committed files by value (commit-carrying fields stripped), and the log verifies.
- **Rejected:** pass = a correct verdict.
- **Tradeoff:** the gate does not prove the detector is right; it proves nothing changed. `feeder_outage`
  and `both_at_once` are wrong on purpose (documented failures, I4); a correctness gate would push an agent
  to hide them or to revert an honest change. Correctness stays with the evaluations and the ledger.

## W5 (8 Dec, Phase 0): the gate runs scenarios in a scratch clone, never in place
- **Choice:** regenerate in a clone of the commit under test and compare with the committed files.
- **Rejected:** run `demo_day` in the worktree and read `git diff`.
- **Tradeoff:** a clone costs about a minute and disk; in place, the run rewrites tracked stamped files
  (I7) and a careless `git add` commits them.

## W6 (8 Dec, Phase 0): the four root state files are current; the older ones are history
- **Choice:** GAPS.md, PLAN.md, PROGRESS.md and DECISIONS.md hold the state from 8 Dec;
  `docs/PHASE2_STATUS.md`, `docs/PHASE2_PLAN.md` and `docs/process/SESSION_LOG.md` stay as written.
  `docs/process/verification_log.jsonl` keeps its one JSON line per verifier report.
- **Rejected:** keep writing SESSION_LOG and PHASE2_STATUS alongside.
- **Tradeoff:** a resuming session reads two places for older context; two live logs would drift.

## W7 (8 Dec, Phase 0): governance changes go through a worktree too
- **Choice:** branch `p2/GOV`, documents-only checks, `git merge --no-ff` into `phase2`.
- **Rejected:** commit the governance files directly on `phase2`.
- **Tradeoff:** a few minutes; the direct commit would break invariant 1 in the commit that writes it.
  Only exception, for every task: the orchestrator appends records (PROGRESS.md, verification log) on
  `phase2` after a merge.

## W8 (8 Dec, Phase 0): the team freeze is Thu 10 Dec 14:00; the brief's 12 Dec is buffer
- **Choice:** plan to the team lead's date (feature freeze 10 Dec 14:00 Africa/Tunis, submission that day).
- **Rejected:** plan to the brief's "Phase 2 Final Submission Deadline: 12/12/2026".
- **Tradeoff:** about two days less work time; a late failure still has room before the real deadline.

## W9 (8 Dec 21:50, GO): the team lead approves PLAN.md with D1-D7 as recommended
- **Choice:** D1 clause (c) of invariant 4 ("current by reading the diff") for the 70 files GAPS.md lists so;
  D2 the numbers of the five non-regenerable files (TN-*, CAD-*, TBL-03) leave the report and pitch, the
  findings stay in words; D3 the reproduction records are cited as dated records, plus this window's
  fresh-clone run; D4 freeze Thu 10 Dec 14:00; D5 the console short cut is the demo video; D6 the report and
  deck PDFs are uploaded, not committed, with their sha256 recorded; D7 the team lead uploads the membership
  proof. This supersedes W2 (now with clause (c), written into CLAUDE.md invariant 4) and confirms W8.
- **Rejected:** regenerate all 70 files before the freeze (W2's rejected alternative, about 17 h of compute).
- **Tradeoff:** clause (c) relies on reading diffs. It is held to one spot regeneration
  (`cp8_single_meter.json`, in the value check started 21:11): if that file differs by value, (c) is
  suspended and the team lead is asked; if `p2/confirm.json` (P2C-01) differs, the same.

## W10 (11 Dec, after the freeze): an offline web demo, at the team's request
- **Choice:** one self-contained page, `web/shahid_demo.html`, built by `python -m shahid.web_demo build` from the
  committed replays, logs and a precomputed library of injected events (`ui/web/attacks.json`, each day computed by
  `shahid.live.run`, the console's Live injection pipeline). It computes no verdict; it re-checks the hash chain in
  the browser. Tests pin it to the stored files and to the Python hash check. The README was rewritten for judges
  with the same numbers. Requested by the team on 11 Dec, after the 10 Dec freeze and before the brief's 12 Dec
  deadline; the submitted tag `submission-2026-12-10b` is unchanged.
- **Rejected:** running the detector in the browser (a second implementation of the frozen method that could drift
  from `shahid/detect.py`); a hosted page (needs network and a server, and the judges get a page we can change).
- **Tradeoff:** the visitor chooses only from the precomputed events (feeder, concentrator or one-meter, at fixed
  hours), not any event; the page grows the repository by about 4.7 MB. Whether the submission uses it (a new tag
  and export) is the team lead's call.

## W11 (11 Dec, after the freeze): the integration guard as a runner, `python -m shahid.run`
- **Choice:** a new module that reads a utility's files in the documented input contract (Parquet or CSV), applies
  the guard that `docs/INTEGRATION.md` required before `detect.arrays` (LIMITATIONS item 36, CR-01) and runs each day
  through `shahid.demo_day.replay`, the function that wrote the committed replays. The user confirmed: keep it, and
  change no core code (a research paper describes the method). No core file changes; `tests/test_run.py` shows the
  same verdicts as the frozen detector on the committed dataset.
- **Rejected:** the guard inside `detect.arrays` (frozen, I1; it would change the method the paper describes); a
  second implementation of the pipeline for real data (it could drift from the replays).
- **Tradeoff:** one more module to maintain; the drop threshold (`0.01` of a day's readings) is a design choice, not
  a measured value; tested on SIMULATED data only.

## W12 (11 Dec, after the freeze): the research paper joins this branch
- **Choice:** the team's branch `final-submission` (b9ed50b, a packaged tree on top of `main`, not of `phase2`) holds
  the research paper (`docs/paper/`), its robust-balance study (protocol 17, `scripts/paper_*.py`, `results/paper/`,
  `tests/test_paper_robust.py`, ledger PAPER-01 to 08) and the built PDFs (`submission/`). Its code equals `phase2`
  except one `LEFT_OUT` line in `shahid/restamp.py`. These files are copied unchanged into `p2/WEBDEMO`, so the export
  the user pushes holds both the paper and this branch's work. The paper source follows the team's latest PDF (author
  block, Fig. 6 and the Console paragraph, one precision sentence), plus three sentences on the runner and the web
  page; its numbers trace to the ledger (PAPER-09 to 12 added for numbers that had no row; all checked against their
  result files). `submission/Research_Paper.pdf` is the team's latest PDF; it lacks the three new sentences until the
  paper is rebuilt (no LaTeX on this laptop).
- **Rejected:** a git merge of `final-submission` (it deletes the internal files and replaces the history; the user
  asked for no merge); leaving the paper out of the export (its source would then be missing from the repository the
  paper names); taking `final-submission`'s `level4_baseline.txt` (it lists the commits missing from a fresh history;
  this repository has the history).
- **Tradeoff:** the robust balance stays a study, not in the console (as the paper says); the README must still link
  the paper (a teammate edits README; READ_ME_FIRST and docs/README link it).
