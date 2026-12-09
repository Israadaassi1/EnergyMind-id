# AGENTS.md
Canonical instructions: CLAUDE.md. Skill routing: SKILLS.md. Any agent or tool in
this repo follows CLAUDE.md verbatim.

Non-negotiables, repeated for tools that read only this file:
- Work in a git worktree (`git worktree add ../shahid-wt-<id> -b p2/<id> phase2`), never directly on
  `phase2` or `main`. `phase2` is the integration branch; `main` is the Phase 1 state and is not touched.
  Only exception: the orchestrator appends records (PROGRESS.md, `docs/process/verification_log.jsonl`)
  on `phase2` after a merge.
- Before any edit: `git tag known-good-$(date +%s)` on the commit you start from (CLAUDE.md, invariant 2).
- Verify gate before merge, exit 0: `bash scripts/verify/run_all.sh <id>`, the five named scenarios
  (calm, feeder_outage, feeder_outage_morning, concentrator_comms, both_at_once) value-identical in a
  scratch clone (`bash scripts/verify/scenarios.sh`), and the fresh-clone check `scripts/check_quickstart.sh`.
  Exact procedure: CLAUDE.md.
- Revert on regression; never patch forward.
- Cite file:line or a results path for every factual claim.
- Record changes in PROGRESS.md, decisions in DECISIONS.md.
- Never push, force-push, rewrite history, or delete a branch or tag (I8); never edit Phase 1 files (I1);
  never edit a stamped `results/` file by hand (I7). Commit messages carry no AI co-author line.

Submission deadline 2026-12-10 (team target; the brief's deadline is 12/12/2026), feature freeze 14:00
Africa/Tunis.
