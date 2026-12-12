# Documents

Every result is SIMULATED; read [LIMITATIONS.md](LIMITATIONS.md) before any number. Short on time: the
ten-minute path is [../READ_ME_FIRST.md](../READ_ME_FIRST.md).

## Start here

In reading order.

| Document | What it answers |
|---|---|
| [../READ_ME_FIRST.md](../READ_ME_FIRST.md) | the ten-minute judge path: commands, deliverables, limits |
| [BRIEF_COVERAGE.md](BRIEF_COVERAGE.md) | each brief item, with status and evidence |
| [METHOD.md](METHOD.md) | how a silent group is formed, scored and decided |
| [../shahid/README.md](../shahid/README.md) | the code, module by module: where the detector, the policy and the log live |
| [../web/shahid_demo.html](../web/shahid_demo.html) | the offline web demo, no install ([../ui/README.md](../ui/README.md), section Web demo) |
| [../stage/README.md](../stage/README.md) | the 3D presentation page: how to build it and what it shows (SIMULATED) |
| [RESULTS.md](RESULTS.md) | every result table, generated from result files |
| [LIMITATIONS.md](LIMITATIONS.md) | where the method fails or is untested |
| [ACTION_CATALOGUE.md](ACTION_CATALOGUE.md) | what each verdict may trigger, and who decides |
| [policy_v1_2.md](policy_v1_2.md) | the escalation policy: routes, guard, gate and re-check |
| [INTEGRATION.md](INTEGRATION.md) | prerequisites, input and output contracts, the ticket outbox |
| [BUSINESS_CASE.md](BUSINESS_CASE.md) | cost and prerequisites for one STEG district, in TND |
| [tunisia/](tunisia/README.md) | simulated Tunisian conditions and deployment modes |
| [REPRODUCE.md](REPRODUCE.md) | one command per stage; what a fresh clone reproduced |
| [CLAIMS_LEDGER.md](CLAIMS_LEDGER.md) | every result, with file, command and commit |
| [EXTENDED_REPORT.md](EXTENDED_REPORT.md) | the full engineering record |
| [REUSE.md](REUSE.md) | reused packages and their licences |

## Working records

One line each; none is needed to follow the path above.

| Document | What it is |
|---|---|
| [data_contract.md](data_contract.md) | the columns the detector reads, and reading arrival |
| [anomaly_generation.md](anomaly_generation.md) | how events and data-quality faults are injected |
| [ASSUMPTIONS.md](ASSUMPTIONS.md) | every assumption, its type and status |
| [eval_protocol.md](eval_protocol.md) | the Phase 1 evaluation protocol, frozen before the held-out test |
| [PRELIMINARY_DESIGN.md](PRELIMINARY_DESIGN.md) | the design per challenge goal, built or not |
| [SHARING_PROTOCOL.md](SHARING_PROTOCOL.md) | the knowledge-sharing design between nodes, mostly proposed |
| [COMPLIANCE.md](COMPLIANCE.md) | superseded by BRIEF_COVERAGE.md |
| [number_allowlist.yaml](number_allowlist.yaml) | document numbers that are not results, each with a reason |
| [related_work_notes.md](related_work_notes.md) | working notes on related work |
| [literature/REVIEW.md](literature/REVIEW.md) | positioning against published work ([references](literature/REFERENCES.md), [search log](literature/search_log.md)) |
| [studies/classifier_comparison/](studies/classifier_comparison/README.md) | trained classifiers against the frozen method, post-hoc |
| [studies/reporting_interval/](studies/reporting_interval/README.md) | the effect of 15, 30 and 60 min readings, post-hoc |
| [paper/](paper/main.tex) | the research paper (IEEE format; built PDF `submission/Research_Paper.pdf`); the robust-balance study behind it is protocol 17, `scripts/paper_*.py`, `results/paper/` |
| [tunisia/TUNISIA_EVIDENCE_REVIEW.md](tunisia/TUNISIA_EVIDENCE_REVIEW.md) | sources behind the Tunisia facts |
| [PHASE2_PLAN.md](PHASE2_PLAN.md) | the Phase 2 plan: tasks, waves, cuts |
| [PHASE2_STATUS.md](PHASE2_STATUS.md) | the current Phase 2 status (dated top section) and the Phase 0 report that opened Phase 2 |
| [phase2/](phase2/00_EXECUTIVE_SUMMARY.md) | Phase 2 audit and strategy drafts, deck outline, price and protocol drafts |
| [process/protocols/](process/protocols/) | study protocols; protocols 11 to 16 were committed before their runs, checked from git (00-08 and 10 cannot be proven, see LOST_HISTORY.md; 17 entered git together with its first results) |
| [process/findings/](process/findings/) | one finding per checkpoint or protocol |
| [process/checkpoints/](process/checkpoints/) | checkpoint reports |
| [process/decisions/](process/decisions/) | design decisions |
| [process/strategy/](process/strategy/) | the early project audit, the Phase 2 roadmap and the gap audit of 2 Dec (PDF); internal |
| [process/phase0/](process/phase0/) | Phase 0 evidence for the status report |
| [process/briefs/](process/briefs/) | task briefs for the Phase 2 workers |
| [process/guide/](process/guide/) | LaTeX source of the Phase 2 working guide |
| [process/onboarding/](process/onboarding/README.md) | the pitcher's guide: one PDF (with its LaTeX source) for a team member who joins to pitch; internal |
| [process/people_study/](process/people_study/README.md) | the registered people study of the explanations (not run; cut 29 Nov 2026) |
| [process/AUDIT.md](process/AUDIT.md) | the scientific audit before the Phase 1 freeze |
| [process/LOST_HISTORY.md](process/LOST_HISTORY.md) | why the Phase 1 git history cannot be shown |
| [process/SESSION_LOG.md](process/SESSION_LOG.md) | dated decisions and next actions |
| [process/phase2_candidates.md](process/phase2_candidates.md) | Phase 2 candidates (the early list) |
| [process/business_sources.md](process/business_sources.md) | sources for the business case prices |
| [process/ledger_pending/](process/ledger_pending/) | proposed ledger rows waiting for the orchestrator |
| [process/verification_log.jsonl](process/verification_log.jsonl) | every verifier report |

Console screenshots: [figures/](figures/). Explainer video files: [media/](media/).
