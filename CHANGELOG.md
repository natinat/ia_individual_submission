# Changelog

All notable changes to this project are recorded in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Entries under **Unreleased** are individual development after the Group B
submission; see the [README](README.md#provenance-and-individual-development)
for provenance.

## [Unreleased]

### Added

- A "Secondary analysis" section in the experiment-v1 report, computed
  offline by `evidence/experiment-v1/analysis/secondary_analysis.py`
  (`secondary_analysis.json`): citation recall with Partial counted as
  supported (adaptive 95.0%, baseline 100.0%, difference −5.0 points), and the
  LLM judge's citation recall over all 288 statements (88.0% and 91.6%,
  −3.6 points). Added after the results and outside ADR-003's plan, so the
  decision rule and its outcome are unchanged; the later sections are
  renumbered. The report is also clarified elsewhere: the citation relevance
  check covered 11 of the 12 single-citation statements (the twelfth, scored
  Partial, has no derived label), the reason for the baseline's identical
  evidence across runs, the limitation on the decision rule, and proposed
  future work on claim-level scoring (Es *et al.*, 2024, added to
  `docs/references.md`). `CHANGELOG.md` and `evidence/README.md` now carry
  the Claude Code disclaimer.
  ([PR #22](https://github.com/natinat/ia_individual_submission/pull/22))
- `docs/evaluation_history.md`: a retrospective record of the group-phase
  evaluations and design changes (R-026), from the committed files, the git
  history and the design report, with each step marked by how far it can be
  traced. The design report is listed in `docs/references.md`.
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- `evidence/group-phase-screening/`: an offline comparison of the Screening
  Judge's relevance scores with R1's labels for the two group-phase screening
  samples, which the group phase never computed (`compare_screening.py`,
  `comparison.json`): precision 0.85, recall 0.94 on 23 publications.
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- Remediation entry R-026: the group-phase evaluation iterations are not
  recorded in the repository (earlier prompt versions, the results behind
  several design changes, what changed between rounds and why, and two label
  sets kept outside the repository). The retrospective record
  `docs/evaluation_history.md` addresses it; the missing prompt versions and
  results are recorded as a limitation.
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- Two group-phase label sets, as anonymised workbooks in
  `evaluation/data/human_annotations/` (R-026): R1's labels for the
  action-based assessment sample (`assessment/assessment_R1.xlsx`, 9 scenarios)
  and R1's partial, non-blind review of the baseline and adaptive agent reports
  (`comparison/comparison_R1.xlsx`, 11 and 5 statements). The README there
  describes both, with their provenance, scales and protocol; R-013 has a dated
  note.
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- `evidence/group-phase-recompute/`: an offline recomputation of the figures in
  steps 1 and 2 of the evaluation history (`recompute_steps_1_2.py`,
  `recompute.json`): the relevance tests' agreement with R1, and the 9 of 9
  agreement of the action-based assessment with R1's labels.
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- `evidence/group-phase-planner/`: an offline summary of R1's scores for the 16
  group-phase planner cases, which the group phase never summarised
  (`summarise_planner_scores.py`, `summary.json`): initial plans 4.58 to 4.92
  out of 5 by criterion, requery novelty 3.00.
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- CLAUDE.md: a section "Prompts and evaluations": each prompt change is
  committed with the evaluation results it produced, one change per commit,
  and what each round showed is recorded (R-026).
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- `evidence/tests/rerender_reverify.py`: an offline re-run of the
  deterministic re-render check on saved runs, from the saved state and from
  the state with the verification-time Crossref usage removed, with its output
  for the experiment-v1 runs and live trials 1 and 2 (R-023).
  ([PR #18](https://github.com/natinat/ia_individual_submission/pull/18))
- The blank follow-up citation annotation sheet (R-025), in
  `evidence/experiment-v1/citation-review/`: 110 rows, one per statement and
  cited publication of the experiment-v1 review sample, shuffled with the
  recorded seed, with no system names, judge labels or support scores; built
  offline by `make_citation_sheet.py` and committed before labelling.
  ([PR #17](https://github.com/natinat/ia_individual_submission/pull/17))
- The labelled citation annotation sheet (`citation_sheet_labelled.xlsx`)
  and its key (`citation_key.json`), in `evidence/experiment-v1/citation-review/`,
  committed before any comparison with the LLM judge (R-025).
  ([PR #17](https://github.com/natinat/ia_individual_submission/pull/17))
- The comparison of the human citation labels with the LLM judge's
  (`compare_citations.py`, `comparison.json`) and its results in the experiment
  report: 110 of 110 citations labelled Relevant by both, Cohen's kappa
  undefined. ADR-003 records the remaining limitation.
  ([PR #17](https://github.com/natinat/ia_individual_submission/pull/17))
- ADR-003 Status note: experiment v1 is complete, outcome no demonstrated
  benefit.
  ([PR #17](https://github.com/natinat/ia_individual_submission/pull/17))
- Remediation entry R-025 (Open): citation relevance has no human validation
  for multi-citation statements, so citation precision rests on the LLM judge
  alone. The experiment report describes the planned follow-up citation
  annotation and its limitations.
  ([PR #16](https://github.com/natinat/ia_individual_submission/pull/16))
- The results of experiment v1 (ADR-003), in `evidence/experiment-v1/`, with
  the report `experiment-report.md`: 24 runs from the tag `experiment-v1`, the
  blind human review of 40 statements and 8 sufficiency decisions, the LLM
  judge over all statements and over the review sample, and the analysis.
  Outcome by the pre-registered rule: no demonstrated benefit. Citation recall
  was adaptive 60.0% and baseline 90.0% (difference −30.0 points, 95%
  interval −52.5 to −2.9). The report records the departures from the plan:
  the review began before the judge ran, and two decisions were scored after
  the first analysis refused the sheet. Reference: Landis and Koch (1977),
  for the kappa benchmarks.
  ([PR #16](https://github.com/natinat/ia_individual_submission/pull/16))
- ADR-003 (Accepted): the experiment plan comparing the adaptive agent with the
  fixed-search baseline (R-006), with its four research questions
  (`evaluation/experiment/questions.json`), settings, runs, sampling with the
  seed 20261220,
  blinding, review, measures and a decision rule fixed before any data. One
  rubric file (`evaluation/experiment/rubric.md`) is the source of both the
  review-sheet instructions and the LLM judge's prompt. Its support rule takes
  the claim as the unit: each part of the claim needs at least one cited
  publication that supports it, extra citations do not lower support, and
  support is scored apart from importance, and an assessment's sufficiency
  conclusion is ignored when scoring its support; the
  sufficiency decision follows the definitions as written. ADR-003 and ADR-006
  record as a known limitation that the sufficiency definitions are ambiguous
  for open questions (R-024: the agents read them strictly, the LLM judge
  leniently), with a proposed revision as future work; the definitions are
  unchanged. ADR-003 also records that in the dry run the judge was stricter
  than the human on claim precision and more lenient on sufficiency.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- README: a "Run the experiment (ADR-003)" section with the steps in order
  (runs, review sheet, judge, human review, analysis), the freeze, the progress
  log and `--quiet`, resume, and `caffeinate -is` to keep the machine awake.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- The dry run of the review and the judge on the trial-4 runs
  (`evidence/dry-run-2026-12-19/`): the review sheet, two judge smoke calls,
  the judge on the sample under three rubric versions, the side-by-side
  comparisons with the human labels, and the pilot review that led to the
  rubric's support rule.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- Experiment tools in `evaluation/experiment/`: `run_experiment.py` (the 24
  runs from the frozen tag, refusing an unclean tree or another commit except
  in a marked dry run, from a new Crossref cache, with one re-run after an
  infrastructure failure; it stops on an interruption and continues with
  `--resume`, keeping every counted run and trying an interrupted run once
  more), `make_review_sheet.py` (sampling with a recorded seed, blinding, the
  review sheet, the judge's items and a separate key), `report_judge.py` (the
  offline LLM judge, `gpt-6-sol`, with its own usage ledger component
  `report_judge`; it reads the API key from `.env` in the working directory,
  saves its output after every item, continues with
  `--resume`, and stops at a limit of 600 calls or 3,000,000 tokens per run by
  default, set with `--max-api-calls` and `--max-tokens`) and `analyse.py`
  (every measure and the decision rule; it refuses an experiment or judge run
  that has not finished). Tests on synthetic data with known answers:
  `tests/test_experiment_tools.py`, `tests/test_experiment_changes.py`.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- A progress log for both systems: one line per step on stderr and in
  `run_log.txt` in each run's folder, with paths redacted as in evidence.
  `--quiet` turns the printing off; the file is always written. A run's state
  and reports are the same with or without it.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- `run_comparison.py`: `--baseline-max-results-per-query`, `--systems` (run one
  workflow only) and `--quiet`.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- References: Cohen (1960), Newcombe (1998), Rashkin et al. (2023) and
  Wilson (1927), cited in ADR-003.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- A price row for `gpt-6-sol`, the offline judge's model, from OpenAI's model
  page (OpenAI, no date), for its cost estimates. Cache writes are not
  modelled: the ledger records cached reads only.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- The evaluation README describes how to run and resume the offline judge, its
  call and token limits, its recorded cost, and why it has no estimate check.
  The judge's command prints the run's estimated cost.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- Live trial 6 (`evidence/trials/2026-12-20_aee6822_trial-6.md`, with its
  evidence in `evidence/trials/trial-6-2026-12-20/`): OpenAlex result counts
  for the trial question's four queries, with and without the English-only
  filter. OpenAlex accepts the filter; it removed 1.5% to 5.9% of matches, and
  the smallest count with it was 1,220. Counts only, no LLM calls.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- Live trial 5 (`evidence/trials/2026-12-19_940f42f_trial-5.md`, with its
  evidence in `evidence/trials/trial-5-2026-12-19/`): one adaptive and one
  baseline run through `run_experiment.py` in dry-run mode, with a new Crossref
  cache. The baseline ran its one query with 9 results and synthesised 9
  publications; the progress log matched the terminal for both systems; the
  venue rule applied in both; every lookup records its date. The cap of 9 was
  not reached. A Crossref record with mis-encoded text counted as a title
  conflict; this is recorded as a limitation in ADR-003.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))

- Live trials 3 and 4 (`evidence/trials/2026-12-19_681957e_trial-3.md` and
  `evidence/trials/2026-12-19_c565a41_trial-4.md`, with their evidence in
  `evidence/trials/trial-3-2026-12-19/` and `trial-4-2026-12-19/`), on the
  three-level sufficiency and the removal of the wording checks: both systems
  returned `partial`, accepted with the three-level schema, with no wording
  flags. Trial 4 confirms the clarified wording and records known limitations
  for the Agree / Disagree review. Offline re-verification of the saved runs of
  trials 1 and 2 (`evidence/tests/2026-12-19_36b8593_old-format-reverify.txt`).
  ([PR #13](https://github.com/natinat/ia_individual_submission/pull/13))
- ADR-006: three-level evidence sufficiency for both systems, with the
  definitions, how older saved data and evaluation inputs are handled, and
  the deferral of the format-3 sufficiency scenarios
  (`evidence_scenarios_v3.json`) and workbook template
  (`assessment_evaluation_template_v3.xlsx`) until those evaluations are next
  needed. New shared module `agent/sufficiency.py`. New tests
  `tests/test_sufficiency_levels.py`.
  ([PR #13](https://github.com/natinat/ia_individual_submission/pull/13))
- An "Amendment history" section at the end of ADR-004 and ADR-005 (and in
  the ADR template), listing every change made after acceptance with its date,
  reason and PR; `CLAUDE.md` and `docs/decisions/README.md` require it for any
  change to an accepted ADR.
  ([PR #13](https://github.com/natinat/ia_individual_submission/pull/13))
- Remediation entry R-023 (Open): re-verifying a run with newer code reports a
  re-render failure when the report layout has changed since the run.
  ([PR #13](https://github.com/natinat/ia_individual_submission/pull/13))
- Live trial run 2 (`evidence/trials/2026-12-19_fda85ff_trial-2.md`, with its
  evidence in `evidence/trials/trial-2-2026-12-19/`), on the fixes for
  R-017, R-018 and R-019 and the new author rule, compared with trial 1. New
  remediation entry R-020 (Open).
  ([PR #11](https://github.com/natinat/ia_individual_submission/pull/11))
- Live trial run 1 (`evidence/trials/2026-12-19_ccd78dc_trial-1.md`, with its
  evidence in `evidence/trials/trial-1-2026-12-19/`): both workflows ran with
  `gpt-6-luna` at temperature 0 and effort `none`; results added to ADR-005's
  Validation, which also records that the final-call output allowance stays at
  6,000 tokens until the parameter experiment. The trial validates the model
  change (R-015). New remediation entries R-017 and R-018 (Open).
  ([PR #10](https://github.com/natinat/ia_individual_submission/pull/10))
- Report verifier shared by both systems (ADR-004), run after the draft report
  is rendered: citation integrity (each cited ID leads to the record supplied
  to the final synthesis call), bibliographic accuracy against Crossref
  (`verified`, `conflict_found` or `unresolved`, with a reason) and report
  consistency (the rendered report against the saved state, with review flags
  on the generated text). Each run saves `report_draft.md`,
  `verification.json`, `report.md` and `crossref/`; the metrics for the
  comparison come from `verification.json`.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- A self-contained HTML report, `report.html`, for both systems (ADR-004):
  summary, statements with citation links, review flags, References and
  Bibliography with each publication's Crossref outcome, and a footer with
  the resources used and the run time. Each run prints its `file://` link.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- `CROSSREF_MAILTO` in `.env.example` (optional; selects Crossref's polite
  pool), the `markdown-it-py` dependency (with `mdurl`), and
  `evaluation/crossref_smoke.py`, a live Crossref check run only when
  approved.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- Retrieved records keep the venue (OpenAlex primary-location source), and
  both states keep `synthesis_evidence`, a copy of the records supplied to the
  final synthesis call.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- Assessment budget reserve (ADR-002): the new execution status
  `stopped_for_assessment_reserve`, a start-up budget warning in the state and
  the report, and a shared `--max-output-tokens` setting (default 4,000) for
  the final call in `agent.main`, `agent.baseline` and
  `evaluation/run_comparison.py`.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- Per-component API usage in the state, both reports and `comparison.json`:
  calls, tokens, latency, an estimated cost from list prices (with the price
  source and check date), and an estimate check of estimated against actual
  tokens, printed after each adaptive run.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- `evaluation/simulate_budget.py`: an offline simulation of token use that
  justifies the default token limit.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- `docs/references.md`: every cited source in UoEO Harvard format, with
  where it is cited; `CLAUDE.md` gains a References rule.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- Added group-phase human annotations (created before `group-submission`) that
  were previously missing from the repository: anonymised screening and planner
  workbooks in `evaluation/data/human_annotations/`, with a
  README covering provenance, rubrics and protocol (R-013). `.gitignore` excludes
  the raw exports in `annotations_inbox/`. ([PR #4](https://github.com/natinat/ia_individual_submission/pull/4))
- Change-tracking and development records: this changelog, Architecture
  Decision Records in `docs/decisions/` (ADR-001), a remediation log in
  `docs/remediation_log.md`, a committed `evidence/` folder with baseline test
  output for the `group-submission` tag (325 passed), a pull request template,
  `CLAUDE.md` working conventions, and README sections on provenance and
  development records.

### Changed

- `README.md` rewritten for the individual submission: project overview and
  provenance from the group project, the two agents and how their reports are
  checked, architecture and execution flow, an updated repository structure,
  installation and environment set-up, usage, testing, evaluation, known
  limitations, development records and the use of AI tools, with its cited
  references (R-002). Priem, Piwowar and Orr (2022) and Crossref (2020) are
  added to `docs/references.md`.
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- `docs/evaluation_history.md` and the README mark text generated with Claude
  Code (🤖).
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- The AI-use disclaimer (🤖) in the six ADRs and the experiment report now
  has one wording: "generated with Claude Code with the repository owner's
  input, review and edits". The disclaimer is not part of any decision, so the
  ADRs' Amendment history sections are unchanged.
  ([PR #20](https://github.com/natinat/ia_individual_submission/pull/20))
- Remediation entry R-011 (the unbudgeted input-parser call) is withdrawn:
  it is an accepted limitation, recorded in ADR-002, not a remediation. The
  row and its ID are kept because the reports' usage line, the README and
  code comments cite it. ADR-002
  gains a Status note and an Amendment history, and no longer cites R-011.
  ([PR #19](https://github.com/natinat/ia_individual_submission/pull/19))
- All documentation generated with Claude Code was reviewed and edited by the
  repository owner, and a disclaimer was added to it.
  ([PR #16](https://github.com/natinat/ia_individual_submission/pull/16))
- Remediation entry R-024 (the ambiguous sufficiency definitions) is withdrawn:
  it is an accepted limitation, recorded in ADR-006 and ADR-003, not a
  remediation. The log gains the status **Withdrawn** (also allowed by
  `tests/test_remediation_log.py`), and the row and its ID are kept because
  the dry-run evidence cites it. ADR-003 and ADR-006 no
  longer cite R-024 and record the change in their Amendment history.
  ([PR #16](https://github.com/natinat/ia_individual_submission/pull/16))
- ADR-003 Validation records the freeze: the tag `experiment-v1` on the
  merge commit of PR #14, the hashes of the questions, the rubric and the judge
  prompt, the sampling seed 20261220 and the freeze check. ADR-003 gains an
  Amendment history section.
  ([PR #15](https://github.com/natinat/ia_individual_submission/pull/15))
- `docs/remediation_log.md`: R-002 (still Open) also records that the README
  title and opening description describe the group project; to be fixed in the
  README rewrite.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- `CLAUDE.md`: a Reporting section (short replies, details in files, only the
  lines that matter quoted, every needed decision listed at a STOP).
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- Shared OpenAlex retrieval keeps English publications only (`language:en`),
  for both workflows, from one shared filter function (`openalex_filter`); the
  baseline records it in its retrieval policy. The
  cost note now says OpenAlex and Crossref requests are not priced *here*,
  since OpenAlex requests can cost money.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- Both systems write their final report from at most 9 publications (ADR-003).
  The baseline's selection limit is 9 (was 8), in OpenAlex order. The
  adaptive assessment gets at most 9 of the screened-relevant publications,
  by highest relevance score with ties in retrieval order; the state records
  the choice (`assessment_selection`), and its `report.md` and `report.html`
  list any left out under "Not passed to the assessment", which the verifier checks.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- A venue name that contains the other as whole words is verified with the
  note `venue_contains_other` instead of left unresolved (ADR-004). Each
  reference in `verification.json` records the date of its Crossref lookup.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- The sufficiency definitions are a constant of their own
  (`agent/sufficiency.DEFINITIONS`), read by the review rubric; the
  instructions the systems receive are unchanged.
  ([PR #14](https://github.com/natinat/ia_individual_submission/pull/14))
- Evidence sufficiency is one of three levels, `sufficient`, `partial` or
  `insufficient`, in both systems (ADR-006, R-022). The shared output schema's
  `evidence_sufficient` (yes/no) is replaced by `evidence_sufficiency`, with
  the same definitions in the Assessment Judge's and the baseline synthesis's
  instructions, and the research question as the reference for both. The
  definitions also say that partial coverage of the population or age range is
  a limitation unless no publication covers an essential part of it, and that
  "supports a qualified answer" is used only for `sufficient`. Assessment
  format 3; baseline states record `synthesis_format_version` 3. Both reports
  show "Evidence sufficiency (model assessment): <level>" with the definition in
  plain words; with no evidence the level is `insufficient`, set by rule. The
  level is stored in the states (with its source, `model` or `rule`), in
  `verification.json` and per workflow in `comparison.json`; the baseline's
  `evidence_outcome` drops the derived `insufficient_evidence`. Older states
  keep their yes/no wording, marked as the old format in `report.html`, and are
  not mapped to a level.
  ([PR #13](https://github.com/natinat/ia_individual_submission/pull/13))
- The sufficiency evaluations refuse inputs in the yes/no format, with a
  message, instead of converting them: `evaluate_evidence_sufficiency` needs a
  format-3 scenario file, and `evaluate_assessment` refuses workbooks with the
  yes/no sufficiency columns. The existing scenario files and templates are
  unchanged, so these evaluations cannot run until the deferred format-3 inputs
  are made (ADR-006).
  ([PR #13](https://github.com/natinat/ia_individual_submission/pull/13))
- The console summary of both systems shows the references verified instead of
  the number of review flags.
  ([PR #13](https://github.com/natinat/ia_individual_submission/pull/13))
- Author comparison with Crossref (ADR-004): the first author's surname
  decides. A co-author list that differs is recorded as an informational note
  (`author_list_differs`), shown next to the reference in both reports and
  counted in `notes_by_reason`, and no longer makes the reference
  `unresolved`.
  ([PR #11](https://github.com/natinat/ia_individual_submission/pull/11))
- The HTML report shows each run and assessment status as a plain sentence
  (for example "Stopped: coverage target met after 2 of 3 iterations"), with
  the raw status in small text beside it, and its Bibliography section is
  headed "Retrieved but not cited". A reference with no DOI says that it was
  not checked against Crossref, and why. The adaptive state records
  `max_iterations` for this.
  ([PR #11](https://github.com/natinat/ia_individual_submission/pull/11))
- `evaluation/crossref_smoke.py` loads `.env`, so it uses the same Crossref
  pool as the runs it checks.
  ([PR #11](https://github.com/natinat/ia_individual_submission/pull/11))
- `CLAUDE.md`: the remediation log records only problems that were found (a
  defect, a gap against the agreed design, a risk or misleading output), with
  cause, fix and evidence; improvements and new features that fix no found
  problem go in this changelog only.
  ([PR #10](https://github.com/natinat/ia_individual_submission/pull/10))
- Reasoning effort is `none` for every LLM call (was `medium`): `gpt-6-luna`
  rejects temperature 0 at its default effort (R-016, ADR-005). Live smoke
  calls, with their scripts, are in `evidence/trials/2026-12-19_4285176_smoke/`
  ([PR #9](https://github.com/natinat/ia_individual_submission/pull/9)).
- Every LLM call uses `gpt-6-luna` instead of the deprecated `gpt-4o-mini`
  (ADR-005), named once as `DEFAULT_MODEL` in `agent/api_usage.py`, with
  temperature 0 and reasoning effort `medium` sent explicitly. The final-call
  output allowance (`--max-output-tokens`) rises from 4,000 to 6,000 tokens,
  and the price table holds the new model's list prices.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- Exit codes: `agent.main`, `agent.baseline` and `evaluation/run_comparison.py`
  return 1 when integrity fails or the verifier fails; review flags never
  change the exit code. `agent.main` previously returned 0 for any completed
  run. `mechanical_checks_passed` is kept, with the meaning of
  `integrity_passed`.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- Adaptive outputs: each run writes to its own folder,
  `<reports-dir>/run_<timestamp>/` (`research_state.json`,
  `human_review.csv`, the report artefacts). The controller no longer writes
  `literature_report_<timestamp>.txt`; `agent/main.py` saves the reports.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- Both reports split "Supporting Publications" into References (cited
  publications) and Bibliography (every other publication in the evidence).
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- The usage ledger records Crossref requests as the unbudgeted, unpriced
  component `crossref`.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- Remediation log: the "Fixed in branch" status is removed. A PR's final
  documentation commit sets its entries to Fixed with the PR number, before
  the merge (`CLAUDE.md` Pull requests rule). R-003 marked Fixed (PR #1).
  A new test checks that every row of the log table has 8 cells, unique IDs
  and a defined status.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- `CLAUDE.md` and `evidence/README.md`: test evidence is produced before
  hand-over instead of after the merge. The full suite runs on the PR's
  final documentation commit, and the evidence is the PR's last commit,
  adding files under `evidence/` only. If `main` moves before the merge, it
  is merged in again and the evidence replaced.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- `evaluation/data/human_annotations/README.md`: the R2 definition and the
  sentence about R2's separate planner sheet are removed, since no included
  file contains R2's scores.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- R-001, R-009, R-012 and R-014 remediation entries marked Fixed, with
  post-merge test evidence (`evidence/tests/2026-12-18_c273adb_pytest.txt`,
  369 passed). ([PR #7](https://github.com/natinat/ia_individual_submission/pull/7))
- Default limits are the same for every entry point: 3 iterations, 40 API
  calls, 100,000 tokens and 3 results per query (previously 1 iteration,
  20 calls and 15,000 tokens in `agent/main.py`, with other values elsewhere).
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- Baseline: synthesis uses the shared estimator, sends the full 4,000-token
  output allowance and checks the response is complete. If the allowance does
  not fit, synthesis is skipped (`token_preflight_limit_reached`, with a
  reason) instead of running with a shrunken output limit. Baseline results
  from before this change are not directly comparable under tight budgets.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- Baseline: the `--input-usd-per-million`, `--output-usd-per-million` and
  `--retrieval-usd-per-call` options are removed; cost comes from one shared
  price setting per model.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- An incomplete or unparseable assessment response is now a recorded failure
  (`assessment_status = failed`, with the reason) and the report is still
  written; previously it raised.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- `CLAUDE.md`: the pre-commit secret check scans only added lines, allows test
  placeholders with the documented `offline-test-` prefix, and must block the
  commit on any match.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- R-013 remediation entry marked Fixed, with post-merge test evidence
  (`evidence/tests/2026-12-18_06f3638_pytest.txt`, 330 passed).
  ([PR #5](https://github.com/natinat/ia_individual_submission/pull/5))
- `.gitignore` keeps log files under `evidence/` tracked
  (`!evidence/**/*.log`), so that test and run outputs can be cited. The
  `reports/` folder and `.env*` files stay ignored.
- `.env.example` now states that it must only contain placeholder values.
- `CLAUDE.md`: pull request conventions (PR number recorded before handing a PR over
  for merging), and the R-008 and R-010 remediation entries marked Fixed.
  ([PR #3](https://github.com/natinat/ia_individual_submission/pull/3))

### Fixed

- The statuses and test evidence of PR #20, which was merged before its final
  docs commit was pushed: R-002 and R-026 set to Fixed, the R-013 note and the
  changelog links name PR #20, with the test evidence for the final docs commit.
  ([PR #21](https://github.com/natinat/ia_individual_submission/pull/21))
- R-023 (Resolved, no code change): offline re-verification gave false
  re-render failures. Its cause is corrected: besides later layout changes,
  the saved state holds the Crossref usage recorded during verification.
  ADR-004 records that the check is valid at run time and how a saved run is
  re-verified offline: with its recorded code version, from the state with
  that usage removed.
  ([PR #18](https://github.com/natinat/ia_individual_submission/pull/18))
- R-025 gave the number of cited statements as 39; all 40 statements of the
  review sample cite at least one publication (12 cite one, 28 several).
  ([PR #17](https://github.com/natinat/ia_individual_submission/pull/17))
- R-025 (Fixed): citation relevance now has a human validation for every
  citation in the experiment-v1 review sample, not only single-citation
  statements.
  ([PR #17](https://github.com/natinat/ia_individual_submission/pull/17))
- The report verifier no longer checks the wording of the generated text (the
  sufficiency wording and "N studies" counts). These checks were not part of
  the agreed design, where report consistency means the report compared with
  the saved state, and they raised false flags. `text_flags`, the
  `consistency_flags` metrics and the flag lines in `report.md`, `report.html`
  and the console are removed; verifier version 3. Whether the text and the
  sufficiency level are right is judged offline (ADR-004, R-021). This resolves
  R-020 by removing the check.
  ([PR #13](https://github.com/natinat/ia_individual_submission/pull/13))
- The adaptive workflow keeps each publication's venue, so the verifier
  compares the same fields with Crossref in both systems (R-017, ADR-004).
  ([PR #11](https://github.com/natinat/ia_individual_submission/pull/11))
- Run time and API latency cover the same span: the verifier's Crossref
  requests are reported with the verification time, separately (R-018).
  ([PR #11](https://github.com/natinat/ia_individual_submission/pull/11))
- The HTML report shows the research plan and evidence coverage, rendered from
  the state for both systems (R-019, ADR-004).
  ([PR #11](https://github.com/natinat/ia_individual_submission/pull/11))
- R-004: the report verifier in the design is implemented, and both systems
  are checked by the same code (ADR-004).
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- R-005: both systems produce an HTML report and print its link (ADR-004).
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- The adaptive report ignored `--reports-dir` and was written to the
  repository's `reports/` folder; it now goes into the run folder.
  ([PR #8](https://github.com/natinat/ia_individual_submission/pull/8))
- R-001: the adaptive agent reserves budget for its final assessment, so a
  run that collects relevant evidence no longer ends with the assessment
  skipped for lack of budget (ADR-002).
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- R-009: default limits were defined in several places with inconsistent
  values; there is now one source (`DEFAULT_LIMITS` in `agent/api_usage.py`).
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- R-012: API usage was recorded only as run totals; a per-call usage ledger
  shared by both systems now records every attempt, and the totals are
  derived from it.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- R-014: the pre-commit secret check's failure could be hidden by a pipe; the
  check and its rule are corrected.
  ([PR #6](https://github.com/natinat/ia_individual_submission/pull/6))
- R-008: `requirements.txt` now lists pytest and bounds the OpenAI SDK to the
  tested major version (`openai>=3.0,<4`), and `requirements-lock.txt`
  records the exact package versions from a passing test run (Python 3.12.16,
  macOS arm64) for exact reproduction. ([PR #2](https://github.com/natinat/ia_individual_submission/pull/2))
- R-010: the Python version requirement is stated consistently (3.10+
  required, 3.12 tested) and enforced: `agent/__init__.py` raises a clear
  error on Python older than 3.10, `.python-version` names 3.12, and the
  README setup creates the environment with `python3.12`. ([PR #2](https://github.com/natinat/ia_individual_submission/pull/2))

## [group-submission]

Group B baseline: the code as submitted for the group assignment, and the
starting point of individual development
([tag `group-submission`](https://github.com/natinat/ia_individual_submission/tree/group-submission)).

[Unreleased]: https://github.com/natinat/ia_individual_submission/compare/group-submission...main
[group-submission]: https://github.com/natinat/ia_individual_submission/tree/group-submission

🤖 *This was generated with Claude Code with the repository owner's input, review and edits*