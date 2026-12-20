# IA_PCOM7E_Group_B

University of Essex Intelligent Agents (IA_PCOM7E), Group B: an LLM-powered agent for preliminary academic literature exploration. It assists human research; its output is not a comprehensive systematic review or verified academic synthesis.

The controller coordinates input parsing, research planning, OpenAlex retrieval, screening and subquestion mapping, coverage and assessment, controlled search/plan revision, and report writing. Reports contain the evidence and execution record. Prompts, decision rules, API models and execution limits are defined in the source.

## Provenance and individual development

This codebase began as the group submission of Group B, a group of four members, for the University of Essex Intelligent Agents module (IA_PCOM7E).

The repository owner was the primary author of the code: 7 of the 8 commits up to the tag were authored by the repository owner, and the initial commit by another group member. The other members contributed to the design, evaluation and report, largely outside git. [CONFIRM: that this general wording describes the other members' contributions accurately.]

The history up to and including the tag [`group-submission`](https://github.com/natinat/ia_individual_submission/tree/group-submission) (commit `32caa6e`) is the group work. Everything after that tag is the repository owner's individual development. It is listed in [CHANGELOG.md](CHANGELOG.md) and can be viewed as a diff at [group-submission...main](https://github.com/natinat/ia_individual_submission/compare/group-submission...main).

## Development records

- [CHANGELOG.md](CHANGELOG.md): every change since the group submission.
- [docs/decisions/](docs/decisions/README.md): Architecture Decision Records for significant design decisions.
- [docs/remediation_log.md](docs/remediation_log.md): issues found in testing, review and feedback, with cause, fix and verification.
- [evidence/](evidence/README.md): committed test, run and comparison outputs, named by date and commit.

## Use of AI tools

[TO COMPLETE: per the course's AI-use guidance]

## Repository structure

```text
agent/                    Active agent package
  main.py                 Interactive entry point
  controller.py           Workflow and operational limits
  shared_state.py         Validated research/execution state
  planner.py              Research planning and revision
  openalex_retrieval.py    OpenAlex retrieval and CSV export
  screening_judge.py      Relevance screening and subquestion mapping
  assessment_judge.py     Research-level sufficiency and next actions
  api_usage.py            API usage and budget tracking
  input_parser.py         Research question and filter parsing
  report_write.py         Report formatting without LLM calls
  verifier.py             Report verifier shared by both systems (ADR-004)
  crossref.py             Crossref lookups and field comparison for the verifier
  report_html.py          Self-contained HTML report
  report_finalise.py      Saves the draft, verification and final reports
evaluation/               Evaluation scripts and experiment support
  relevance_judge.py      Judge still used by evaluate_relevance
  sufficiency_judge.py    Judge still used by sufficiency experiments
  crossref_smoke.py       Live Crossref check for a few DOIs (run only when approved)
  data/                   Preserved CSV/XLSX/JSON datasets and saved results
tests/                    Existing offline test and report scripts
archive/                  Superseded implementations retained for reference
reports/                  Generated reports and agent state (Git-ignored)
README.md
requirements.txt
requirements-lock.txt
.python-version
.gitignore
.env.example
```

`archive/` contains the older assessment implementation, few-shot relevance judge and standalone subquestion mapping judge. None is imported by the active agent or current evaluation scripts. The older relevance and sufficiency judges remain in `evaluation/` because evaluation scripts still use them. The old `coverage.py` and superseded tests are archived; active coverage counts are calculated by the controller.

## Setup

Python 3.10 or newer is required; the project is tested on Python 3.12 (`.python-version`). From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python --version            # must show 3.10 or newer
python -m pip install -r requirements.txt
cp .env.example .env
```

On macOS, plain `python3` may be Apple's Python 3.9, which is too old. Name the interpreter explicitly as above (for example Homebrew's `python3.12`). The `agent` package stops with a clear error on Python older than 3.10.

`requirements.txt` lists the direct dependencies with minimum versions. `requirements-lock.txt` records the exact versions from a passing test run (macOS arm64, Python 3.12.16); for exact reproduction, install it with `python -m pip install -r requirements-lock.txt` instead.

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` and copy with `Copy-Item .env.example .env`.

Set your own `OPENAI_API_KEY` in the root `.env`; `OPENALEX_API_KEY` is optional. `CROSSREF_MAILTO` is optional too: set it to a contact email address so that the report verifier's Crossref requests use Crossref's polite pool, as Crossref recommends; without it they use the public pool. Never commit real credentials. The agent loads the root `.env` through python-dotenv. Components that instantiate OpenAI clients during import require an API key even for some offline commands; a dummy key is sufficient when all API operations are mocked. The legacy relevance evaluator expects `OPENAI_API_KEY` in the process environment.

Dependencies include the OpenAI SDK, Pydantic, python-dotenv, requests, scikit-learn, openpyxl (workbook evaluations) and pytest (offline tests). No dependency installation is needed if your environment already has them.

## Run the agent

Adaptive assessment format 3 uses the baseline's structured categories (`claims`, `evidence_gaps`, `limitations`, `contradictions`, `recommendations`, cited `assessment`, and `evidence_sufficiency`). One assessment call receives screened findings/gaps plus titles and abstracts, and performs a model self-check before synthesis. Nonempty abstracts are required; this is not independent verification and human source checking remains necessary. `assessment_results.assessment_format_version` is 3, with `assessment_status` equal to `completed`, `no_evidence`, `skipped_budget`, or `failed` after assessment processing. Unavailable assessments are reported explicitly instead of as empty findings. Historical unversioned or version-1 states retain their legacy renderer and do not require migration.

**Evidence sufficiency (ADR-006).** Both systems give one of three levels against the research question, with the same definitions in their instructions:

- **Sufficient:** the abstracts support a qualified answer to the research question as a whole; each essential aspect is addressed by at least one cited publication. Limitations may remain and do not lower the level by themselves.
- **Partial:** the abstracts answer some aspects, but at least one important aspect has no supporting evidence in this sample; the assessment names those aspects.
- **Insufficient:** the abstracts do not support an answer to the question or any important part of it.

Both reports show "Evidence sufficiency (model assessment): <level>" with the definition in plain words. With no screened-relevant evidence the level is `insufficient`, set by rule. The level is stored in the state (with its source, `model` or `rule`), in `verification.json` and in `comparison.json`. States from before format 3 keep their yes/no `evidence_sufficient` and its original wording, and are not mapped to a level. Whether a level is right is judged offline, in the human Agree / Disagree review.

The assessment evaluators read format 3 only and validate abstracts before any paid calls; inputs in the yes/no sufficiency format are refused, not converted (see `evaluation/README.md`). Workbook outputs record the format version and assessment status alongside structured claim/citation fields. `--legacy-input` preserves prose abstracts and converts historical SQ IDs in memory; source workbooks and prior annotations remain unchanged. The synthetic scenarios in `evaluation/evidence_scenarios.json` and `evidence_scenarios_v2.json` are preserved; format-3 scenarios are deferred until these evaluations are next needed (ADR-006). Token-budget controls remain unchanged.

Run package commands from the repository root:

```bash
python -m agent.main
```

Enter a research question at the prompt. You may include a minimum citation count and publication year range. By default, minimum citations is zero and years are unrestricted.

For an exact question with explicit filters, skip the LLM input parser using:

```bash
python -m agent.main --structured-input --question "How do bedtime routines affect children's sleep?" --min-citations 5 --year-from 2015 --year-to 2026
```

The filter flags require `--structured-input`; omitted filters mean zero minimum citations and unrestricted years. This mode still runs the normal planner, retrieval, screening and assessment workflow, including their API calls. Natural-language parsing remains the default. Saved state runtime includes input parsing and controller execution, excluding time waiting for interactive input. Parser API usage remains outside the controller's request/token counters; it is recorded in the usage ledger and reported on a separate line (R-011).

Review the CLI limits before a live run. The defaults come from one place (`DEFAULT_LIMITS` in `agent/api_usage.py`) and are the same for every entry point: `max_iterations=3`, `max_api_calls=40`, `max_tokens=100000` and `max_results_per_query=3`. Override them with `--max-iterations`, `--max-api-calls`, `--max-tokens` and `--max-results-per-query`. `--max-output-tokens` (default 6,000) caps the output of the final assessment call; for a reasoning model it includes the reasoning tokens. Every LLM call uses one model, `gpt-6-luna` (`DEFAULT_MODEL`), with temperature 0 and reasoning effort `none` (`REASONING_EFFORT`; the model rejects temperature 0 at its default effort, R-016), both set in `agent/api_usage.py` (ADR-005). These limits are application safeguards checked between requests, not provider or account spending caps; changing them can change cost and completeness. OpenAI calls require available API credits, and retrieval requires internet access.

**Assessment reserve.** The agent keeps enough budget for its final assessment (ADR-002). Before each search and each requery, it estimates the cost of that step, of screening its results and of the assessment afterwards, and stops searching if they would not all fit. Such a run ends with the status `stopped_for_assessment_reserve` (separate from `operational_limit_reached`), and the assessment still runs. Estimates start from a conservative byte count and then use the tokens per byte observed in the run. If the budget is too small for even one search with screening and the assessment, the run continues without the reserve, as before, and the state and report carry a warning. An incomplete or unparseable assessment response is recorded as `failed` with the reason; no partial result is used. Each report lists API usage by component (calls, tokens, latency and an estimated cost from list prices, not a billing figure) and an estimate check (estimated against actual tokens per component).

Each run writes to its own folder, `reports/run_<timestamp>/` (change the parent with `--reports-dir PATH`). It holds `research_state.json`, `human_review.csv` and the report artefacts described under [Report verification and the HTML report](#report-verification-and-the-html-report). The run prints the path of the state, the review file and the HTML report.

Adaptive CLI runs automatically save `human_review.csv` in the run folder and print its path. The state's `human_review_path` records that location. Completed format-2 assessments use the same 11 columns and item categories as baseline `human_review.csv`, including each statement's explicit citations and cited abstracts. Human scores, attribution judgments, supporting quotes, reviewer/date and notes remain blank. OpenAlex short IDs and URLs are matched for evidence lookup without changing the saved citation text. This deterministic export makes no API calls and does not verify claim support. Empty, skipped or failed assessments, and historical formats, do not generate invented review items.

Comparison runs record the adaptive review path in `comparison.json`, alongside the baseline file. A skipped/unavailable assessment produces headers only; check assessment status in the saved state. Existing review files are preserved to protect annotations; each run has its own folder. The existing sleep comparison and its manually created review file are not regenerated.

If input parsing, controller execution or final-state validation raises an exception, the entry point tries to save `failed_research_state_<timestamp>.json` and a matching incomplete `.txt` report. The JSON contains `state` (raw partial data with failed status) and `failure` (stage and exception type). Snapshots deliberately bypass final-state validation so invalid results can still be inspected. The original exception is re-raised. These snapshots are diagnostic artifacts, not automatic resume files. No exception messages, API credentials or HTTP headers are added to snapshots. Filesystem/report errors are reported without replacing the original failure.

### Report verification and the HTML report

Both systems finish the same way (ADR-004). After the draft report is rendered, one shared, deterministic verifier checks it, and each run saves:

- `report_draft.md`: the report as rendered, before any correction
- `verification.json`: every issue the verifier found, and the metrics the comparison uses
- `report.md`: the draft unchanged, followed by a "Verification" section
- `report.html`: a self-contained page for a human reader (no JavaScript or external assets), which opens directly in a browser
- `crossref/`: the Crossref responses the run used, so its results can be reproduced

Each run prints `Report: file://...`; open that link, or the `report.html` file, in a browser. Both reports end with "Supporting Publications": **References** lists the cited publications and **Bibliography** every other publication the run used as evidence; in `report.html` that second list is headed "Retrieved but not cited". `report.html` also shows the research plan and the evidence coverage, with each status as a plain sentence beside the raw value. The run summary gives the run time with the API latency within it, and the verification time separately.

The verifier checks:

- **Citation integrity:** each cited ID leads to the record (ID, title, authors, year, DOI) that was supplied to the final synthesis call.
- **Bibliographic accuracy:** each publication's DOI is looked up on Crossref, and its title, authors, year and venue are compared. The outcome is `verified`, `conflict_found` or `unresolved` (with a reason such as `no_doi`, `not_found` or `ambiguous_field`).
- **Report consistency:** the report's headings, counts, statuses, evidence-sufficiency level, citations and reference lists are compared with the saved state, and the report is re-rendered from the state and must match.

It does not read the wording of the generated text, it does not check whether a source supports a claim (claim support), and it does not edit the generated text. Claim support and whether the sufficiency level is right are checked offline, on a sample, by a human annotator (Agree / Disagree) and an LLM verifier. Works whose DOI is not registered with Crossref, such as many preprints and datasets, stay `unresolved`.

`integrity_passed` (and `mechanical_checks_passed`, kept with the same meaning) is false only for a failure that can come from a bug in our code: a citation-integrity failure, a report that disagrees with the state, a failed structure check, or, in the baseline, an invalid selection or a metadata mismatch. Then `agent.main`, `agent.baseline` and `evaluation/run_comparison.py` exit with 1. Bibliographic conflicts and `unresolved` references are for review and never change the exit code.

Crossref requests are recorded in the usage ledger as the unbudgeted component `crossref` and cached in `.cache/crossref/` (Git-ignored). Tests mock Crossref; `evaluation/crossref_smoke.py` makes live requests and is run only when approved.

Successful retrievals are retained as unscreened publications if a later request fails or the budget expires before screening. They do not count toward relevant-publication coverage until screened.

Requery requests include `target_diagnostics` for undercovered subquestions: `subquestion_id`, cumulative unique `retrieved_count`, `screened_count`, `relevant_count` (overall-question relevance score >=3), and `relevance_rate` (relevant/retrieved, as a fraction from 0 to 1). The rate is `null` for zero retrievals or incomplete screening, so unscreened papers are not interpreted as irrelevant. Associations identify which searches retrieved a publication; they do not prove it answers an individual subquestion. Final states preserve diagnostics for all subquestions in `retrieval_diagnostics`. The stopping threshold remains two relevant publications per subquestion.

Subquestion IDs use the exact lowercase format `subq1`, `subq2`, etc. The planner response schema enforces `^subq[1-9][0-9]*$`; its initial prompt requests consecutive IDs in order. Requery preserves the original IDs. Case/whitespace correction for query references remains available when it unambiguously matches a declared canonical ID, but different prefixes (`SQ1`/`sq1`) are not translated. Active examples, JSON fixtures and tests use the canonical prefix. Historical workbooks and saved results are preserved: old planner/assessment inputs with other prefixes require migration in a separate copy, updating subquestions, query mappings, targets, diagnostics and gap keys together before reuse. Historical result rows must not be silently relabelled or mixed with migrated inputs in a cached rerun.

The requery prompt asks for a different evidence angle or controlled relaxation of restrictive search wording, rather than cosmetic synonym substitutions. Counts are heuristics; the defining exposure and outcome, original question, subquestions and evidence eligibility remain fixed. No lexical-novelty rejection rule is added. Initial planning accepts 2–4 subquestions, using as few as needed for adequate coverage; screening and assessment prompts/schemas are unchanged.

Prior root-level `output.json` and `output.txt` snapshots remain preserved under `evaluation/data/`. Reports and new run snapshots are Git-ignored.

## Run the fixed-search baseline and adaptive agent

To run both workflows with one command and matching inputs:

```bash
python -m evaluation.run_comparison \
  --question "How does generative AI affect critical thinking among undergraduate students?" \
  --year-from 2020 --year-to 2026 \
  --output-dir reports/comparison_01
```

This command makes live API calls for both systems. It runs the adaptive agent first using structured input, then the baseline, without changing their judges. Defaults are the shared ones above: 40 API calls, 100,000 tokens and 3 results per query **per workflow**, plus 3 adaptive iterations (the baseline has no iterations). Pass `--max-iterations 1` to disable adaptive requery. Other shared settings are `--min-citations`, `--year-from`, `--year-to`, `--max-api-calls`, `--max-tokens`, `--max-results-per-query` and `--max-output-tokens` (the final-call output allowance for both workflows, default 6,000). `comparison.json` records every limit and a per-component usage summary for each workflow. Baseline-only options include repeated `--query`, `--max-queries` and `--max-selected`.

Choose a new output directory for every comparison. `comparison.json` records the shared inputs, individual settings, code fingerprint, run statuses, usage and output paths; it is saved before running and updated after each workflow. The adaptive run folder goes under `adaptive/` and the baseline artifacts under `baseline/`; `comparison.json` records each workflow's verification summary and the paths of its reports, and the runner prints both report links. If the adaptive workflow raises an exception, the runner records its type and any saved failure snapshot, then still attempts the baseline. Ctrl+C stops the comparison and skips any workflow not yet started. Exit status is 1 for a failed workflow, an incomplete baseline or a failed integrity check (ADR-004), and 130 for interruption. Adaptive operational limits remain normal controller outcomes; check the manifest and assessment to judge completeness. The runner does not calculate quality metrics or make the two evidence-selection/synthesis methods identical.

The baseline has its own entry point. It uses fixed queries, selects the first eligible publications in query/provider order (up to eight), and produces a one-pass synthesis. It does not call the adaptive planner, screening judge or assessment judge. The adaptive workflow retains its existing judges and relevance-based assessment inputs.

Use the same exact question, publication filters and explicit limits for both runs. For example, run these commands from the repository root in the same terminal:

```bash
research_question="How does generative AI affect critical thinking among undergraduate students?"

python -m agent.main \
  --structured-input --question "$research_question" \
  --min-citations 0 --year-from 2020 --year-to 2026 \
  --max-results-per-query 3 --max-api-calls 40 --max-tokens 100000 \
  --max-output-tokens 6000 \
  --reports-dir reports/comparison_01/adaptive

python -m agent.baseline \
  --question "$research_question" \
  --min-citations 0 --year-from 2020 --year-to 2026 \
  --max-results-per-query 3 --max-api-calls 40 --max-tokens 100000 \
  --max-output-tokens 6000 \
  --output-dir reports/comparison_01/baseline
```

Both commands make live API calls and may incur charges. The limits above are explicit comparison settings, not changes to either system's defaults or hard spending caps. Equal limits do not imply equal actual usage. Both systems reserve budget for their final call in the same way (ADR-002). The baseline reserves one request for synthesis and estimates its cost, including the full output allowance, before the call. If the estimate does not fit, it skips synthesis with the status `token_preflight_limit_reached` and a reason, rather than shrinking the output limit. Inspect the saved status and failure metadata before interpreting any report.

Without `--query`, the baseline searches using the question as its single query. To supply several predefined searches, repeat `--query "search text"` (up to `--max-queries`, default four). That option limits supplied queries; it does not generate queries. Choose and record fixed queries before inspecting the adaptive results if comparing independent systems.

The baseline output directory must not already exist; use a new comparison directory for each run. It saves `state.json`, `evidence.json`, `evidence.csv`, `verification.json`, `report_draft.md`, `report.md`, `report.html`, `crossref/` and `human_review.csv`. A `synthesis_request.json` file is also saved when synthesis is attempted. The adaptive run folder, with its reports, goes under `reports/comparison_01/adaptive`.

These runs compare complete workflows, including different evidence selection and synthesis methods. They do not isolate search quality. The verifier checks both systems the same way, but not whether a source supports a claim; use the report, saved abstracts and human-review CSV for qualitative review.

Shared retrieval retains its existing OpenAlex `has_abstract:true` filter and keeps English publications only (`language:en`). The baseline additionally retains any returned records whose reconstructed abstract is empty so it can document their exclusion. The adaptive workflow continues to discard those records by default.

OpenAlex HTTP-success responses are validated before publication data reaches either workflow. A valid `results: []` means an empty search. Invalid JSON, a missing/non-array `results` field, excess results, invalid work IDs/titles or malformed consumed metadata raise `OpenAlexResponseError`. The whole affected batch is rejected rather than silently dropping malformed records or passing a partial batch to the judges. Optional metadata may be missing/null, and extra API fields are ignored. Validation failures are not retried; they propagate into the normal failure snapshots, with error text limited to field names and result indices rather than response contents. HTTP timeouts/retries and per-attempt request accounting remain unchanged.

Offline baseline checks:

```bash
python -m pytest -q tests/test_baseline.py tests/test_openalex_retrieval.py
```

## Offline checks

With the existing development environment activated:

```bash
python -m pytest -q tests
```

The suite requires pytest and the project dependencies. `tests/conftest.py` supplies a dummy OpenAI key and blocks socket connections and DNS for each test. It does not require real API credentials or an internet connection. No dependencies are automatically installed by these checks.

Checks include:

- Unit and controller integration tests for planning, screening, assessment, retrieval, input handling and reporting.
- SDK-generated schemas for all four active API response models: input parsing, planning, screening and final assessment. These local checks require closed objects, complete required-field lists and resolvable local references; they are not a replacement for server validation.
- End-to-end runs through the real input parser, controller, API usage tracker, SDK JSON parsing, validators and report/state saving. Only HTTP responses are mocked with synthetic JSON; no agent stage is replaced with a prevalidated result.
- Coverage completion, targeted requery (including case-normalised IDs), duplicate retrieval, iteration/API/token limits and empty OpenAlex results.
- Rejection of unknown IDs, repeated queries, duplicate gaps, missing screening/assessment fields and malformed JSON, plus preservation of partial state after a retrieval HTTP error.
- Original exceptions still propagate even if saving partial progress fails.

The local transport tests use the HTTP client dependency already installed with the OpenAI SDK (`httpx2` or `httpx`). The schemas and parsing are exercised locally; model behavior, service availability and live API acceptance remain unverified until a separately approved live test.

## Run the experiment (ADR-003)

The experiment compares the two systems on the four questions of `evaluation/experiment/questions.json`, with the plan, measures and decision rule fixed in [ADR-003](docs/decisions/ADR-003-experiment-plan.md). The runs and the judge make paid API calls. The steps, in order, from the repository root:

```bash
# 1. The runs: 24 in all, from the tag experiment-v1 with a clean working tree.
git checkout experiment-v1
python -m evaluation.experiment.run_experiment --output-dir reports/experiment-v1 --plan   # order and settings; runs nothing
caffeinate -is python -m evaluation.experiment.run_experiment --output-dir reports/experiment-v1
# After an interruption, continue the same experiment:
caffeinate -is python -m evaluation.experiment.run_experiment --resume reports/experiment-v1

# 2. The blinded review sheet from the run-1 reports (seed recorded in ADR-003).
python -m evaluation.experiment.make_review_sheet --experiment reports/experiment-v1 --seed 20261220 --output-dir reports/experiment-v1-review

# 3. The LLM judge, before the human review: estimate first, then run.
python -m evaluation.experiment.report_judge all --experiment reports/experiment-v1 --estimate --output reports/experiment-v1-judge/judge_all.json
python -m evaluation.experiment.report_judge all --experiment reports/experiment-v1 --output reports/experiment-v1-judge/judge_all.json
python -m evaluation.experiment.report_judge sample --items reports/experiment-v1-review/review_items.json --output reports/experiment-v1-judge/judge_sample.json

# 4. The human review of review_sheet.xlsx, without the judge's output; then the analysis.
python -m evaluation.experiment.analyse --experiment reports/experiment-v1 --sheet reports/experiment-v1-review/review_sheet.xlsx \
  --key reports/experiment-v1-review/review_key.json --judge-sample reports/experiment-v1-judge/judge_sample.json \
  --judge-all reports/experiment-v1-judge/judge_all.json --output-dir reports/experiment-v1-analysis
```

- **Freeze.** `run_experiment.py` refuses to run unless HEAD is the tag `experiment-v1` and the working tree is clean. `--dry-run-unfrozen` lifts the check for trials; its outputs say so and are not experiment data. The output folder must be new.
- **Progress log.** Both systems print one line per step and save the same lines as `run_log.txt` in each run's folder. `--quiet` turns the printing off; the file is always written, and a run's state and reports are the same either way.
- **Resume.** `--resume DIR` keeps every counted run and never redoes it. A run cut off midway is tried once more in a new folder; after a second interruption the experiment stops for a decision (exit code 2). Resume refuses if the code version, settings, questions, number of runs or mode differ, and `experiment.json` records each resume. An infrastructure failure (no output, a service unavailable) is re-run once; any run that completes counts as it is.
- **Staying awake.** `caffeinate -is` (macOS) keeps the machine from sleeping while the command runs, on mains power; it needs no other setting. Keep the lid open.
- **Judge.** See [evaluation/README.md](evaluation/README.md#experiment-report-judge-adr-003) for its resume, limits and cost.
- **Analysis.** `analyse.py` refuses an unfinished experiment or judge file and writes `results.json` and `summary.md`.

## Evaluations

See [evaluation/README.md](evaluation/README.md) for current judge interfaces, workbook compatibility, preserved legacy benchmarks and runnable commands.

Validate current inputs without API calls:

```bash
python -m evaluation.evaluate_screening --validate
python -m evaluation.evaluate_screening_sample --input evaluation/data/screening_judge_deduplicated_76.xlsx --validate
python -m evaluation.evaluate_assessment --input archive/assessement_evaluation_sample.xlsx --rows 3 --legacy-input --validate
python -m evaluation.evaluate_evidence_sufficiency --validate
```

Current Screening Judge evaluations write relevance, key findings and per-subquestion gaps. Current Assessment Judge evaluations write semantic synthesis and evidence sufficiency; they do not predict controller actions. Existing labels/results are retained in separate columns and output files.

Assessment row 2 is incomplete: its mappings reference ten publications absent from the exported evidence. Fix that input before attempting a paid run for that row. Both supplied screening workbook layouts are supported.

Actual judge evaluations incur OpenAI API usage. Historical relevance and action-based sufficiency scripts are explicitly labelled legacy and retain their original methodology; their outputs should not be presented as current-judge performance.

## Limitations

The agent relies primarily on metadata and abstracts. Coverage is an operational indicator, not proof of comprehensive evidence. LLM judgements can be inaccurate, and execution limits can stop searches early. Reports require human verification: the report verifier checks citations, bibliographic details and consistency with the run, not whether the sources support the claims.

## External services

Publication metadata comes from [OpenAlex](https://openalex.org/). The report verifier looks up DOIs with the [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) to check each publication's bibliographic details.
