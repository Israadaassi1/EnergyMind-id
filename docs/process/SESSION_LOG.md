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

**G2 reached (25 Nov, about 05:00).** Setup committed on `phase2` (`501a7a7`, `abb413b`); verification
scripts merged (`3ffd3e7`, task G2-VERIFY). Haiku and the orchestrator both reran `run_all.sh baseline`
(PASS, V1-V10 exit 0) and `selftest.sh` (17 of 17 deliberate breaks caught). oh-my-claudecode installed
and restricted; its guard was proven in a fresh session. Known gaps found by G2-VERIFY: 4 result files
have no top-level stamp and `shahid/figures.py`, `shahid/cp10.py` print no SIMULATED label, so V3/V9 will
fail any task that regenerates them until fixed (assigned to T03 and T05).

**Next actions**
1. (done) Finish G2: merge the proven `scripts/verify/` (task G2-VERIFY), install oh-my-claudecode with the
   restrictions from its review, fill the plugin section of `CLAUDE.md`, commit the setup on `phase2`.
2. Present `docs/PHASE2_PLAN.md` for G1 approval (due Thu 26 Nov). No task is dispatched before approval.
3. Ask the team lead the still-open questions: original git history (Q2), Phase 1 judge feedback (Q3),
   team roster and people-study participants (Q4), STEG (Q6), submission limits (Q8), repository access and
   the move to the git root (Q9), voice-over (Q10).

## Wed 25 Nov 2026: G1 approved, root move, Wave 1 dispatch

**Decisions**
- **G1 approved.** The team lead answered the G1 recap with "Let's start". Read as: D1 (plan, waves,
  cuts) approved; D2 (root move), D3 (restamp, with its caveat) and D4 (F30 guard at escalation, v1
  frozen) approved as recommended; D5 approved as recommended, so each push is still confirmed by the
  team lead at the time. D6 (voice-over) and D7 (video limits) stay open; they are needed by Thu 3 Dec.
- **Root move done by the orchestrator, not by the T03 worker.** It touches nearly every shared file
  (CLAUDE.md, `.claude/`, the verify scripts), and every other worktree had to branch after it. Done in a
  separate worktree (`p2/T03-move`), so no ignored file could leak in. A single rename commit: 587
  renames, no content change except the three merged root files and the path fixes it needs:
  - `scripts/verify/v4_protocol_order.py` now follows renames. Without that, every existing protocol's
    first commit would have become the move, and the restamp (T04) would have failed V4.
  - `scripts/verify/common.sh` no longer falls back to the old folder name.
  - The Stop hook, the settings deny paths, the agents and CLAUDE.md use the root layout.
  - The machine-specific `SHAHID_PY` moved from the tracked settings to `.claude/settings.local.json`.
- **Plan corrections found while writing the briefs:**
  - `configs/business.yaml` has 9 null cost values, not 38: the plan counted every null field,
    including currencies and sources.
  - T05's protocol is drafted by Sonnet and reviewed by the orchestrator, instead of written by Opus,
    because T01 holds the only Opus slot. T05 therefore runs in two steps: protocol, review, then code
    and runs.
- **Compute rule for parallel workers.** `SHAHID_WORKERS=2` per worker run. No worker runs the full
  pytest suite. Any run over 15 minutes waits for a slot the orchestrator schedules. Full `run_all.sh`
  runs happen only in the Haiku verifier pass, one at a time.
- **The team's internal 23 Nov jury review was found and read.** It sits in the main checkout's excluded
  `reports/`, kept out of git on purpose; it is not cited or copied here. Changes it caused:
  - T01's brief gained:
    - a second F30 case: held-out urban6 episode 175;
    - the guard shape and its price under a biased witness;
    - the disclosure sentence for protocol 11;
    - the dead `min_probability` conditions;
    - a content-based backlog re-check, instead of the energy-based one, which would confirm many
      outages as comms;
    - two new safety numbers: time-to-human for misrouted outages, and the share of 1-2-meter outages
      that reach a person within one hour.
  - T05 gained exact Poisson intervals and a precision curve in lambda.
  - T08 gained the brief's six cost labels, three labour rates and press figures to re-verify.
  - T03 gained small doc fixes and a dry-run whitelist export.
- **Proposed new decision D8:** publish the judge-facing repository from a clean export: a new repository,
  one commit, built from a whitelist. `docs/phase2/` (organiser contact details, internal weakness
  lists) is in the history of every branch, so pushing this repository would expose it. Needed by G6.
- **Congress dates:** 14-16 Dec 2026 (Yasmine Hammamet), read from the official TSYP14 site and the
  IEEE event page on 23 Nov; this replaces the roadmap's 21-23 Dec. Only 2-4 days separate the 12 Dec
  deadline from the pitch, so rehearsals stay in 9-13 Dec.
- **Briefs and manifests are committed** (`docs/process/briefs/`, `scripts/verify/tasks/`) before the
  workers branch, so a later session can re-dispatch from the repo, and no worker can weaken its own
  contract: at merge, the orchestrator checks that the manifest is unchanged on the task branch.
