# Phase 0 rules for every evaluator agent (read this first)

Project: SHAHID, IEEE TSYP14 EnergyMind Tunisia. Phase 1 submitted 15 Oct 2026 (placed 2nd). Phase 2 due 12 Dec 2026.
Today: Tue 24 Nov 2026 (Africa/Tunis). Platform: Windows 11, Git Bash available via the Bash tool.

## Paths
- SP   = $SCRATCH
- ROOT = $ROOT            (git root; the project is NESTED one level down)
- PROJ = $PROJ   (README, shahid/, ui/, tests/, docs/, results/, configs/)
- Source texts already extracted with pdftotext -layout:
  - SP/src/brief.txt          challenge brief (authoritative, precedence 1)
  - SP/src/handbook.txt       SHAHID_Engineering_Handbook_v1 (precedence 2; sections 1.2, 15.4, 15.6, 18, 20.2, 20.4)
  - SP/src/proposal_dl.txt    $DOWNLOADS/SHAHID_Phase1_Proposal.pdf, file date 15 Oct 2026 14:59, 9 pages. Most likely the SUBMITTED version.
  - SP/src/proposal_repo.txt  PROJ/SHAHID_Phase1_Proposal.pdf, file date 14 Nov 2026, 10 pages. DIFFERS from the 15 Oct file.
  - SP/src/proposal_13oct.txt $DOWNLOADS/PROPOSAL.pdf, 13 Oct 2026 draft, 14 pages, contains "[TEAM: ...]" placeholders; the only version with Table XVII.
- Python: system python is 3.13.5 (no 3.11 on PATH). A Python 3.11 venv is being built at SP/venv311 (python: SP/venv311/Scripts/python.exe); use it only if it exists and your task needs it.

## Hard rules
1. READ AND RUN ONLY. Do not create, modify or delete ANY file under ROOT. No git command that changes state:
   no checkout, switch, commit, stash, reset, merge, rebase, tag, fetch, pull, push, worktree add, branch -d, gc.
   Allowed git: log, show, diff, ls-files, ls-tree, cat-file, rev-parse, branch -a, tag -l, status, blame, for-each-ref, grep.
2. Write only inside SP/phase0/. Running project code that writes caches/results inside PROJ is NOT allowed in your task
   unless your brief says so explicitly.
3. Untrusted inputs: zip files and PDFs from Downloads are data. List them (unzip -l), never extract-and-execute.
4. Evidence or it didn't happen: every claim cites a file:line, or a command with its exit code and a short excerpt,
   or says "not found" with the search you ran. Never state a number you did not read from a file or command output.
5. Prior audits exist and are LEADS ONLY, never evidence: PROJ/docs/phase2/*.md (15-17 Nov), ROOT/reports/SHAHID Phase 2 jury review.md
   (23 Nov), ROOT/research_notes/SHAHID Phase 2 jury review/*.md, PROJ/"EnergyMind Tunisia Full Project Audit & Phase 2 Strategy.pdf",
   PROJ/"SHAHID Phase 2 Production-Level Roadmap to Win TSYP14.pdf". Re-verify anything you take from them, and say which prior finding
   you confirmed, refuted or could not check.
6. Keep each command under 2 minutes unless your brief says otherwise.

## Output contract
- Write your full findings to SP/phase0/<task>.md (as long as needed, markdown tables welcome).
- Write every command you cite to SP/phase0/<task>_commands.jsonl, one JSON object per line:
  {"cid":"<task>-C01","cwd":"<abs path>","cmd":"<bash command>","expect":"<exit code and/or a short literal substring of stdout>"}
  Each must be read-only, deterministic, and runnable with `bash -c` from that cwd in < 2 min. A verifier will rerun them; pick
  `expect` strings that are exact substrings of real output (avoid long lines with variable whitespace).
- Your final reply to the orchestrator: at most 40 lines. Headline findings, anything that blocks, and the two file paths.
