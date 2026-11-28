# Rules for every Wave 1 worker (read with your agent definition and CLAUDE.md)

- **Worktree.** The orchestrator created yours: `C:/Study/shahid-wt-<id>` on branch `p2/<id>`, from `phase2`
  after the 25 Nov root move (the project is at the git root; there is no `shahid-tsyp14-main/` folder).
  Work and commit only there. Never touch the main checkout `C:/Study/shahid-tsyp14-main`.
- **Python.** `export SHAHID_PY=C:/Study/shahid-tsyp14-main/.venv/Scripts/python.exe PYTHONIOENCODING=utf8`.
  Your worktree has no `.venv`; `scripts/verify/` finds the main one on its own.
- **Contract.** `scripts/verify/tasks/<id>.yaml` is your manifest (results, determinism, definition of done,
  allowed paths). Do not edit it; if it is wrong, say so in your report and the orchestrator changes it.
  Touch only files its `allowed_paths` cover.
- **Compute (shared machine, 32 GB; three other workers run alongside you).** Use `SHAHID_WORKERS=2` for any
  run. Never run the full `pytest -q` suite: run only the test files you touch or that cover your code. A
  single run longer than 15 minutes needs a compute slot: stop before it and ask in your report (the
  orchestrator schedules heavy runs one at a time, overnight).
- **Iterate with** `VERIFY_FAST=1 bash scripts/verify/run_all.sh <id>` (prints the JSON contract). The
  orchestrator then runs the Haiku verifier with the full checks before any merge; FAIL comes back to you,
  at most 3 rounds.
- **Shared files** (`docs/CLAIMS_LEDGER.md`, `configs/escalation.yaml`, `results/README.md`, `CLAUDE.md`,
  `.claude/`, the report source) are orchestrator-only. Propose ledger rows in
  `docs/process/ledger_pending/<id>.md` using the ledger's columns (id, claim with [SIMULATED] tag, file and
  key, command, commit, hash); propose changes to shared files there too, as exact text.
- **Invariants I1-I8** (CLAUDE.md) are hard rules. Never push, rewrite history, or delete branches or tags;
  never edit `results/` by hand; no LLM calls in `shahid/` or `ui/`; everything says SIMULATED; nothing that
  was not run is reported.
- **Commits.** Small, conventional, citing the task id; end each message with
  `Co-Authored-By: Claude <noreply@anthropic.com>`.
- **Report** (at most 40 lines): branch and last commit, diff summary, every command you ran with its exit
  code, the last `run_all.sh` verdict, pending ledger rows, what you did not finish and why, open questions.

## Build like ponytail (team lead, 25 Nov)
- The smallest change that fully solves the task: reuse what the codebase already has (helpers, patterns,
  installed packages); no new abstraction, option, config or "for later" code nobody asked for; the shortest
  diff once you know every caller, test and fixture it must reach.
- Never cut: validation, error handling that prevents data loss, the invariants I1-I8, the protocol order,
  anything the brief asks for. New non-trivial logic gets one small fast test.
- A shortcut with a known limit gets a code comment `shortcut: <the limit>, <when to upgrade>`.
- Deliver the whole feature in one dispatch (protocol, code, tests, the fast check). Stop only before a run
  over 15 minutes; the orchestrator queues it. One review loop per feature follows.

## Documentation follows every change (team lead, 26 Nov)
- When you change code, a config, a result or a behaviour, update every document in your allowed paths that
  describes it (grep for the changed names and numbers), and list in your ledger_pending file any document
  outside your paths that also needs the change, so the orchestrator updates it.
