# SHAHID / EnergyMind — operating rules (IEEE TSYP14 Phase 2)

Canonical agent instructions. AGENTS.md and SKILLS.md defer to this file.
If they disagree with this file, this file wins and the other is wrong — fix it.

SHAHID (IEEE TSYP14 EnergyMind Tunisia) decides whether silent smart meters lost power or only their data,
using the transformer meter as a physical witness. Phase 1 was submitted 15 Oct 2026 and placed 2nd; it is
frozen. Everything is SIMULATED on SimBench; no utility data. The project sits at the git root (PROJ below).

## Status
Final implementation window (from Tue 8 Dec 2026). What is built here is what gets submitted.
Team deadline (team lead, 8 Dec): **feature freeze Thu 10 Dec 2026 14:00 Africa/Tunis**, submission the
same day; after the freeze only verification and submission packaging. The brief's own deadline is
12/12/2026 ("Phase 2 Final Submission Deadline"); the days after the freeze are buffer, not plan. Upload by a
human. A smaller product that runs beats an ambitious one that half-runs.
Window phases: 0 governance files · 1 `GAPS.md` · 2 `PLAN.md`, then STOP for the team lead's GO · 3 execute
`PLAN.md` · 4 submission bundle, before the freeze. GO given Tue 8 Dec 21:50, with the seven recommended
answers D1-D7 (`DECISIONS.md` W9). Phase 3 done. Phase 4 on Thu 10 Dec: the first tag `submission-2026-12-10`
(`7c58b79`) was followed by the G5 review (`docs/process/reviews/G5.md`) and its fixes (tasks G5FIX, VIDTEST); the
current submission tag and its checks are in the last T9 entry of PROGRESS.md. The push (I8) and the upload (D6,
D7) are the team lead's. After the freeze, at the team's request (11 Dec), task WEBDEMO added the offline web demo
and the judge-facing README (`DECISIONS.md` W14); it changes no detector, policy, config or stamped result.
On 12 Dec, at the user's request, task INTEGRATE merged `p2/STAGE3D`, `p2/DEMO3`, `origin/zeineb` and
`origin/final-submission` (`DECISIONS.md` W17): the report, paper, web demo, 3D stage and console are on one branch.

## Invariants — violating any is a failure, not a tradeoff
1. `phase2` always runs. It is the integration branch (the team lead pushes it to `origin`); `main` is the
   14 Nov Phase 1 state and is not touched (moving it is the team lead's call, like a push: I8). Work in a
   worktree; merge only green.
2. Before any edit: `git tag known-good-$(date +%s)` on the commit the edit starts from (Bash tool;
   PowerShell has no `date +%s`). That tag is the rollback. Tags stay local and are never deleted (I8).
3. A change that breaks a passing scenario gets REVERTED, not patched: in a worktree, reset to its
   known-good tag and redo; after a merge, `git revert -m 1 <merge>` first, diagnose second. "Breaks" means
   the scenario no longer reproduces its committed replay (Verify gate, part 2), not "a verdict is wrong":
   `feeder_outage` (a confident wrong verdict) and `both_at_once` (the outage is missed) are documented
   failures that must stay reproducible. A task meant to change a replay regenerates it in its own commit,
   states the diff in PROGRESS.md, and the gate then compares against the new files. Other gate failures
   (a number, a document, lint) get at most one fix round.
4. Every number reaching the report or pitch comes from a current `results/` file: (a) regenerated in this
   window from the current code (committed, or equal by value to the committed file), or (b) stamped at a
   commit after which neither its producing code nor its config changed, or (c) current by reading the
   diff: every change to its producer and config since its stamp was read and cannot change the file (the
   files GAPS.md lists in that class). Stale JSON is a disqualifying error; GAPS.md lists the stale files.
   ("Regenerated in this window" alone cannot be met: the headline stages took about 8.3 h (`cp5_compare`)
   and 8.4 h (`cp6_sweep`) in the 26-28 Nov restamp, `docs/process/SESSION_LOG.md`, with one heavy job at a
   time. Clause (c) confirmed by the team lead at GO, 8 Dec, `DECISIONS.md` W9; it rests on the spot
   regeneration of `cp8_single_meter.json`: if that file differs by value, (c) is suspended and the team
   lead is asked.)
5. Never edit submitted Phase 1 artifacts (I1). Additive only.
6. No claim without `file:line` or a results path. "No evidence found" is a valid answer; inference stated
   as fact is not.

Project invariants since 24 Nov, still in force (tests, logs and documents cite them by label):
- **I1 Phase 1 is frozen.** Never modify `SHAHID_Phase1_Proposal.pdf` (the 10-page repo copy is the
  submitted one), `proposal/`, or a Phase 1 tag. A changed Phase 1 number goes in a "Changes since Phase 1"
  table with its reason.
- **I2 Numbers.** Every number in every document traces to a `docs/CLAIMS_LEDGER.md` row or to
  `docs/number_allowlist.yaml` with a reason. `check_numbers` and `check_tables` pass (LEVEL 4 is limited
  to the committed baseline in `scripts/verify/level4_baseline.txt`, because the original history is lost).
- **I3 Evaluation hygiene.** Protocols are committed before their runs. Held-out and confirmatory grids are
  never used for selection. Labels are read only on the evaluation side (`tests/test_no_leak.py`). Spent
  grids: rural2, semiurb4 (P2C-01). No usable untouched grid remains: later method changes are
  development-only or confirmed on labelled scenario-1 variants under a new protocol.
- **I4 Honesty.** Everything labelled SIMULATED; every Tunisia fact sourced; negative results stay in;
  nothing that wasn't run gets reported.
- **I5 Authority.** The AI never dispatches a crew or disconnects a customer. H5 goes to a human only.
  Communication-failure verdicts stay provisional, with a re-check and escalation after 8 h. Enforced in
  code and covered by tests.
- **I6 Explanations** are templates filled from the verdict record. No LLM-generated text in the product.
- **I7 Artefacts.** Stamped `results/` files are regenerated by their command, never edited. Seeds fixed;
  reruns bit-identical, or the difference documented. `verify_repro` writes its reports to `results/local/`; the
  tracked `repro_check*.json` change only with `--write-tracked`: never commit that by accident.
- **I8 Git.** No push, force-push, history rewrite, or deletion of branches or tags without the team
  lead's explicit OK. This holds for every agent, every plugin mode and every autopilot.

## Verify gate (exit 0 before any merge, and before any "done")
Log each command and its exit code in PROGRESS.md (the JSON contract also goes to
`docs/process/verification_log.jsonl`).
1. **V-checks:** `bash scripts/verify/run_all.sh <task-id>` (V1-V10, full suite). Documents-only tasks (no
   code, config or result changed: check the diff) run V2, V3, V7, V9, V10; ledger-only tasks V2 and V3.
2. **Scenario suite:** calm, feeder_outage, feeder_outage_morning, concentrator_comms, both_at_once (the
   five of the ten in `configs/demo_scenarios.yaml`; the others are showcase, midday_pv, small_group,
   all_paths, surge_or_bad_reading). In a scratch clone of the commit under test: `python -m shahid.demo_day <name>` then
   `python -m shahid.demo_eval <name>` exit 0; each regenerated `results/demo/<name>.json`,
   `<name>_log.jsonl` and `<name>_eval.json` equals the committed file by value: `shahid.restamp.same`
   (stamps and hash chain ignored), with `groups[].record.detector_version` also stripped from the replay
   JSON, because it carries the commit (`same` strips it from logs only; 8 Dec, PROGRESS.md);
   `shahid.explain.verify_log` accepts the new log. `demo_day` exits 0 even when values drift, so its exit
   code alone proves nothing. Never run it in a checkout you merge from: it rewrites tracked stamped files
   (I7). One command: `bash scripts/verify/scenarios.sh` (exit 0 = all match; see `docs/REPRODUCE.md`).
   Documents-only and ledger-only tasks skip parts 2 and 3 (their diff touches nothing those read) and run
   `$SHAHID_PY -m pytest -q tests/test_hygiene.py tests/test_export.py` instead (links, local paths, export).
3. **Fresh-clone check:** `QUICKSTART_PY="$SHAHID_PY" bash scripts/check_quickstart.sh`: clones HEAD and
   runs the README quickstart there (full pytest, check_numbers, demo, console answers HTTP 200). Without
   `QUICKSTART_PY` it builds a venv from the `python` on PATH, which on this laptop is a newer, unsupported Python.
   A task that changes a results producer also runs `python -m shahid.verify_repro` (quick check; reports
   in `results/local/`). `results/repro_check_fresh_clone.json` is a Phase 1 record (10 Oct), not this check.

## State on disk (memory is not a plan)
GAPS.md (requirement vs implementation, with evidence) · PLAN.md (task ID, owner,
verify command, status) · PROGRESS.md (append-only: task, change, verify result,
timestamp) · DECISIONS.md (choice / rejected alternative / tradeoff)

These four files at the repository root are the working state from 8 Dec. Everything before it stays as
written and is history: `docs/PHASE2_STATUS.md`, `docs/PHASE2_PLAN.md`, `docs/process/SESSION_LOG.md` (to
7 Dec), `docs/process/reviews/`. `docs/process/verification_log.jsonl` keeps one JSON line per verifier
report. Method decisions that judges read still get a record in `docs/process/decisions/`. The root files
are internal: not in the judge export (`scripts/export_submission.sh` whitelist) and not scanned by
`check_numbers`; `tests/test_hygiene.py` still applies (no local absolute paths, internal links resolve).

## Governance files — keep current
At every phase boundary reconcile CLAUDE.md, SKILLS.md, AGENTS.md against what the
code now does, in the same commit as the code. A governance file that lies is worse
than none: the next agent trusts it.

## Style
Direct. State the choice, the rejected alternative, the tradeoff. No option menus
without a recommendation.

## Resume procedure (do this first, every session)
1. Read the tail of `PROGRESS.md`, then `PLAN.md` (open tasks), `GAPS.md`, `DECISIONS.md`, and the tail of
   `docs/process/verification_log.jsonl`. Older context: `docs/PHASE2_STATUS.md`, `docs/process/SESSION_LOG.md`.
2. `git -C . status`, `git worktree list`, `git log --oneline -10 phase2`, `git tag -l 'known-good-*'`.
3. Continue from the last PROGRESS.md entry. Use `/compact` between tasks, never mid-task.

## Commands (run in PROJ with the project venv)
```
export SHAHID_PY="$PWD/.venv/Scripts/python.exe" PYTHONIOENCODING=utf8 SHAHID_WORKERS=2
export SHAHID_REFERENCE_MACHINE=1            # this laptop only: also checks the golden power-flow digests
$SHAHID_PY -m pytest -q                      # every test (count: latest verification_log entry), about 6-20 min
$SHAHID_PY -m shahid.check_numbers           # LEVELs 1-3 must be 0 unmatched
$SHAHID_PY -m shahid.check_tables            # exit 0
$SHAHID_PY -m shahid.demo                    # 30 s, deterministic
$SHAHID_PY -m streamlit run ui/app.py --server.headless true --server.address localhost
bash scripts/verify/run_all.sh <task-id>     # the Haiku contract JSON (V1-V10)
bash scripts/verify/selftest.sh              # proves every check catches a deliberate break
bash scripts/verify/scenarios.sh             # Verify gate part 2: the five replays, value-identical
QUICKSTART_PY="$SHAHID_PY" bash scripts/check_quickstart.sh   # fresh-clone check (Verify gate, part 3)
bash scripts/export_submission.sh --build <scratch dir>   # D8 judge export, local one commit, no remote;
                                             # then bash <dir>/scripts/check_quickstart.sh (full suite)
```
A worktree has no `.venv`: `scripts/verify/` finds the main checkout's on its own; for direct commands use
`SHAHID_PY="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/Scripts/python.exe"`.
Heavy jobs run at `SHAHID_WORKERS=2`; never above 4 (12 ran out of memory on 32 GB). The long reproduce
check takes well over an hour on this machine: run it in the background with a 2 h timeout, and nothing
else heavy alongside.

## Documentation follows every change (team lead, 26 Nov)
Any change to code, configs, results, rules or process also updates every document that describes it, in
the same commit or the next: README, READ_ME_FIRST, docs/*.md, ui/README, video/README and STORYBOARD,
the report sections, briefs, results/README, the guide source (docs/process/guide/), and
the governance files (CLAUDE.md, AGENTS.md, SKILLS.md). Grep the repository for the changed names, numbers
and behaviours; never touch proposal/ (I1); dated records (SESSION_LOG, PROGRESS.md entries, phase0,
checkpoints, decisions) stay as written. Then run `check_numbers`.

## Repository map (PROJ)
`shahid/` method, studies, checks (frozen v1: `detect.py`, `results/detector_params.json`; runtime hooks in
`shahid/hooks/`; `shahid/run.py` the same pipeline on a utility's own files, behind the input guard) · `ui/` Streamlit console (`ui/web/` the source of the offline web demo) · `web/` the built web demo
(`web/shahid_demo.html`, `python -m shahid.web_demo build`; a test checks it equals a fresh build) · `tests/` · `configs/` (`escalation.yaml` is the authority
table; `demo_scenarios.yaml` the replay days) · `results/` stamped artefacts (`results/demo/` the replays;
`results/local/` untracked reports) · `dataset/` (ODbL, read-only) · `models/` fitted artefacts, hashes,
cards · `docs/` (ledger, protocols in `docs/process/protocols/`, Phase 0 evidence in `docs/process/phase0/`,
audit drafts in `docs/phase2/`, reviews in `docs/process/reviews/`) · `report/` Phase 2 report (IEEE LaTeX)
· `docs/paper/` the research paper (study scripts `scripts/paper_*.py`, results `results/paper/`) · `submission/` the finished PDFs, slides and LaTeX packages · `TEAM.md`
(the pitch kit `pitch/` and the gap audit `audit/` were removed on 12 Dec, `DECISIONS.md` W18; they stay in the git history)
· `schemas/` integration JSON Schemas · `proposal/` Phase 1 LaTeX (frozen) ·
`video/` video pipeline · `stage/` the 3D presentation site, one offline HTML page built from the committed
replays through the console's own code (`stage/README.md`; the built page is not tracked; `stage/serve.py` serves it with live injection) · `web/` the offline web demo · `scripts/verify/` V-checks and task contracts (`scripts/verify/tasks/<id>.yaml`) ·
two strategy PDFs in `docs/process/strategy/` · `notebooks/` executed notebooks. Not tracked: `cache/`, `data/`,
`reports/`, `research_notes/` (the last two excluded on purpose: never commit them).

## Orchestration
| Tier | Model | Role | Can edit? |
|---|---|---|---|
| Orchestrator | Fable or Opus (main session) | plan, dispatch, verify the verifiers, merge, shared files | shared files only |
| Workers | Sonnet by default; Opus for method/statistics/protocol design | one task in one worktree | own worktree only |
| Haiku verifiers | Haiku (`.claude/agents/verifier-haiku.md`) | run `scripts/verify/run_all.sh`, return JSON | no |
| Gate reviewer | Opus, fresh context (`.claude/agents/reviewer-gate.md`) | G0, G3, G5 deep review | no |

Agents: `worker-science` (opus), `worker-console`, `worker-packaging`, `worker-writer` (sonnet),
`verifier-haiku`, `reviewer-gate`, `reviewer` (read-only diff review). Shared files (CLAIMS_LEDGER,
`configs/`, `results/README.md`, the governance files, GAPS/PLAN/DECISIONS, the report source) are edited
by the orchestrator only; workers propose ledger rows in `docs/process/ledger_pending/<id>.md` and append
their diff summary and verify result to PROGRESS.md in their worktree before reporting back.

**Worktrees and branches:** `git worktree add ../shahid-wt-<id> -b p2/<id> phase2`. Task branches use
`p2/<id>` (git cannot hold `phase2` and `phase2/<id>` together). Merge with `git merge --no-ff` into
`phase2` only after the Verify gate passes and the orchestrator's spot-check; on any failure after a merge,
revert first, diagnose second. The orchestrator's only direct commits on `phase2` are records after a merge
(PROGRESS.md, `verification_log.jsonl`). Commit messages carry no AI co-author line (team lead, 1 Dec).

**One review loop per feature** (team lead, 25 Nov): the worker delivers the whole feature (protocol, code,
tests, fast check `VERIFY_FAST=1 run_all.sh <id>`) in one dispatch, stopping only before a heavy run. Then
ONE full Verify gate (`run_all.sh <id>` by `verifier-haiku` or as a job in the orchestrator's one-at-a-time
compute queue, plus the scenario suite and the fresh-clone check) and the orchestrator's spot-check, then
merge. At most one fix round, except a scenario regression, which is reverted (invariant 3); trivial fixes
the orchestrator makes itself. Every report goes to `docs/process/verification_log.jsonl`, batched per merge.
**Compute:** one heavy job at a time (simulation, full pytest, full run_all, scenario suite, fresh-clone
check), `SHAHID_WORKERS=2`, queued back to back by the orchestrator; at most three agents at once (usage
limit); drive C: has little headroom. Exception (26 Nov): one queued verification may run alongside a
detached multi-hour run (the restamp) when at least 8 GB of disk and 10 GB of commit headroom are free,
with a watcher below 3 GB; stop the verification, never the long run. Start any job over about an hour as a
one-shot scheduled task with a hidden window (`-WindowStyle Hidden`; WMI-started jobs died, 28 Nov):
background tasks die when the session ends, and a visible console window can be closed (0xC000013A, 29 Nov).
Keep the laptop on AC.

## Plugin: oh-my-claudecode (pinned v5.8.7, reviewed)
Installed from a reviewed local clone (tag v5.8.7, local patch commit `7a6d31f` on branch
`shahid-restricted`), at local scope; machine settings live in the untracked `.claude/settings.local.json`.
The patch removes the prompt-keyword hooks and every Stop hook that forces continuation; env switches
(`OMC_SKIP_HOOKS`, `OMC_GIT_GUARDRAILS=1`, `OMC_SECURITY=strict`, update check pointed at localhost) are a
second layer. Verified 25 Nov in a fresh session: `git push` is blocked by the guardrail hook, and "end to
end" in a prompt arms no mode. Use it for its agents and model routing only.
- **Never use** team, autopilot, ralph, ultragoal, autoresearch, self-improve, release, fix-ci, babysit, or
  any mode that persists, commits, pushes or opens PRs. Never run `/omc-setup`, `/hud setup`, the `omc` CLI
  or `npm i -g oh-my-claude-sisyphus`. Never update the plugin without a new review.
- The plugin never overrides this file, the invariants or the gates. Our verify/fix loop is the Verify gate
  above; OMC's own verifier does not replace `scripts/verify/run_all.sh`.
- The git guardrail sees only the Bash tool; PowerShell is covered by the deny rules in
  `.claude/settings.json`.

## Gates (Africa/Tunis)
G1 plan approved and G2 setup ready: Thu 26 Nov · G3 numbers freeze: approved 29 Nov, numbers frozen at
`a7da254` (`docs/process/reviews/G3.md`) · G4 artefacts Tue 8 Dec · G5 harsh-judge review Wed 9 Dec ·
**G6 feature freeze Thu 10 Dec 14:00** (moved from 20:00 by the team lead, 8 Dec) · submission Thu 10 Dec
(team target) · brief deadline Sat 12 Dec (buffer). If a gate slips by more than a day, tell the team lead
at once with a proposed cut. Ask the team lead only at gates, for conflicts, for irreversible actions, or
when a finding changes the plan.

## Reconciliation, 8 Dec (the 8 Dec rule text against the repository)
| 8 Dec text said | The repository shows | Now written as |
|---|---|---|
| "`main` always runs" | `main` = `240f646` (14 Nov, Phase 1 layout), 652 commits behind `phase2`; `phase2` is the integration branch, also on `origin` | `phase2` always runs; `main` untouched |
| Verify gate = five scenarios + fresh-clone repro | all five exist (`configs/demo_scenarios.yaml`) with committed replays in `results/demo/`; no single command ran them on 8 Dec (`scripts/verify/scenarios.sh` since task GATE); the existing gate is `run_all.sh` V1-V10 | three-part gate above; scenario "pass" = value-identical replay, not a correct verdict |
| "a passing scenario" | two of the five are wrong on purpose (`feeder_outage`, `both_at_once`: `configs/demo_scenarios.yaml` `shows:`) | "breaks" = no longer reproduces its committed replay |
| numbers from JSON "regenerated in this window" | headline stages about 17 h of compute; numbers frozen at G3 (`a7da254`) | "current" = regenerated, or producer and config unchanged since its stamp, or (c) unchanged by reading the diff; confirmed at GO (`DECISIONS.md` W9) |
| fresh-clone repro check | `scripts/check_quickstart.sh` is real; `results/repro_check_fresh_clone.json` is a 10 Oct Phase 1 record | the quickstart check, run with `QUICKSTART_PY`; passed at `3ee5d0f` on 8 Dec (PROGRESS.md) |
| deadline 2026-12-10 | brief: "Phase 2 Final Submission Deadline: 12/12/2026" | 10 Dec 14:00 is the team freeze; 12 Dec is buffer |
| GAPS/PLAN/PROGRESS/DECISIONS | older state in `docs/PHASE2_STATUS.md`, `docs/PHASE2_PLAN.md`, `docs/process/SESSION_LOG.md` | root files current from 8 Dec; older ones history |
| skills in SKILLS.md | all eight names exist in the session's skill list | unchanged |
