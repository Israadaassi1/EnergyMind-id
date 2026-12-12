# SHAHID Phase 2 status (gate G0)

## Status at Thu 3 Dec 2026, afternoon (dated update; the sections below stay as written)

Written for: the team lead and any session that resumes the work. Internal; not scanned by `check_numbers`.
Every result named in this file is SIMULATED on SimBench. Nothing below is pushed (I8: the team lead pushes).

| Task | State | Where |
|---|---|---|
| SEAM runtime-hook registry | merged (`115bd0f`, follow-ups `8ba50de`, `c99faf5`): `shahid/runtime_hooks.py`, `configs/runtime_routes.yaml` (P-planned-work, HUMAN, inform only), optional console lanes Planned work and Runtime flags; with no trigger every stored day is byte-identical | `phase2` |
| T42 outbox at runtime (RM-K36) | merged (`480851c`) after a full run_all PASS: one ticket per routed verdict and escalated re-check, only with an outbox folder; never under `results/`; no ticket for withheld verdicts, watches or flags | `phase2` |
| T44 drift flag (RM-A16) | merged (`44202c7`) after one fix round: the first gate failed because the test asserted that a drifting meter is named, the opposite of P12-03/P12-05; the orchestrator changed the test input to under-reporting on a large meter (named, as protocol 12 detects it) and compared lanes without chain fields; hook code unchanged; then full run_all PASS. On the test world the flag also names many fault-free meters (LIMITATIONS item 17) | `phase2` |
| T43 value rules and planned-work route (D-VIII-corr, RM-K24) | merged (`6ec1525`) after a full run_all PASS with T42 and T44 present: V1 and V2 flags from the declared error of `configs/defaults.yaml`, V3 and V4 not checkable (always abstain), announced planned work goes to P-planned-work | `phase2` |
| DOCS1 documents follow T42-T44 and the fallback | merged (`5cc6131`), documents-only checks PASS: BRIEF_COVERAGE, ACTION_CATALOGUE H2, LIMITATIONS 17 and new 34, INTEGRATION, ui/README, demo script, guide g3; no number added. Not applied (code files, would need a full gate): the optional captions in `ui/panels/queues.py` and two `shortcut:` docstrings | `phase2` |
| VIDEO (I-01, B-D.5) | merged (`e42a327`) after a full run_all and a one-line V9 fix: chunked scene render under a free-space watcher, glyph labels built once, console walk on the current console, silent console fallback built and checked frame by frame. Copy of the fallback and the probe records: `C:\Study\shahid-video-backup\` | `phase2` |
| Phase 3 independent review | done over `9782425..phase2`: one blocker (a planned-work route could replace a communication verdict's re-check, I5) and one major (hooks editing arguments in place passed the guards), both fixed in SEAMFIX, merged (`2f99cc5`) after a full run_all PASS; open minors listed in `results/local/parallel/RUN_REPORT.md` | `phase2` |
| FOLLOWUP (review minors) | merged (`8883fa5`) after a full run_all PASS: the verdict schema now accepts the `witness` and `integrity_violation` keys of every stored replay record (all 142 failed it before; a new test validates them); runtime stamped; REPRODUCE tradeoff note | `phase2` |
| Short-cut render | **stopped** 16:44 at the 6 GB floor in the 240p scene step (`SIdeaShort` beat 1 chunk 0 drew 0 frames, peak 3.3 GB). The page file is allocated at 8.7 GB until a reboot, so C: shows 6.0 GB free. The console take overran every beat at the task's below-normal priority and fitted at normal priority. Needs: a reboot or 2 GB or more freed, then the task at normal priority (team lead). Superseded Fri 4 Dec: rendered, see the W7 row below | main checkout `video/build/` |
| T46 read-only refit check (I-06) | merged in the evening after a full run_all PASS: `python -m shahid.refit_check` refits detector v1 into `results/local/refit/` and equals the stored fitted values exactly on the reference laptop; thresholds not re-selected | `phase2` |
| REPORT wording (audit I-09, I-15) | merged at night after the documents-only checks PASS: report sections 01, 04, 06, 08b, 10 and the deck now say three simulated nodes exchange the bulletin through a coordinator on a shared folder (no network transport); the changes table names live-injected simulated days and the unbuilt failure signatures. No number added | `phase2` |
| MINORS (review minors left for the team lead) | merged at night after a full run_all PASS (679 passed) and a documents follow-up: the T44 flag reads only readings arrived by 00:00 (no look-ahead; its at_interval 0 and log position are now true). The hook-route guard is narrowed, not closed in every way: a closed key set, HUMAN only, the schema's queues and urgencies, and a word list that catches the named acts only (dispatch, disconnection, automatic closure). Still open: the stored days' weekly R1/R2 review reads late readings (needs a restamp); a read-only rerun gave the same findings on every committed scenario; disclosed in LIMITATIONS 17 and A-MH-REVIEW | `phase2` |
| REVIEW2 (second independent review, 3a17cce..1b061ca) | no blocker; one major fixed: a hook route could replace the watch or R4 route of a communication verdict and drop its re-check (I5); the seam now protects every route of a COMMS_FAILURE verdict. Minors fixed: hook routes never use the provisional or comms lane; day hooks get read-only copies; a day is stamped with the runtime its hooks used; the refit command writes only in results/local or outside the repository; the detector card cites the refit's log entry; the meter-health look-ahead check is now a test (`tests/test_meter_health_lookahead.py`). Merged Fri 4 Dec after a full run_all PASS (694 passed). The route text check is still a word list | `phase2` |
| VIDEOFIX (W7 render of 4 Dec) | merged (`d2a814d`) after a full run_all PASS (699 passed) and a docs-only follow-up: the count-up labels (`LiveText`) left stray digits on screen until the end of each play; dropped glyphs are now transparent. The seams check passes keyframe noise and still fails stray glyphs. The 240p clips of 4 Dec still carry the stray digits; the render queue has to run again (`video/QUEUE.md`, "Render of 4 Dec") | `phase2` |
| W7 short cut render, CACHEWARM | the queue reran Fri 4 Dec: 240p and full HD passed `seams`, `assemble` wrote the short cut (Full HD, 2:55, -16.1 LUFS, subtitles burnt in; copy in `C:\Study\shahid-video-backup\short_4dec\`). Its frames showed the results header running into the SIMULATED tag; CACHEWARM (merged `64a0578`, full run_all PASS, 701 passed) scales such a header to fit and shares the text cache between qualities (a cold cache had stopped the first full-HD run at the disk floor). The results scene was rendered again and the cut assembled. A check of every subtitle against the picture then found two faults, fixed in SUBFIT (merged `3b06b0a`, full run_all PASS, 705 passed): a subtitle line ran into the M bar's label (balanced wrap), and the fast-approval caption covered the log in the tamper test (it now ends there; the overlays are redrawn over the kept take). The silent fallback had the same caption fault; FALLBACKFIX (merged `3934fc3`, full run_all PASS) redrew it. Still open: the explainer in `docs/media/` (29 Nov, the copy linked from the README) still has the old wrap: the cue "From their own history, the silent customers should use M:" leaves "M:" alone on a second line over the M bar's "expected" label (about 0:21). Its results header is clear of the tag. No plain copy is kept, so a fix is a rebuild (team lead's call; command and order in the run report). Sat 5 Dec: rebuilt after a restart freed space; its frames showed the items card at the frame's edge with the promise line through its labels, in the short cut too. CARDFIX (merged `6d0f9b2`, full run_all PASS, 706 passed) fixed the card; both cuts were assembled again. EXPLAINER (merged `ec07c84`, full run_all PASS, 707 passed) puts the rebuilt explainer in `docs/media/`, takes the deck still again and ends the loop and poster at the verdict | `phase2` |
| REVIEW3 (review of REVIEW2) | no blocker, no major; minors fixed and merged Fri 4 Dec after a full run_all PASS (695 passed): hooks get copies of inputs and ctx too; a runtime switched off by an empty argument is stamped as off; the meter-health look-ahead test compares full findings, checks every reviewed week and no longer depends on test order; two tests no longer vacuous or brittle; ACTION_CATALOGUE and ui/README say a hook route may replace the watch of a non-communication group (it then goes to a person). The suite ran slower than the run before (not investigated) | `phase2` |
| CI | not run: nothing pushed since `d8efb92`; the CIFIX change is what should turn it green | origin |

## Status at Wed 2 Dec 2026, night (dated update; the sections below stay as written)

Written for: the team lead and any session that resumes the work. Internal; not scanned by `check_numbers`.
Every result named in this file is SIMULATED on SimBench. Scope of the night run: `docs/process/strategy/gap_audit_2026-12-02.pdf`.

| Task | State | Where |
|---|---|---|
| T39 export polish | merged (`a0aff9d`); the afternoon row above said running | `phase2` |
| T40 live injection, T41 three-node exchange | merged (`d94c20d`, `7e255eb`), each after a full run_all PASS | `phase2` |
| T36 documents sweep, T37 goal coverage | merged 1 Dec (`52ad0ca`, `3dde46d`); the 1 Dec midday row dated them 5/6 Dec | `phase2` |
| CIFIX (audit I-02, I-16, I-19) | merged (`c41b74e`) after a full run_all PASS without the reference flag: golden power-flow digests and the bit-identical live-day check run only where `SHAHID_REFERENCE_MACHINE=1`; floats compared to a relative tolerance elsewhere; POSIX path in `tradeoff.json` generation; CLAUDE.md quotes no test count | `phase2`; CI green waits for the team lead's push |
| Disclosures I-05, I-07, rewords I-13 | merged (`434cfa5`): LIMITATIONS item 33, detector card and METHOD say `t_df` and `prior_comms` are set by hand, the multipliers use a normal quantile, `gap_acf1` uses more than the training weeks (no number quoted: no ledger row); README no longer promises a finished demo video; READ_ME_FIRST points to the coverage table instead of quoting its totals | `phase2` |
| T42 outbox, T43 value rules and H2 mask, T44 drift flag | next, in parallel worktrees behind a registry seam; built and tested, no new rates | — |

## Status at Wed 2 Dec 2026, afternoon (dated update; the sections below stay as written)

Written for: the team lead and any session that resumes the work. Internal; not scanned by `check_numbers`.
Every result named in this file is SIMULATED on SimBench.

| Task | State | Where |
|---|---|---|
| Sentinel on `d8efb92` | full `run_all.sh baseline` PASS: V1 503 passed, 3 skipped, 2 xfailed; V2-V10 exit 0 | `phase2` |
| G4 ledger provenance | corrected (team lead, 2 Dec): 24 config-hash cells and 2 commit cells now show their files' stamps; only those cells changed; dated note in the ledger; V2, V3 PASS | `phase2` `488a8c3` |
| Tag `phase2-numbers` | created locally on `a7da254` (team lead, 2 Dec); not pushed (I8: the team lead pushes) | local |
| `%TEMP%` cleanup | done (team lead, 2 Dec): three old session scratchpads and the T17/walk/figure/G3-delta copies; C: free 6.4 -> 15.6 GB | — |
| T39 export polish (G5 item) | on branch: the export keeps `docs/process/phase2_candidates.md` (cited by protocol 01, CP10 and RESULTS.md) and its READ_ME_FIRST says that protocols and dated records name left-out planning files; QUEUE.md, a build.py comment and pyproject.toml stop naming internal files; fast checks V2, V3, V7, V10 PASS; full run_all running | `p2/T39` |
| WP-10 video | **blocked**: the Manim scenes step grows the render process's native memory by about 20 MB/s for as long as it draws (scales with the drawn content; released at exit), so `SIdeaShort` never finishes and C: falls with it; no scene render has ever finished in the pinned video environment. Next: an environment A/B (locked stack against an older Manim), else one Scene per beat. Decision (team lead, 2 Dec): render the short cut, then the summary cut; the summary is the submitted demo video | `video/`, `docs/process/SESSION_LOG.md` 2 Dec |

## Status at Tue 1 Dec 2026, night (dated update; the sections below stay as written)

Written for: the team lead and any session that resumes the work. Internal; not scanned by `check_numbers`.

| Task | State | Where |
|---|---|---|
| T38 video and talk sync | merged (`5648d3f`) after a full run_all PASS: narration and cuts say "evidence strength" and "no ticket on its own"; the video's console capture waits for a loaded page (untested until WP-10); talk re-timed to 4:49 (11 s buffer; slide 8 42 s) | `phase2` |
| T17 judge-facing export (D8) | merged (`0610012`): whitelist with READ_ME_FIRST, report/, pitch/, schemas/ and the cited scientific records; `--build` makes a local one-commit export with a generated LEVEL 4 baseline; the export's quickstart passed (501 tests). Not published: the team lead decides | `phase2` |
| G4 ledger provenance | 24 config-hash cells (P13-01..05, BUS-01..07, BIZ-01..12) and 2 commit cells (DEMO-01, EXP-03) differ from their stamps; values unchanged; awaiting the team lead's OK to correct frozen rows | `docs/CLAIMS_LEDGER.md` |

## Status at Tue 1 Dec 2026, midday (dated update; the sections below stay as written)

Written for: the team lead and any session that resumes the work. Internal; not scanned by `check_numbers`.
Every result named in this file is SIMULATED on SimBench.

| Task | State | Where |
|---|---|---|
| T26 console truth, T27 witness check, T32 bulletin schema | merged (`54698d4`, `eefab75`, `e8089bd`), each after a full run_all PASS; documents followed | `phase2` |
| T28, T30, T35, T31, T29, T33, T34 | merged 1 Dec (`6408175`, `ac31066`, `ca067b9`, `84f285c`, `bcfc897`, `d0e447d`, `10b2f6f`), each after a full run_all PASS; documents followed | `phase2` |
| New ledger rows | 14 additive, development-only (TRD-01..06, P13-06..09, EXP-04, P15-01..03); 225 freeze rows unchanged, P2D-10 wording corrected (team lead, 1 Dec); delta G3 review PASS WITH FIXES, fixes merged (`docs/process/reviews/G3delta.md`, `ca3460a`) | `docs/CLAIMS_LEDGER.md` |
| T36 documents sweep, T37 goal coverage, console walk and figure | merged 1 Dec (`52ad0ca`, `3dde46d`, `97b0ba6`) | `phase2` |
| Delta G3 review | held 1 Dec (planned Fri 4 Dec): PASS WITH FIXES, no blocker; fixes merged | `docs/process/reviews/G3delta.md` |
| T36 documents sweep, T37 goal coverage and final walk | Sat 5 / Sun 6 Dec | — |

Decisions (team lead, 1 Dec): additive rows until Thu 3 Dec; v1_2m is the product profile in the report and deck;
protocol 15 explanation metric (T33) below the cut line; merged worktrees removed (`docs/process/SESSION_LOG.md`).

## Status at Sun 29 Nov 2026, 19:00 (dated update; the sections below stay as written)

Written for: the team lead and any session that resumes the work. Internal; not scanned by `check_numbers`.
Every result named in this file is SIMULATED on SimBench.

| Task | State | Where |
|---|---|---|
| T04 restamp, T14 demo truth, T15 disclosures, T16 property tests, T18 re-check fix, T19 bonus table | merged (`3429c96`, `b4babe8`, `279532f`, `5a94898`, `a2fed6d`, `76915fb`), each after a full run_all PASS | `phase2` |
| Numbers | final for G3: check_numbers LEVEL 1-3 0 unmatched (9031 document numbers, 2005 ledger values), LEVEL 4 0 new; CHK-01 regenerated | `phase2` at `e9f4f92` |
| People study (T12) | cut 29 Nov (team lead) | `docs/LIMITATIONS.md` item 32 |
| Fresh-clone record, G3 dry run | running / next | — |
| G3 numbers freeze | **approved 29 Nov** (review `docs/process/reviews/G3.md`); numbers frozen at `a7da254` | — |

## Status at Sun 29 Nov 2026, 13:15 (dated update; the sections below stay as written)

Written for: the team lead and any session that resumes the work. Internal; not scanned by `check_numbers`.

| Task | State | Where |
|---|---|---|
| T04 restamp | stopped at 10:54 in step 38 (killed from outside); resumed hidden at 12:23 as `SHAHID_restamp_T04b`, step 38 of 59 running | `p2/T04`; `docs/process/SESSION_LOG.md` 29 Nov midday |
| T15 disclosures, T16 policy property tests | merged (`279532f`, `5a94898`) | `phase2` |
| People study (T12) | cut 29 Nov (team lead), recorded (`fe349e6`) | `docs/LIMITATIONS.md` item 32 |
| T14 demo truth (with T02's display rule) | code done; waits for the T04 merge, then one demo regeneration and a full run_all | `p2/T14` |
| T18 re-check fix (protocol 11 addendum E) | in progress; merge by Wed 2 Dec 20:00 | `p2/T18` |
| T19 bonus table, an estimate on every line | in progress; `business_model` rerun after the T04 merge | `p2/T19` |
| G3 numbers freeze | Thu 3 Dec 20:00; after T04, T14, T18 and T19 | — |

## Status at Sun 29 Nov 2026, 10:30 (dated update; the G0 report below stays as written)

Written for: the team lead and any session that resumes the work. Internal; not scanned by `check_numbers`.

| Task | State | Where |
|---|---|---|
| T01 policy v1.2, T03 judge repo, T05 tables, T06 meter health, T07 sharing/poisoning, T08 business, T09 report source, T11 pitch kit (Markdown), T13 judge path | merged | `phase2` |
| G3C checker, T10 video (light part), G3D documents sweep, T04L ledger commit tool, T11B Beamer deck | merged 29 Nov after each full `run_all` passed (`6deefac`, `6c44765`, `a8bff8a`, `ee222f4`, `f869fd9`); follow-ups `dd6bb09` (53,000 traced to BIZ-07) and `f5258ef` (deck.tex checked) | `phase2` |
| T04 restamp | running, step 38 of 59 (scheduled task `SHAHID_restamp_T04`); stopped once at step 27 (cache built only at step 29), resumed without a code edit; the step order is fixed after the run | `p2/T04`, log in the 26 Nov scratchpad queue |
| T02 console ">0.999" | approved (`d85d484`); waits for the T04 merge, then regenerated demo logs and its full check | `p2/T02` |
| T10 heavy part | voice, scenes, capture, assembly queued (`video/QUEUE.md`); decisions D6, D7 open | team lead |
| T12 people study (promise 2) | not started: needs human recruiting, answers by Wed 2 Dec per the plan, else cut | team lead |
| G3 numbers freeze | dry run done 28 Nov: no blocker; real gate after the restamp and the T04 and T02 merges | Thu 3 Dec 20:00 |

After the restamp:
1. Read `compare --base 9c990cf`.
2. Commit the results on `p2/T04`, then the step-order fix and its test.
3. Merge T04; rerun `business_model` on `phase2` code (business.json gained BIZ-07 after 9c990cf).
4. Run `ledger_commits --write --allow-flags`, then `check_numbers`.
5. Finish T02 (merge `phase2` into it, regenerate the demo logs, full check, merge).
6. Refresh the guide.
7. Run G3.

Review records: `docs/process/reviews/`.

---

Written for: the team lead, who approves gate G0, and for any later session that resumes the work.
Date: Tue 24 Nov 2026 (Africa/Tunis). Branch read: `israa/phase2-implementation` at `3e3ee97`.
Phase 0 was read-and-run only. No project file changed, except this report.

This is an internal process document. It is not a deliverable, and `check_numbers` does not scan it.
Every count below is an audit observation. Each one carries the command that produced it (section 11).

**Gate G0: approved by the team lead on 24 Nov 2026.** All five evaluators passed Haiku re-verification of every cited
command (108 commands; one superseded by a cleanup, section 10). One check stays open: the headline held-out
reproduction did not complete (section 4). G0 passes when you approve this report; the questions in section 9
shape the plan at G1.

---

## 1. Summary

The code base is substantial, tested and deterministic. Its Phase 2 science is mostly done. Its
deliverables and its proof chain are not. In order of weight:

1. **A safety defect is live in a shipped demo.** Finding F30 is confirmed. The frozen detector's
   likelihood ratio favours "communication failure" far in the tails. In the `feeder_outage` replay, a real
   38-meter outage is called a communication failure at 0.999 and routed to the automatic rule R3. The
   8-hour re-check that should catch it is not executed anywhere in product code. Together these break the
   spirit of invariant I5 on the exact scenario a judge would click.
2. **The proof chain from Phase 1 is broken.** The repository history starts on 14 Nov with a bulk import.
   None of the commits cited by result stamps and the claims ledger exists here, so `check_numbers`
   fails its commit level. "Protocol committed before its run" (I3) cannot be shown from git for any
   protocol. The code behind 23 ledger rows
   (cadence and Tunisia studies) is not in the repository.
3. **The repository the judges see does not work as documented.** The project sits one folder below the git
   root. The CI workflow can therefore never run, and every README command fails from the root. The console
   needs streamlit, which the lock file omits. It crashes at start-up on Python 3.13 with streamlit 1.50.
4. **The Phase 2 deliverables are mostly drafts.** There is no Phase 2 report PDF, no slide file, no console
   video cut and no recorded demo fallback. A Markdown extended report and a deck outline exist.
5. **Two Phase 1 commitments are now at risk.** The submitted proposal (the 10-page repo PDF, confirmed
   by you on 24 Nov) promises operator load of at most 1.93 human items per transformer-day, against 4.15
   today. Its contribution 5 claims "protocols committed before each confirmatory run", which the lost
   history can no longer show. "Table XVII" exists only in the 13 Oct draft and is not a commitment.

What works today, in a clean clone on Python 3.11.14: the full test suite, `check_tables`, the demo
(identical across runs apart from its date stamp), the quick reproduce check and the console with the
pinned streamlit. The headline held-out evaluation was not reproduced in Phase 0 (section 4); it must be
before the numbers freeze on 3 Dec.

---

## 2. Baseline commit and history (evaluator 0.1)

| Fact | Evidence |
|---|---|
| 4 commits, all 14 or 17 Nov 2026; 0 tags | `git log --all`, `git tag -l` (0.1-C01) |
| No commit equals the 15 Oct submitted state. `98971fc` is the bulk import of the Phase 1 tree (530 files) | 0.1-C01, 0.1-C12 |
| Result stamps run from 5 Oct to 14 Oct 2026, Python 3.11.7 on Windows | `results/**/*.json` stamp fields (0.1-C03, 0.1-C04) |
| `check_numbers` LEVEL 4: 44 ledger commits and 45 stamp commits missing, 0 found. Evaluator 0.1's wider regex finds 53 distinct cited hashes; none resolves | `python -m shahid.check_numbers` exit 1; `git cat-file -t` exit 128 (0.1-C02, 0.1-C05) |
| The submitted commit hash is recorded nowhere | searched stamps, ledger, docs |
| The CI workflow itself states that "cited commits must resolve", which therefore fails | `.github/workflows/tests.yml:23` |
| Downloads zips are the 4 Oct prototype, not the Phase 1 tree (0 of 126 paths match `98971fc`) | `unzip -l`, in-memory comparison (0.1 section 3) |

**Proposal versions.**

| File | Date | Pages | Status |
|---|---|---|---|
| repo `SHAHID_Phase1_Proposal.pdf` | checked out 14 Nov | 10 | **the submitted proposal** (confirmed by the team lead, 24 Nov). Built from `proposal/sections/*.tex`, which match it. Frozen under invariant I1 |
| Downloads `SHAHID_Phase1_Proposal.pdf` | 15 Oct 14:59 | 9 | an earlier build: different abstract and contribution 1, 4-decimal numbers, no TND floors. Not a commitment |
| Downloads `PROPOSAL.pdf` | 13 Oct | 14 | draft with 6 "[TEAM: ...]" placeholders; the only file with Table XVII |

**Proposed baseline tag** (not created): `phase1-import` on `98971fc`. It proves only that this is the
Phase 1 working tree as imported on 14 Nov, including the submitted proposal PDF and its LaTeX source.
The Evaluator 0.1 conclusion that the repo PDF was a later rebuild is withdrawn: file dates in the
working tree are checkout dates, and the team lead confirmed the repo PDF as the submitted one. A tag named `phase1-submitted` would overstate what the commit proves.

## 3. Change map

| Range | What changed |
|---|---|
| `655eff1` | 1-line root README |
| `98971fc` | the whole Phase 1 tree, imported in one commit |
| `240f646` | merge of the root README only |
| `3e3ee97` (HEAD) | 11 files, all under `docs/phase2/` (audit, roadmap, protocol drafts, deck outline, STEG letter, prices draft) |
| working tree | 2 untracked PDFs (the 19 Nov audit and the 22 Nov roadmap exports). No tracked file modified |

Code, results and dataset are identical to `98971fc`. **Nothing has been implemented since the Phase 1
submission.** The Phase 2 protocols p1 to p8 were all run on 14 Oct, before it, according to their stamps.

**Branches.** `main` = `240f646`. `israa/phase2-planning` and `israa/phase2-implementation` both equal
`3e3ee97`, locally and on origin. Branches `cadence-study` (`6853c6e`) and `tunisia-study` (`3ab24b8`) are
cited by 23 ledger rows but exist nowhere. `shahid/cadence.py` and `shahid/tunisia.py` are missing; their
7 result files are tracked, so their numbers can be read but not regenerated (0.1-C06, 0.1-C17 to 0.1-C20).

**Gitignored inputs.** `cache/`, `data/`, `dataset/**/truth/`, `results/records/*__groups.parquet` and
`results/p2/cache/` hold no tracked file. `cp10` and `classifier_study` need the groups files regenerated.
The console needs none of them (0.5-C41).

## 4. Run results (evaluator 0.2)

Environment: a fresh Python 3.11.14 virtual environment built with uv from `requirements.lock`,
`requirements-dev.txt` and `streamlit==1.65.0` in 622 s. The machine itself has only Python 3.13.5.
Two copies were used, both outside the repository: a clean `git clone` (the judge's view, no gitignored
files) and a copy of the working tree including `cache/` and `data/`. `PYTHONIOENCODING=utf8` was set, as
in CI.

| Command | Clean clone | Working-tree copy | Notes |
|---|---|---|---|
| `python -m pytest -q` | **64 passed**, 0 skipped, 20 warnings, 264 s (0.2-C11) | 64 passed, 20 warnings, 158 s | no test needs the gitignored files; the clean run creates `cache/` and `data/` itself, hence the slower time. Slowest: two `test_phase2` tests (69 s, 61 s) and `test_smoke_runs` (35 s). Warnings: empty-slice means in `shahid/detect.py:85,90`, a pandas `observed=False` deprecation in `shahid/demo_day.py:114` |
| `python -m shahid.check_numbers` | **exit 1**, 7 s | exit 1 | LEVELs 1 to 3 pass (6675 document numbers, 1162 ledger numbers, 1092 roundings, 0 unmatched). LEVEL 4 fails: 44 ledger and 45 stamp commits missing, 0 found |
| `python -m shahid.check_tables` | **exit 0** | exit 0 | 7 tables, 205 numbers, 0 unmatched |
| `python -m shahid.demo` | **exit 0**, 29 s | exit 0, 17 s | 340 events: 200 decided correctly, 139 abstained, 1 decided wrongly (0.2-C08). Two runs, the working copy and the committed file agree on every value except the stamp |
| `python -m shahid.verify_repro` (quick) | **ALL IDENTICAL**, 418 s | not run | 10 files and datasets compared. It reruns in place, it does not clone, and it rewrites tracked result files (0.2-C10) |
| `python -m shahid.verify_repro --long` | **partial: 2 of 4 stages identical** | not run | `cp5_compare` (1166 s, documented 518 s) and `cp6_sweep nominal` (577 s) reproduced identically. The held-out evaluation `cp7_heldout` and `leak_audit` were **not reproduced**: the first attempt hit a 60-minute timeout, a 12-worker attempt ran out of memory, and a 4-worker attempt was stopped before it finished. The documented 30 minutes is not achievable on this machine |
| `streamlit run ui/app.py --server.headless true` | **serves** | serves | HTTP 200 on `/` and on `/_stcore/health` within 2 s, no error in the log (orchestrator rerun in the working-tree copy). The startup log lists a network and an external URL: it binds to all interfaces, so the console is reachable from the local network during a demo |
| every view under `streamlit.testing.v1.AppTest` | **209 of 209 without exception** | not run | 8 scenarios, 7 views plus the dashboard, operator, presentation and evaluation modes, start and end cursors; slowest render 6.3 s |
| README quickstart from the git root | **fails** | | `requirements.lock` is not at the root, and `pytest` collected there stops with 12 collection errors (0.2-C06, 0.2-C07) |

**What this means.** On Python 3.11 with the pinned streamlit, a clean clone installs, passes its tests,
runs the demo and the console, and reproduces the quick check; everything rerun was deterministic. Three
things fail: the commit level of `check_numbers`, the headline held-out reproduction (not completed), and
the test suite after the reproduce check has run, because that check rewrites a ledger-cited file (section
7, finding 5a). Running the demo also rewrites the stamps of tracked result files, so a live demo dirties
the working tree, though no number changes. The console fails on the machine's own Python
3.13 with streamlit 1.50 (section 7, finding 4).

## 5. Protocols (evaluator 0.3)

**Ordering is unprovable from this repository.** Every protocol states only a date ("Registered
2026-10-14"), with no time and no commit. Every result-stamp commit is absent from git (0.3-C01, 0.3-C03,
0.3-C04). The only ordering evidence is the stamp clock inside the result files: all development stamps on
14 Oct fall between 08:54 and 09:08, and the confirmatory run is stamped 11:06:44 (0.3-C05, 0.3-C06). That
is consistent with "frozen before confirmatory", but it is written by the same code and cannot be verified.
Protocol 05 promises a freeze hash in the result file; `results/p2/confirm.json` holds none (0.3-C02).

| Protocol | Result and stamp (14 Oct) | Ordering | Ledger rows | Kind | Status |
|---|---|---|---|---|---|
| 00 common frame | none | claimed only | none | frame | done |
| 01 size prior | `results/p1/` 08:54 | claimed only | P2D-01, P2D-02 | development | done, negative; never run confirmatory |
| 02 evidence v2 | `results/p2/v2_*` 08:59, 09:07 | claimed only | P2D-06, P2D-07, P2C-05 | dev + confirm | done; hypotheses S1, S2 not supported |
| 03 feeder split | `results/p5/` 08:58 | claimed only; addendum after dev | P2D-04, P2D-05, P2C-02, P2C-03 | dev + confirm | done; H5a supported |
| 04 prior + split | `results/p5/p15_*` 08:59 | claimed only | P2D-03 | development | done; infeasible, dropped |
| 05 confirmatory batch | `results/p2/confirm.json` 11:06 | claimed only; no freeze hash | P2C-01 to P2C-06 | confirmatory, run once | done |
| 06 single meter | `results/p3/` 09:01 | claimed only | P2D-08, P2C-06 | dev + confirm | done; H3 not supported |
| 07a reliability | `results/p7/reliability.json` 09:03 | claimed only | P2D-09 | descriptive | done |
| 07b people study | answer key and blank booklets only | unprovable | none | people | registered only; 0 participants |
| 08 shared learning | `results/p8/shared.json` 09:08 | claimed only | P2D-10 | proof of concept | done |
| 10 literature | `docs/literature/` | unprovable | none | n/a | done |
| drafts 11, 12 (`docs/phase2/10_PROTOCOL_DRAFTS.md`) | none | n/a | none | draft | not registered |

`docs/RESULTS.md`, `METHOD.md` and `LIMITATIONS.md` cite none of the Phase 2 protocols. Only
`EXTENDED_REPORT.md` and two README rows do (0.3-C17).

**Grid ledger** (SimBench LV, scenario 0).

| Grid | Role | Untouched? |
|---|---|---|
| semiurb5 | development and all selection | no |
| urban6 | held-out (CP7); later reused by p8, 07a, cadence, Tunisia | no |
| rural3 | Phase 1 "untouched, run once"; later reused | no |
| rural2 | Phase 2 confirmatory, primary | **spent** |
| semiurb4 | Phase 2 confirmatory, secondary; also the fixture of two test files | **spent** |
| rural1 | 13 loads; declared too small by protocol 00 | untouched, but unusable |
| scenario 1 and 2 variants | network facts only | untouched by the detector, but share topology with spent grids |

**Consequence for Phase 2.** No usable untouched grid remains (0.3-C09 to 0.3-C15, 0.3-C21). Any change
to the detector, including a fix for F30, can be confirmed only on scenario-1 variants. It must then be
labelled "scenario-1 variant of an examined grid", or reported as development-only (invariant I3).

**Leakage.** No sign of a held-out or confirmatory grid used for selection (0.3-C11, 0.3-C20).
`tests/test_no_leak.py` covers only detector version 1 on one smoke world. It does not cover `detect_v2`,
the p1, p3 or p5 study code, or the console's Trust view, which reads simulated truth (0.5-C30, 0.5-C31).

## 6. Coverage matrix (evaluator 0.4)

63 scored rows: **2 DONE+VERIFIED, 47 PARTIAL, 10 MISSING, 4 HUMAN-ONLY.** "DONE+VERIFIED" needs a
stamped result or a passing test; anything checked only by reading is at most PARTIAL. Effort: S at most
half a day, M at most 2 days, L more than 2 days. Points are rough estimates of what is at stake.

### 6.1 Brief Phase 2 deliverables

| Item | Status | Evidence | Missing | Effort | Points | Risk |
|---|---|---|---|---|---|---|
| Report: complete workflow | PARTIAL | `docs/EXTENDED_REPORT.md:201` | PDF/LaTeX report; Phase 2 content | M | Deliverables | med |
| Report: escalation logic | PARTIAL | `EXTENDED_REPORT.md:219`; `configs/escalation.yaml` | gate and re-check not executed; no H0 to H6 mapping | M | Technical, Deliverables | med |
| Report: collective-defence design | PARTIAL | `EXTENDED_REPORT.md:245`; `shahid/p8_shared.py`; P2D-10 | sharing-protocol spec; poisoning test | M | Technical | low |
| Repo: full solution code | PARTIAL | `shahid/`, `tests/` | nested root; CI never runs | S | Deliverables | med |
| Repo: trained models | PARTIAL | `results/detector_params.json`, `results/iforest.json` | no `models/`, no loader, hash or model card | S | Deliverables | low |
| Repo: application files | PARTIAL | `ui/` (8 panels), UI tests | replay only; streamlit not in the lock | M | Prototype | med |
| Demo video | PARTIAL | `docs/media/shahid_explainer.mp4` (explainer, no console) | console cut; build toolchain; upload link | M | Deliverables, Prototype | **high** |
| 5-min presentation | PARTIAL | `docs/phase2/12_DECK_OUTLINE.md` (outline) | slide file | M | Presentation | med |
| Pitch: 5 min + 3 min demo | PARTIAL + HUMAN | outline; `configs/demo_scenarios.yaml` | demo script, recorded fallback, rehearsals | M + human | Presentation | med |

### 6.2 Final-phase rubric

| Criterion | Handbook 1.2 asks for | Status | Main gaps |
|---|---|---|---|
| Technical approach (20) | witness physics; "AI never disconnects"; precedent network | PARTIAL | F30; unwired re-check; no precedent network; no H0 to H6; no falsification or drift injector |
| Prototype (10) | calibration, ablations, held-out grid, red team | PARTIAL | no ablation table; no red team on falsification or poisoning; ECE 0.494 uncorrected |
| Live presentation (5) | live replay console with approve/override and audit; rehearsed 5+3 | PARTIAL + HUMAN | slides; rehearsals; console fixes in section 7 |
| Deliverables (10) | publishable report, video, repository | PARTIAL | report PDF; video; nested repo; proof chain |
| Bonus: memberships (4) | PES, IES, YP, PES+IES | **3 of 4 held** (PES, IES, PES+IES; no YP), per the team lead | record proof in the report |
| Bonus: business scope (1) | budget, implementation, production, training, integration, deployment cost | PARTIAL | 38 cost fields in `configs/business.yaml` are still null |

### 6.3 Handbook 20.4 checklist

| # | Item | Status | Gap |
|---|---|---|---|
| 1 | report covers workflow, escalation, collective defence | PARTIAL | PDF-grade report |
| 2 | code, trained models, application files | PARTIAL | models artefact; nesting |
| 3 | demo video shows the working solution | PARTIAL | console cut |
| 4 | results table with held-out column and three seeds | PARTIAL | one consolidated table with per-seed spread |
| 5 | ablation table | **MISSING** | the architecture has no "peers" component; the ablation set must be redefined |
| 6 | calibration diagram and ECE | PARTIAL | figure for the frozen method |
| 7 | explanation quality incl. human study | PARTIAL + HUMAN | people study not run |
| 8 | latency distributions | PARTIAL | distribution figure |
| 9 | noosphere experiment and poisoning test | PARTIAL | poisoning test missing |
| 10 | governance: action catalogue and cost table | PARTIAL | catalogue with impact, reversibility, authority |
| 11 | business scope | PARTIAL | cost lines |
| 12 | honest limitations incl. stealth attack | PARTIAL | no stealth or low-and-slow item |
| 13 | pitch rehearsed five times, question bank | HUMAN | rehearsals |

### 6.4 Handbook 20.2 authority table

The code knows three causes: OUTAGE, COMMS_FAILURE and UNCERTAIN (`shahid/detect.py:127-154`).

| Hypothesis and default authority | Status |
|---|---|
| H0 normal: none | MISSING (no normal class) |
| H1 physical event: localise; crew dispatch needs human approval | PARTIAL (rules R1, R2 send outages to a human) |
| H2 planned load shedding: inform only | MISSING (no schedule feed) |
| H3 communication failure: automatic concentrator ticket, no crew | PARTIAL (rule R3; re-check not executed) |
| H4 meter fault: automatic trust reduction and maintenance ticket | MISSING (single-meter faults not detected, P2C-06) |
| H5 integrity violation: human investigation only | MISSING; unknown causes fall to the default human rule, so I5 holds by default |
| H6 compound: H1 path plus H4 path | MISSING at runtime (feeder split only in study code) |
| HU uncertain: abstain, state reason, request more data | PARTIAL (rule R5; no "request more data" action) |

### 6.5 Phase 1 promises (submitted proposal, 10-page repo PDF)

Contribution 5 of the submitted paper, "protocols committed before each confirmatory run ... every number
checked by code against a claims ledger", is also a commitment. The number check still holds (LEVELs 1
to 3 pass); the commit ordering cannot be shown without the original history (section 5).


| # | Promise | Status | Evidence | Effort | Risk |
|---|---|---|---|---|---|
| 1 | bring operator load to at most 1.93 human items per transformer-day (escalating gate: 4.15); wire the escalating gate and the re-check into escalation; operator trials | **MISSING** (study code only; no measured configuration reaches 1.93) | `shahid/explain.py:85-100`; `ui/state.py:84`; submitted proposal, Section XIII | M-L + human | **high** |
| 2 | registered people study on explanations | HUMAN (0 participants) | protocol 07b; `docs/process/people_study/` | M + human | **high** |
| 3 | fix late-reading and sub-interval accounting; load-dependent gap model | PARTIAL (v2 did not beat v1, P2C-05; gap model not found) | `shahid/detect_v2.py` | M-L | med |
| 4 | single-meter faults: drift and neighbour comparison with voltage | PARTIAL (negative, P2C-06; no drift injector) | `shahid/p3_single_meter.py` | L | med |
| 5 | shared learning: bulletin of frozen thresholds, anonymous signatures | PARTIAL (proof of concept, P2D-10; signatures built on files from operator decisions, EVENTS `ca72bd3`, no measured benefit) | `shahid/p8_shared.py`, `shahid/signatures.py` | M | low |
| 6 | ask STEG; retrospective test on one substation | HUMAN | `docs/phase2/09_STEG_LETTER.md` (draft) | human | high |

The Limitations "Next" actions reduce to the same items, plus field data from STEG. Table VII rows that
are not plainly IMPLEMENTED+MEASURED: falsified readings (no model), corrupted wrong values (rules are
design-only), voltage (no field data), current and power quality (out of scope by choice), confidence
mid-range (ECE 0.494), explanation usefulness, operator interface and trust devices (no operator trials),
shared learning (proof of concept). The 13 Oct draft's Table XVII adds a load-dependent gap model,
simultaneous-event splitting, diversity calibration on public household data and a hardware demonstrator;
none of these appears in the submitted text, so they are not commitments.

### 6.6 Brief metrics and detection list

| Item | Status | Evidence |
|---|---|---|
| precision and recall | PARTIAL: reported as accuracy-when-deciding and recall | C7-01, CP12-T5 |
| false-positive rate | **DONE+VERIFIED** | P2C-01; `results/p2/confirm.json` |
| explanation quality | PARTIAL: faithfulness tested, usefulness unmeasured | `tests/test_explain.py` |
| response latency | PARTIAL: medians only | C7-01, CAD-2 |
| equipment faults | PARTIAL: loss of supply, cause not diagnosed | `docs/BRIEF_COVERAGE.md` |
| degraded sensors, biased readings | PARTIAL: measured negative | C8-01, P2C-06 |
| corrupted readings | PARTIAL: missing and delayed detected, wrong values not | CP12-T5 |
| falsified readings | **MISSING** | `BRIEF_COVERAGE.md`: "not addressed" |
| sensor drift injection | **MISSING** | `shahid/cp8_single_meter.py` injects stuck, gain, bias, noise only (0.4-C10) |

## 7. Quality findings, ranked (evaluator 0.5, Opus gate reviewer)

| # | Severity | Finding | Evidence |
|---|---|---|---|
| 1 | **critical** | **F30 confirmed.** Student-t densities with unequal spreads make the likelihood ratio favour COMMS far in the tails. With M = 4.65: R = 0 gives OUTAGE, R = -1 UNCERTAIN, R = -5 COMMS at 0.996. No "neither hypothesis fits" guard for the shipped method; its `min_expected_kwh` is 0 | `shahid/detect.py:126-154`; 0.5-C01, 0.5-C03, 0.5-C39 |
| 1a | **critical** | 40 labelled outages in the stored records were called COMMS with R on the far side of 0 from M (35 with R < 0 < M, 5 mirror cases) | 0.5-C04, 0.5-C05 |
| 1b | **critical** | Shipped demo `feeder_outage`: a 38-meter outage is called COMMS at 0.999 and routed to R3 AUTOMATED. Its explanation tells the operator that customers "most likely still have power". Rechecked by the orchestrator | `results/demo/feeder_outage.json` group 7; 0.5-C06 |
| 2 | high | **The 8-hour re-check is not executed** anywhere in product code. The console shows a timer counted from the decision, not the onset, and never escalates. The real re-check exists only in study code | `configs/escalation.yaml:21-25`; `ui/state.py:84-87`; 0.5-C20 to 0.5-C24 |
| 3 | high | **Hash chain gaps.** Tail truncation, whole-log deletion and a re-hashed rewrite pass verification. The console's Reset button deletes the operator log without trace, after which the chip shows "chain intact". The paper claims any deletion breaks the chain | `shahid/explain.py:119-127`; `ui/oplog.py:45-47`; 0.5-C08, 0.5-C09, 0.5-C29 |
| 4 | high | Console fails at start-up on Python 3.13 with streamlit 1.50 (unknown argument `bind`). Streamlit and altair are not in `requirements.lock` | `ui/app.py:95`; 0.5-C16, 0.5-C35 |
| 5 | high | CI can never run: workflow under the nested folder, no working directory, no streamlit install | `.github/workflows/tests.yml`; 0.5-C32 |
| 5a | high | **The documented reproduce check breaks the integrity checks it supports.** `python -m shahid.verify_repro` rewrites the ledger-cited `results/repro_check.json`. Afterwards `check_numbers` LEVEL 2 reports 2 unmatched numbers (row C9-02, "14/14 tests pass") and `tests/test_numbers.py::test_ledger_numbers_match_cited_result_files` fails. A judge who reproduces and then tests sees a red suite | orchestrator diagnosis in a used clean clone: 63 passed, 1 failed; LEVEL 2 unmatched 2 |
| 6 | medium | A corrupted operator log crashes the console on every rerun | `ui/app.py:124`; 0.5-C10, 0.5-C28 |
| 7 | medium | Demo decision logs are never verified; a short log raises `KeyError` | `ui/state.py:31`; 0.5-C15 |
| 8 | medium | Missing result files give raw exceptions | `ui/app.py:92-97`; 0.5-C14 |
| 9 | medium | Trust view reads simulated truth on the operator path; the no-labels test omits it | `ui/panels/trust.py:16-23`; 0.5-C30, 0.5-C31 |
| 10 | medium | The console does not apply the escalation table: AUTOMATED items still land in the human queue; Escalate has no supervisor queue; Override records no replacement cause | `ui/state.py:90-100`; 0.5-C23 |
| 11 | medium | Escalation is covered by one assertion. The probability is rounded before the 0.95 comparison (latent) | `tests/test_explain.py:41`; `shahid/explain.py:41`; 0.5-C11 to 0.5-C13 |
| 12 | medium | Audit sample keyed on a hash that includes a commit absent from this repo (`bayes@fdeb289`) | `ui/state.py:78-81`; 0.5-C33, 0.5-C34 |
| 13 | medium | `narwhals==2.27.0` in the lock is yanked upstream | 0.5-C36 |
| 14 | low | Explanation template mishandles net-export groups ("would normally use -2.1 kWh") | `shahid/explain.py:63-69` |
| 15 | low | Stale docs: README line 4 says "Phase 1 submission"; UI cites wrong paper sections | 0.5-C37, 0.5-C38 |
| 16 | low | Performance is fine (logic under 20 ms per rerun); first Network view 4 to 8 s | 0.5-C18 |
| 17 | low | The smoke test writes `data/`, so tests are not hermetic | `shahid/smoke.py:36` |
| 18 | low | Raising `SHAHID_WORKERS` to 12 made `leak_audit` fail with MemoryError on this 32 GB machine; the default of 4 is the safe ceiling and is undocumented as such | orchestrator rerun, section 4 |

**Clean:** every random generator is seeded `default_rng`; 1 and 4 workers give bit-identical power
flows (0.5-C17); licences and attributions are complete; no LLM, API or HTTP call in `shahid/` or `ui/`
(0.5-C19), so invariant I6 holds.

**Invariant I5:** no code path dispatches a crew, disconnects a customer or acts on H5. The provisional
re-check exists only on paper, so I5 is **partially unmet** until finding 2 is fixed.

**Console against the proposal.** The submitted proposal has no console figure; the only mock-up is in
the 13 Oct draft. Against the submitted text: three separate queues, evidence card, alternative cause,
stored explanation, approve/override/defer, visible chain check, fast-approval flag, audit sample and
track record are all implemented. The re-check is display-only, and the decision log is never verified.

## 8. Top 5 deadline risks

| # | Risk | Why it threatens the deadline | Points exposed | First mitigation |
|---|---|---|---|---|
| 1 | **F30 and the unwired re-check on stage.** | Fixing the frozen detector changes Phase 1 numbers, and no untouched grid remains to confirm a fix. A guard at the escalation step avoids touching the detector | Technical 20, Prototype 10 | decide at G1: escalation-level guard plus wired re-check (S-M), detector v1.1 as development-only |
| 2 | **Broken proof chain.** | Without the original history, "protocols before runs" and the ledger commit column are unverifiable, and 23 ledger rows cannot be regenerated. The headline held-out evaluation has not been reproduced on this machine, and the long check needs well over an hour here | Deliverables 10, credibility in Q&A | find the original repository (Q2); otherwise re-baseline honestly and say so in "Changes since Phase 1"; schedule an uninterrupted long reproduction of about 2 h before 3 Dec |
| 3 | **The judge's first command fails.** | Nested project, dead CI, streamlit unpinned, Python 3.13 crash | Deliverables 10, Prototype 10 | move the project to the git root, pin streamlit, root CI; about 1 day, but it touches every path |
| 4 | **Deliverables not started.** | Report PDF, deck, console video, recorded fallback and Q&A pack must all exist by 8 Dec; the video toolchain needs its own environment | Deliverables 10, Presentation 5 | start the report and video tracks first, in parallel with fixes |
| 5 | **Human-only items with lead times.** | People study needs at least 8 outside participants; memberships are worth up to 4 bonus points; STEG has not been contacted; the congress is 14 to 16 Dec | Bonus 4, Technical | answer Q4 to Q6 this week |

No gate has slipped. G0 is on schedule for Wed 25 Nov if you approve this report.

## 9. Questions only you can answer

| # | Question | Why it matters |
|---|---|---|
| Q1 | ~~Which file was submitted?~~ **Answered 24 Nov:** the 10-page repo PDF. No I1 conflict remains | |
| Q2 | Does the original git history exist anywhere: a teammate's clone, an older GitHub repository, a backup, including the `cadence-study` and `tunisia-study` branches? | Restores I3 evidence, the ledger commit column and 23 irreproducible rows |
| Q3 | Did you receive any Phase 1 judge feedback, even informal? | Highest-value planning input; `docs/process/phase1_feedback.md` does not exist |
| Q4 | Who is on the team (at most 5), with which roles? Who can run the people study, with at least 8 outside participants, by about 2 Dec? | Plan staffing; Phase 1 promise 2 |
| Q5 | ~~Membership status?~~ **Answered 24 Nov:** PES yes, IES yes, one member with both, no YP. 3 of the 4 membership points; the business-scope point is the fifth bonus point | |
| Q6 | Was the STEG letter sent? Is there any contact? | Phase 1 promise 6; credibility |
| Q7 | ~~Orchestration framework?~~ **Delegated 24 Nov:** the orchestrator chose oh-my-claudecode (see `docs/process/SESSION_LOG.md`) | |
| Q8 | Submission method and limits: video length, file sizes, report page limit, anonymity? The brief states none | Video and report specs |
| Q9 | The GitHub repository was private as of 23 Nov. Will judges get access, and may the project move to the git root (one rename commit, no history rewrite)? | Risk 3 |
| Q10 | Voice-over: keep the text-to-speech voice, or record a human voice? | Video schedule |
| Q11 | May workers install Python 3.11 permanently (the audit used a temporary uv-managed copy)? | Every worker and verifier needs it |

## 10. Verification record

Each evaluator wrote its findings and a command file; a Haiku verifier reran every cited command and
checked that every cited command id exists. Failures went back to the same evaluator.

| Evaluator | Model | Commands cited | Round 1 | Final | What failed, and the fix |
|---|---|---|---|---|---|
| 0.1 baseline and history | Sonnet | 20 | FAIL (19 of 20) | **PASS** 20 of 20, round 2 | a case-sensitive grep counted 1 match where the claim said 2; the claim was right, the command was fixed |
| 0.2 does it run | Sonnet | 11 | FAIL (9 of 11) | **PASS** 11 of 11, round 2 | round 1 ran while an orchestrator rerun was exhausting memory, and the test command ran after the reproduce check had rewritten a ledger-cited file. Diagnosis produced finding 5a; round 2 ran on an idle machine in a reset clone, tests first |
| 0.3 protocols | Sonnet | 21 | PASS 21 of 21 | **PASS**, round 2 | the findings cited no command ids; they were added and checked |
| 0.4 coverage matrix | Sonnet | 14 | FAIL (10 pass, 1 fail, 3 blocked) | **PASS** 14 of 14, round 2 | 3 lines of invalid JSON and one wrong expectation |
| 0.5 quality audit | Opus | 42 | FAIL (7 of 42) | **ACCEPTED** 41 of 42, round 2 | round 1 failed because of a defect in the orchestrator's checker (below). The one remaining failure records 4 stray bytecode files that the orchestrator then removed, so it now correctly reads 0 |

**The verifier was verified, and it had a defect.** The rerun checker mis-read expectations written as
"stdout contains: X" and searched for the literal prefix. That produced 35 false failures on 0.5. The
defect could only cause false failures, never false passes. It was fixed and re-proven on a
true-and-false pair, and every command file was rerun with the fixed checker: 0.1 20 of 20, 0.3 21 of 21,
0.4 14 of 14, 0.5 41 of 42.

The orchestrator spot-checked two Haiku PASS reports independently (0.3: 21 of 21 with identical output
hashes; 0.2 round 2: 11 of 11), rechecked the headline demo finding 1b directly, and reran the console's HTTP
check itself. Evaluators made five stray files under the project during
the audit (four gitignored bytecode files and one Git Bash crash dump); the orchestrator inspected and
removed them, and `git status` again shows only the two pre-existing untracked PDFs.

The detailed evaluator files and command lists live in the session scratchpad, which is temporary. If you
approve G0, they will be archived under `docs/process/phase0/` at gate G2, with the verification log as
`docs/process/verification_log.jsonl`.

## 11. Key commands

Run from the project folder (`shahid-tsyp14-main/`) unless stated otherwise.

```
git -C .. log --all --format='%h %ad %s' --date=short        # 4 commits, 14-17 Nov
git -C .. tag -l | wc -l                                       # 0
git cat-file -t 235ab3f                                        # exit 128: confirmatory stamp commit absent
grep -c "not on this branch" docs/CLAIMS_LEDGER.md             # stranded rows
ls shahid/cadence.py shahid/tunisia.py                         # both missing
python -c "import json;g=json.load(open('results/demo/feeder_outage.json'))['groups'][7];print(g['verdict'],g['posterior_comms'],g['escalation']['handled_by'])"
```

Run checks, in a clean clone with a fresh Python 3.11 environment
(`pip install -r requirements.lock -r requirements-dev.txt streamlit==1.65.0`, `PYTHONIOENCODING=utf8`):

```
git clone <repo> shahid_clean && cd shahid_clean/shahid-tsyp14-main
python -m pytest -q                       # 64 passed, about 4.5 min; run it before verify_repro (finding 5a)
python -m shahid.check_numbers            # exit 1: LEVEL 4, commits missing
python -m shahid.check_tables             # exit 0
python -m shahid.demo                     # exit 0; reruns agree on every value except the stamp
python -m shahid.verify_repro             # ALL IDENTICAL, about 7 min
python -m shahid.verify_repro --long      # see section 4
streamlit run ui/app.py --server.headless true --server.port 8611
curl -s -o /dev/null -w "%{http_code}" http://localhost:8611/_stcore/health   # 200
```
