# SHAHID Phase 2 session log

Dated decisions and next actions. Newest first. Times are Africa/Tunis.

## 2026-11-25 (orchestrator)

**Decisions**
- G0 treated as approved: after the status report the team lead answered the open questions and said
  "continue".
- Team lead answers: the 10-page repo `SHAHID_Phase1_Proposal.pdf` is the submitted Phase 1 proposal (no
  I1 conflict remains; Table XVII of the 13 Oct draft is not a commitment). Memberships: PES yes, IES yes,
  one member with both, no YP (3 of 4 membership bonus points).
- Orchestration framework (delegated to the orchestrator): **oh-my-claudecode**, pinned to tag v5.8.7
  (commit 4c7f14fe), installed from a reviewed local clone, not from the live marketplace. Reasons: per-agent
  Haiku/Sonnet/Opus routing with frontmatter override, a built-in verify/fix loop matching the Haiku
  contract, a git-guardrails hook (blocks push, reset --hard, branch -D), per-project scoping, and switches
  to disable keyword-triggered modes and auto-update. OMGKIT was rejected: no documented model routing or
  hooks, `/sprint:ship` and `/git:ship` commit, push and open PRs in one command, autonomous modes with no
  documented off switch, Windows support not stated.
- Integration branch `phase2` created from `3e3ee97` (= `main` + the `docs/phase2/` audit drafts only), not
  from `main`, so the drafts we build on are kept.
- Task branches are `p2/<id>`, not `phase2/<id>`: git cannot hold both `refs/heads/phase2` and
  `refs/heads/phase2/<id>`.
- Durable Python 3.11.14 environment: `shahid-tsyp14-main/.venv` (gitignored), built with a pinned uv in the
  user's tool folder. The machine's own Python stays 3.13.
- Phase 0 evidence archived to `docs/process/phase0/` with local paths replaced by placeholders
  (`$SCRATCH`, `$PROJ`, `$ROOT`, `$DOWNLOADS`), so `tests/test_hygiene.py` stays green. Verification log:
  `docs/process/verification_log.jsonl`.
- Usage limit: two concurrent Opus agents hit the 5-hour usage limit at about 00:00. The plan therefore runs
  at most one Opus worker at a time and uses Sonnet by default.

**Next actions**
1. Finish G2: merge the proven `scripts/verify/` (task G2-VERIFY), install oh-my-claudecode with the
   restrictions from its review, fill the plugin section of `CLAUDE.md`, commit the setup on `phase2`.
2. Present `docs/PHASE2_PLAN.md` for G1 approval (due Thu 26 Nov). No task is dispatched before approval.
3. Ask the team lead the still-open questions: original git history (Q2), Phase 1 judge feedback (Q3),
   team roster and people-study participants (Q4), STEG (Q6), submission limits (Q8), repository access and
   the move to the git root (Q9), voice-over (Q10).
