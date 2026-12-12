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

## W10 (10 Dec, after the freeze, branch `p2/UIPOLISH`, not merged): console fonts come through `.streamlit/config.toml`
- **Choice:** Inter and JetBrains Mono are named in `theme.font` and `theme.codeFont` with their Google Fonts URL;
  the rest of the visual polish is one stylesheet in `ui/theme.py`, scoped to keyed containers.
- **Rejected:** an `@import` of the fonts inside the stylesheet (it styles the HTML text but cannot reach the
  canvas-drawn tables or the Vega charts, so two typefaces would mix); self-hosting the font files in the
  repository (licence files, binary size, and a static-file route for a change made after the freeze).
- **Tradeoff:** the console fetches the fonts from Google when the machine is online. Offline it falls back to the
  system font and the bundled icon font, checked with the Google Fonts host blocked. This is a visual-only branch
  made after the feature freeze; merging it changes what judges see against the recorded video, so it waits for
  the team lead.

## W11 (11 Dec, after the freeze, branch `p2/UINEON`): a neon-dark skin of the console, ISA-101 kept by rule
- **Choice:** the console takes a dark "neon" skin (team lead's brief, 11 Dec): the background kept with a slight
  gradient of its own shade, translucent cards without blur, frosted glass only where content moves beneath (top
  bar, sidebar, pop-overs, chart tooltips), state colours given off as glow (strongest on a decided verdict card,
  softer on a KPI tile edge, faintest on chips), cyan as the communication-failure hue and the one interaction
  colour, no violet. Styling and layout only: one stylesheet and the chart frame in `ui/theme.py`, container keys
  and chart configuration in the panels; no number, threshold, verdict, route or text changes. Nothing scrolls
  sideways: the queue tabs wrap, and a narrow window stacks the two-column views and the top bar.
- **Rejected:** a violet second accent and a blur on every card (the reference image's look): violet would be a
  hue on no state, and blur under static cards costs rendering for nothing; a full-viewport "fit on one screen"
  layout (it would shrink the evidence below the projector minimum); a coverage ring in the Evaluation view
  (Streamlit lays a chart out at half height inside a horizontal row; the Coverage tile already shows the share).
- **Tradeoff:** cyan now marks both the selection and the communication-failure class, the one point where the
  skin bends ISA-101; every verdict keeps its glyph and coloured left edge, so no state is told by hue alone
  (`ui/README.md`, Design). The verdict hues changed in the console only: the submitted video, deck, report and
  `docs/figures/console_situation.png` keep the old palette, as they did after W10.

## W12 (11 Dec, after the freeze, branch `p2/ACTIONLINE`): the item card says who acts and what the rule does
- **Choice:** at the team lead's request (11 Dec, after a check of the brief's boxes), a decided item's card shows
  one action line: who acts (automatic, watch or a person; after the re-check, closed automatically or handed to a
  person), the rule code and the route's own action text, verbatim (I6). For a route handled automatically it adds
  the ticket kind `shahid.outbox.kind_for` gives it (`concentrator_ticket`) and says the replay sends it nowhere.
  It puts the brief's "thresholds for automatic corrective actions" where the operator looks. Display only: no
  route, record, replay, log or number changes. The question "SHAP or LIME?" gets a prepared answer in
  `pitch/qa.md` (the evidence strength is an exact sum in log-odds, prior plus likelihood ratio), not a sentence in
  the timed talk, which is already close to its five minutes; the demo script points at the new line.
- **Rejected:** writing tickets while the committed replays are written (an outbox under `results/` is refused, I7,
  and it would change stamped days); the words "ticket opened" (no committed replay writes one); a SHAP or LIME
  explainer on the detector (an estimate of a split that is already exact adds nothing); the SHAP sentence in the
  speaker script (time).
- **Tradeoff:** the card grows by one line; the submitted video, deck, report and figures do not show it.

## W13 (11 Dec, after the freeze, branch `p2/SURGEDAY`): a constructed day for the brief's "real surge or bad reading", and V2 on intervals whose missing meters cannot export
- **Choice:** at the team lead's request (11 Dec, after a check of the brief's boxes), the constructed day
  `surge_or_bad_reading` puts the brief's example of a genuine event against a data-quality problem on one day: a
  demand surge (one small zone at three times its load for an hour, a load change the transformer meter also sees)
  and a decimal-shift fault (one meter ten times too high for an hour). Consistency rule V2 used to skip every
  interval with a missing meter, which on these days is most of them; it now also checks an interval when every
  missing meter has no PV, because such a meter can only add energy to the total, so the check stays one-sided
  and safe. Only the bad reading is flagged. Protocol 15 keeps its registered population of logs
  (`shahid/p15_explain_quality.py` `POPULATION`), so a new day does not change `results/p15/explain_quality.json`.
- **Negative result, kept (I4):** the day's silent groups are the calm day's, and the one at 14:45, a
  communication failure, falls in the hour of the bad reading: the inflated reading tips the detector to a
  confident wrong outage verdict (the watch route still hands it to a person at the same time as on the calm day).
  Seen after the day was written; the day stays as configured, because moving the fault to avoid it would be
  choosing the day on its outcome. The detector does not read the V2 flag; feeding it in is method work after the
  freeze and is not done.
- **Rejected:** a voltage-transient surge (the simulator has no such event, and voltage is out of scope); a rate
  for V2 on this day (one constructed day measures nothing); an outcomes file for the day (the Trust panel would
  count a hand-placed day, as with `all_paths`); a new line in the timed demo (the day gets a prepared answer,
  Q32).
- **Tradeoff:** V2 now checks more intervals on every day with `consistency` on; its tolerance is the declared
  one-sigma error, unchanged, and the clean stored test day stays without a flag. The submitted video, deck and
  report do not show the day.

## W14 (11 Dec, after the freeze; W10 on branch `zeineb`, renumbered at the merge): an offline web demo, at the team's request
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

## W15 (11 Dec, after the freeze; W11 on branch `zeineb`, renumbered at the merge): the integration guard as a runner, `python -m shahid.run`
- **Choice:** a new module that reads a utility's files in the documented input contract (Parquet or CSV), applies
  the guard that `docs/INTEGRATION.md` required before `detect.arrays` (LIMITATIONS item 36, CR-01) and runs each day
  through `shahid.demo_day.replay`, the function that wrote the committed replays. The user confirmed: keep it, and
  change no core code (a research paper describes the method). No core file changes; `tests/test_run.py` shows the
  same verdicts as the frozen detector on the committed dataset.
- **Rejected:** the guard inside `detect.arrays` (frozen, I1; it would change the method the paper describes); a
  second implementation of the pipeline for real data (it could drift from the replays).
- **Tradeoff:** one more module to maintain; the drop threshold (`0.01` of a day's readings) is a design choice, not
  a measured value; tested on SIMULATED data only.

## W16 (11 Dec, after the freeze; W12 on branch `zeineb`, renumbered at the merge): the research paper joins this branch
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

## W17 (12 Dec, after the freeze, at the user's request): one branch holds everyone's work (task INTEGRATE)
- **Choice:** `p2/STAGE3D`, `p2/DEMO3`, `origin/zeineb` (`50c3ab6`) and `origin/final-submission` (`a33f132`) are
  merged, and both remote branches become ancestors. `final-submission` shares only the Phase 1 commit with `phase2`,
  so it is first placed on its true source, the tag `submission-2026-12-10b` (commit `2ecab89`, parents: that tag and
  `a33f132`): only the team's edits are merged, not the removal of the files the judge export leaves out.
- **Where the sides differed:** the paper's results and scripts are the stamped ones of `zeineb` (every JSON equal by
  value); the report and its PDF are `final-submission`'s (newer); the demo order is `final-submission`'s three tabs,
  with the action line of W12; the paper source and PDF are `zeineb`'s; the README is `zeineb`'s with the deliverables
  table; Q31 and Q32 of `zeineb` are now Q33 and Q34.
- **Also merged, later the same day (the user asked for every local branch):** `p2/GUARDTAG` (the guard card keeps the
  SIMULATED tag; the committed explainer is not rendered again) and `p2/STAGE3D` up to `820111a` (live injection).
- **Rejected:** a plain `git merge` of `final-submission` (conflicts in nearly every file); merging `submission/phase-1`
  (the frozen Phase 1 snapshot, I1).
- **Tradeoff:** `submission/Research_Paper.pdf` and the paper's LaTeX package are older than `docs/paper/main.tex`: they
  lack its sentences on the runner and the web page.

## W18 (12 Dec, after the freeze, at the user's request): `pitch/` and `audit/` leave the repository
- **Choice:** the pitch kit (deck source, speaker script, demo script, Q&A, fallback kit, the PowerPoint builder) and the
  2 Dec gap audit PDF are removed. The finished deck stays in `submission/` (PDF and PowerPoint). Live documents, the
  number and table checks, the allowlist and the export no longer name the folders; `tests/test_deck.py` goes with them.
- **Rejected:** keeping them internal and only out of the judge export (the user asked for removal).
- **Tradeoff:** the deck can no longer be rebuilt or number-checked from this tree, so the demo order and the Q&A
  numbering of W17 survive only in the git history (`git show de7fb42:pitch/qa.md`). Dated records still name the files.

## W19 (12 Dec, at the user's request, proposed): `final-submission` receives the complete work as the judge export
- **Choice:** the content that `scripts/export_submission.sh --build` writes from `phase2` becomes one new commit on top
  of `final-submission` (`a33f132`). The branch moves forward, so no force-push is needed.
- **Rejected:** fast-forwarding `final-submission` to `phase2`: git allows it, but it would put the internal files
  (governance files, planning, strategy PDFs, browser captures) on the branch the judges read.
- **Tradeoff:** `final-submission` holds the complete work as content, not the development history; `phase2` keeps that.

## W20 (12 Dec, after the freeze, branch `p2/REPORTFINAL`): the report gets named authors, an introduction, a conclusion and a committed PDF
- **Choice:** at a team member's request (12 Dec) the Phase 2 report is finalised on `phase2`. It names its five
  authors and SMU (the members and the affiliation confirmed by the same member), adds an introduction with related
  work and a table of terms, a table that answers the brief's evaluation metrics in one place, a table of the grids,
  a deliverables table and a conclusion. Every section was read against the ledger, the result files and the code,
  and corrected where it was wrong, vague or repeated. `docs/figures/console_situation.png` is regenerated with
  `video/console_walk.py --figure`, so the report, the extended report and the deck source show the console as it is
  now (W11). The built report is committed as `submission/Project_Report.pdf` (W17's place for
  finished files), which replaces D6 (W9) for the report only.
- **Rejected:** keeping "anonymous" authors (a project report names its team; the brief does not ask for anonymity);
  importing the extra robustness sections of the branch `final-submission` (their result files and ledger rows are
  not on `phase2`, so invariant 6 and I2 would be broken); an uncommitted PDF (a reader of the repository would
  need a TeX installation to read the report).
- **Tradeoff:** the committed PDF must be rebuilt and copied after every change to `report/` (the comment at the top of
  `report/main.tex` says so). The report of the submission tags and any copy already uploaded keep the older text. The
  report is longer than before; the brief states no page limit.

## W21 (12 Dec, after the freeze, branch `p2/ROBUST`): the robust-balance study enters the report
- **Choice:** at a team member's request the study of protocol 17 (theft, wrong customer maps and the robust balance)
  is brought from the branch `final-submission`: its scripts, protocol and result files, the report subsection, table
  and figure, and ledger rows P17-01 to P17-08. The committed files are the stamped ones of W17 (branch
  `zeineb`); a second full run here, from `2383354`, gave equal values on all networks. P17-01 to P17-08 state the same
  results as PAPER-01 to PAPER-09, for the report. This replaces the rejection in W20, whose reason was that the evidence was not on `phase2`.
- **Rejected:** merging `final-submission` (it has its own history and lacks files that `phase2` keeps); putting the robust
  balance in the console or the policy (no unused grid is left to confirm it, I3; the detector is frozen); reporting it
  without its price.
- **Tradeoff:** the report states the limits beside the result: more abstention, four grids on which version 1 had been
  run before, one grid above the fault-free limit, and a protocol that entered git with its first results. One
  of its two event seeds had been used once before, by protocol 06 on the development grid, and never on these four grids.

## W22 (12 Dec, after the freeze, branch `p2/ROBUST`): the repository is cleaned and the README rewritten
- **Choice:** at a team member's request, files that no reader needs leave the tree: `.playwright-mcp/` (85 browser-tool
  dumps) and two links to a skill folder inside a local `.venv`, which are broken in every clone. `.gitignore` keeps them
  out. The two loose strategy PDFs move to `docs/process/strategy/` with plain names (the gap audit left with W18). The README is
  rewritten for a first-time reader: what it is, how it works, results with what is not met, what is built, quickstart,
  reproduction, map, limits, team.
- **Rejected:** moving or deleting the root files GAPS, PLAN, PROGRESS, DECISIONS, AGENTS and SKILLS (CLAUDE.md fixes their
  place; the README names them as internal, and the judge export leaves them out); deleting dated records or result
  files (they are the evidence); rewriting history to shrink the repository (I8).
- **Tradeoff:** the removed files stay in the git history. Dated records still name the old paths of the PDFs.

## W23 (12 Dec, after the freeze, branch `p2/ROBUST`): the business section is extended and the society memberships are stated
- **Choice:** at a team member's request the report's business section says who pays, what the alternatives are, the cost
  per customer, the break-even in avoided crew visits, what is not counted, a pilot with a stop after each step, and what
  could sink it. All prices are in dinars; the meter price (a European retail price, converted) is checked against two
  meters sold in Tunisia (`docs/process/business_sources.md`). The membership section names one member (PES and IES).
- **Rejected:** a positive return on investment (nobody knows how many needless visits STEG makes today); counting
  recovered sales or theft recovery; replacing the stamped meter price by the Tunisian ones (it would change a frozen
  result for a price that does not move the conclusion: operator time dominates the recurring cost).
- **Tradeoff:** the pay model is a proposal that no utility has seen (W24 replaces the first one).

## W24 (12 Dec, after the freeze, at a team member's request): SHAHID is sold as a subscription
- **Choice:** a managed service: 10000 TND setup per district and 10 TND per substation and month. The price sits between our
  direct cost and what it saves: two engineers are covered from the third district, and the subscription equals one to four
  avoided visits per substation and year (`docs/BUSINESS_CASE.md` section 8). The code stays MIT; the utility pays for connection, hosting, calibration and support.
- **Rejected:** a price per alert or per verdict (we would earn from false alarms); a fee on households; a closed licence (the
  repository is public under MIT, and a public utility avoids lock-in); a share of the savings (nobody measures them today).
- **Tradeoff:** the price and the team size are our assumptions, marked as a proposal. The plan depends on one buyer first.
- **Also:** the IEEE account page that proves the PES and IES memberships is in `submission/` and is the report's last figure.
