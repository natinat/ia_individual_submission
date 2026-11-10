# IA_PCOM7E_Group_B

University of Essex Intelligent Agents (IA_PCOM7E), Group B: an LLM-powered agent for preliminary academic literature exploration. It assists human research; its output is not a comprehensive systematic review or verified academic synthesis.

The controller coordinates input parsing, research planning, OpenAlex retrieval, screening and subquestion mapping, coverage and assessment, controlled search/plan revision, and report writing. Reports contain the evidence and execution record. Prompts, decision rules, API models and execution limits are defined in the source.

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
evaluation/               Evaluation scripts and experiment support
  relevance_judge.py      Judge still used by evaluate_relevance
  sufficiency_judge.py    Judge still used by sufficiency experiments
  data/                   Preserved CSV/XLSX/JSON datasets and saved results
tests/                    Existing offline test and report scripts
archive/                  Superseded implementations retained for reference
reports/                  Generated reports and agent state (Git-ignored)
README.md
requirements.txt
.gitignore
.env.example
```

`archive/` contains the older assessment implementation, few-shot relevance judge and standalone subquestion mapping judge. None is imported by the active agent or current evaluation scripts. The older relevance and sufficiency judges remain in `evaluation/` because evaluation scripts still use them. The old `coverage.py` and superseded tests are archived; active coverage counts are calculated by the controller.

## Setup

Use Python 3.10+ (3.11 or 3.12 recommended). From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` and copy with `Copy-Item .env.example .env`.

Set your own `OPENAI_API_KEY` in the root `.env`; `OPENALEX_API_KEY` is optional. Never commit real credentials. The agent loads the root `.env` through python-dotenv. Components that instantiate OpenAI clients during import require an API key even for some offline commands; a dummy key is sufficient when all API operations are mocked. The legacy relevance evaluator expects `OPENAI_API_KEY` in the process environment.

Dependencies include the OpenAI SDK, Pydantic, python-dotenv, requests, scikit-learn and openpyxl (workbook evaluations). No dependency installation is needed if your environment already has them.

## Run the agent

Run package commands from the repository root:

```bash
python -m agent.main
```

Enter a research question at the prompt. You may include a minimum citation count and publication year range. By default, minimum citations is zero and years are unrestricted.

Review the CLI limits before a live run. Defaults in `agent/main.py` are `max_iterations=1`, `max_api_calls=20`, `max_tokens=15000`, and `max_results_per_query=3`. Override them with `--max-iterations`, `--max-api-calls`, `--max-tokens`, and `--max-results-per-query`. These are application safeguards checked between requests, not hard account spending limits; changing them can change cost and completeness. OpenAI calls require available API credits, and retrieval requires internet access.

The controller saves timestamped `reports/literature_report_*.txt` files. The entry point saves validated final state as `reports/research_state_<timestamp>.json`. Use `--reports-dir PATH` to change the entry point's state/snapshot output directory; the controller's normal report directory remains repository-root `reports/`.

If controller execution or final-state validation raises an exception, the entry point tries to save `failed_research_state_<timestamp>.json` and a matching incomplete `.txt` report. The JSON contains `state` (raw partial data with failed status) and `failure` (stage and exception type). Snapshots deliberately bypass final-state validation so invalid results can still be inspected. The original exception is re-raised. These snapshots are diagnostic artifacts, not automatic resume files. No exception messages, API credentials or HTTP headers are added to snapshots. Filesystem/report errors are reported without replacing the original failure.

Successful retrievals are retained as unscreened publications if a later request fails or the budget expires before screening. They do not count toward relevant-publication coverage until screened.

Prior root-level `output.json` and `output.txt` snapshots remain preserved under `evaluation/data/`. Reports and new run snapshots are Git-ignored.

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

## Evaluations

See [evaluation/README.md](evaluation/README.md) for current judge interfaces, workbook compatibility, preserved legacy benchmarks and runnable commands.

Validate current inputs without API calls:

```bash
python -m evaluation.evaluate_screening --validate
python -m evaluation.evaluate_screening_sample --input evaluation/data/screening_judge_deduplicated_76.xlsx --validate
python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --rows 3 4 5 6 7 8 9 10 11 --legacy-input --validate
python -m evaluation.evaluate_evidence_sufficiency --validate
```

Current Screening Judge evaluations write relevance, key findings and per-subquestion gaps. Current Assessment Judge evaluations write semantic synthesis and evidence sufficiency; they do not predict controller actions. Existing labels/results are retained in separate columns and output files.

Assessment row 2 is incomplete: its mappings reference ten publications absent from the exported evidence. Fix that input before attempting a paid run for that row. Both supplied screening workbook layouts are supported.

Actual judge evaluations incur OpenAI API usage. Historical relevance and action-based sufficiency scripts are explicitly labelled legacy and retain their original methodology; their outputs should not be presented as current-judge performance.

## Limitations

The agent relies primarily on metadata and abstracts. Coverage is an operational indicator, not proof of comprehensive evidence. LLM judgements can be inaccurate, and execution limits can stop searches early. Reports require human verification; full synthesis and source verification remain outside the reporting scope.
