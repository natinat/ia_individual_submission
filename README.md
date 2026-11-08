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
  coverage.py             Deterministic coverage calculation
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

`archive/` contains the older assessment implementation, few-shot relevance judge and standalone subquestion mapping judge. None is imported by the active agent or current evaluation scripts. The older relevance and sufficiency judges remain in `evaluation/` because evaluation scripts still use them. `coverage.py` remains active in `agent/`.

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

Review limits in `agent/main.py` before a live run. Current values are `max_iterations=3`, `max_api_calls=30`, `max_tokens=60000`, and `max_results_per_query=3`. These are application safeguards; changing them can change cost and completeness. OpenAI calls require available API credits, and retrieval requires internet access.

The controller saves timestamped `reports/literature_report_*.txt` files. The entry point also saves the validated final state to `reports/output.json` and `reports/output.txt` and prints it. Paths are anchored to the repository location. Prior root-level `output.json` and `output.txt` snapshots are preserved under `evaluation/data/` for reproducibility and report testing. Existing files in `reports/` remain on disk and are excluded from Git.

## Tests

The assessment/controller tests mock API operations. The report script reads the saved state and formats it without calling APIs:

```bash
python -m unittest discover -s tests -v
python -m tests.test_report_write
```

For an environment with no real key, prefix the unittest command with `OPENAI_API_KEY=offline-test-key` (PowerShell: set `$env:OPENAI_API_KEY = "offline-test-key"` first). Never use this placeholder for live evaluation or agent runs.

Known baseline issue: the preserved `evaluation/data/mock_assessment_responses.json` predates the required `synthesised_findings_gaps` field in `LLMAssessment` and `AssessmentResult`. The existing assessment/controller tests raise validation errors for this missing field. This mismatch existed before reorganisation; fixtures and agent schema are retained unchanged. The report smoke script still runs. The stop-status/schema mismatch has since been fixed: successful stops use `evidence_sufficient`. See `evaluation/REORGANISATION_VALIDATION.md` for validation evidence and limits.

## Evaluations

These scripts run separately from the agent. Most judge evaluations make paid OpenAI calls; run them deliberately. Package execution replaces direct `python filename.py` commands.

List assessment scenarios without an API call:

```bash
python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --list
```

Examples that call APIs:

```bash
python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --rows 4 --output reports/assessment_results.xlsx
python -m evaluation.evaluate_screening_sample --input evaluation/data/screening_judge_deduplicated_76.xlsx --limit 4 --output reports/screening_results.xlsx
python -m evaluation.evaluate_screening
python -m evaluation.evaluate_relevance
python -m evaluation.evaluate_sufficiency
python -m evaluation.evaluate_sufficiency_consolidated
python -m evaluation.evaluate_sufficiency_revise_plan
python -m evaluation.evaluate_sufficiency_test2
```

For workbook scripts, explicit relative `--input` and `--output` paths are relative to your working directory. Default output names remain `<input>_assessed.xlsx` and `<input>_results.xlsx`; existing result workbooks may be resumed by the screening evaluator. Use a separate output path to retain prior results.

The relevance evaluator reads `evaluation/data/relevance-test-3.csv` and writes `evaluation/data/relevance-test-3-zeroshots.results.csv`, retaining its previous overwrite behavior. Back up existing results before rerunning. It computes precision, recall, F1 and score agreement against human labels. Sufficiency scripts are experimental harnesses, not independently validated accuracy benchmarks.

```bash
python -m evaluation.prepare_sufficiency_publications
python -m agent.openalex_retrieval
```

These retrieval commands contact OpenAlex and write `evaluation/data/sufficiency_candidate_publications.csv` and `evaluation/data/openalex_publications.csv`, respectively. They retain their previous overwrite behavior and do not call OpenAI. All supplied datasets and saved evaluation results remain versioned; the Git ignore rules do not exclude `evaluation/data/`.

## Limitations

The agent relies primarily on metadata and abstracts. Coverage is an operational indicator, not proof of comprehensive evidence. LLM judgements can be inaccurate, and execution limits can stop searches early. Reports require human verification; full synthesis and source verification remain outside the reporting scope.
