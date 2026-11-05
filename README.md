# IA_PCOM7E_Group_B

Group B project for the University of Essex Intelligent Agents module (IA_PCOM7E): developing an LLM-powered agent to support **preliminary academic literature exploration and information gathering**.

The agent is intended to assist researchers with identifying, assessing and organising potentially relevant publications. It is **not** intended to replace a comprehensive or systematic literature review or human academic judgement.

## Current functionality

The project uses a **single-agent architecture** with an LLM for planning and evaluation, coordinated by a Python controller.

The current workflow is:

1. **Research planning:** break a research question into subquestions and search queries.
2. **Literature retrieval:** search OpenAlex for publication metadata and abstracts.
3. **Relevance assessment:** use an LLM-based judge to score retrieved publications.
4. **Subquestion mapping:** associate publications with relevant research subquestions.
5. **Coverage and sufficiency assessment:** assess which subquestions have evidence and whether more searching is needed.
6. **Controlled iteration:** revise or continue searching subject to configured execution limits.
7. **Draft report:** save a preliminary report containing the research plan, retrieved publications, search history, sufficiency assessments and execution metrics.

The draft report is an **evidence and execution record**, not an academic synthesis. Full synthesis and verification are outside the current reporting scope and may be added for the final module submission.

## Requirements

- Python 3.10+ (recommended; use the version agreed by the group)
- An OpenAI API key with API access and available credits
- Internet access for the OpenAI API and OpenAlex
- Python dependencies used by the project (including `pydantic`, `python-dotenv`, and the OpenAI SDK)

Install dependencies using the repository's `requirements.txt` **if present**:

```bash
python -m pip install -r requirements.txt
```

If the repository does not yet contain a `requirements.txt`, dependencies must be installed for the imported packages in the project modules. The group should add and maintain a requirements file for reproducible setup.

## Setup

1. Clone the repository and open the project folder.
2. Create and activate a virtual environment:

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **Windows (PowerShell)**
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
3. Install the project dependencies.
4. Create a `.env` file in the project root and add your own API credentials (see below).
5. Review the research question and limits in `main.py`.
6. Run the agent.

## API keys and secrets

Create a file named **`.env`** in the repository root (next to `main.py`):

```dotenv
OPENAI_API_KEY=your_openai_api_key_here
# Optional, if you have an OpenAlex API key:
OPENALEX_API_KEY=your_openalex_api_key_here
```

- **Each collaborator must create their own `.env` file** with their own credentials. Do not share personal keys through the repository.
- To **change or rotate a key**, open `.env`, replace the value after `OPENAI_API_KEY=` (or `OPENALEX_API_KEY=`), save the file, and restart the Python process before running again.
- The OpenAI API key is used for LLM-based components; `OPENALEX_API_KEY` is optional for the OpenAlex retrieval module as currently implemented.
- An API key alone does not guarantee available API credits or quota. API billing and usage limits are managed separately from ChatGPT subscriptions.
- **Never commit `.env` or real credentials to GitHub.** Ensure `.gitignore` contains at least:

  ```gitignore
  .env
  .venv/
  __pycache__/
  ```

- A safe `.env.example` containing placeholder values may be committed to document the required variable names.
- If a real key has been committed or exposed, revoke/rotate it through the provider and remove it from the repository history as appropriate.

## Run the agent

From the project root:

```bash
python main.py
```

`main.py` defines the research question, creates the shared research state, configures the controller and starts execution. It also prints the validated final state to the terminal.

The controller saves a timestamped draft report under the **`reports/`** directory, using a name similar to:

```text
reports/literature_report_20261105_205906.txt
```

The report includes the research question, plan, publications, search history, sufficiency assessments and execution information such as **API calls, tokens used, iterations and runtime**. It is based on retrieved metadata and judge outputs; it is not a verified systematic review.

## Change execution limits in `main.py`

**You can adjust the agent's limits directly in `main.py`** before starting a run:

```python
controller = ResearchController(
    max_iterations=1,
    max_api_calls=12,
    max_tokens=8000,
    max_results_per_query=2,
)
```

| Setting | Purpose |
| --- | --- |
| `max_iterations` | Maximum number of research-loop iterations. |
| `max_api_calls` | Maximum tracked LLM API calls permitted by the controller. |
| `max_tokens` | Maximum tracked token usage permitted by the controller. |
| `max_results_per_query` | Maximum publication results requested per search query. |

These are **application-level safeguards**, not account-level spending limits. Raising them may increase API usage, runtime and cost; lowering them may produce incomplete research results. The agent can stop with `operational_limit_reached` before covering every subquestion.

You can also edit the `research_question` variable in `main.py` to investigate a different topic.

## Project modules

| Module | Responsibility |
| --- | --- |
| `main.py` | Entry point and configurable run limits. |
| `controller.py` | Coordinates the research workflow and operational limits. |
| `shared_state.py` | Defines the shared research and execution state. |
| `planner.py` | Generates and revises research plans. |
| `openalex_retrieval.py` | Retrieves publication metadata from OpenAlex. |
| `relevance_judge.py` | Evaluates publication relevance. |
| `subquestion_mapping_judge.py` | Maps publications to research subquestions. |
| `sufficiency_judge.py` | Assesses evidence sufficiency and possible next actions. |
| `report_write.py` | Formats and saves the preliminary literature report without additional LLM calls. |

Some modules are developed by different group members; the table describes their roles in the integrated workflow.

## Offline evaluation

Evaluation scripts are kept separate from normal agent execution. For example:

- `evaluate_relevance.py` evaluates the relevance judge against a labelled dataset and calculates classification metrics, including precision, recall and F1, as well as score agreement.
- `evaluate_sufficiency.py` currently serves as a test harness for sufficiency-judge responses; it should not be treated as an independently validated accuracy benchmark unless expected labels and comparison metrics are added.

Run an evaluation script only when needed, for example:

```bash
python evaluate_relevance.py
```

**Warning:** Some judge evaluation scripts make additional OpenAI API calls and may incur costs. Their datasets and file paths may need to be configured for your local checkout. Offline evaluation results should not be confused with metrics from an individual agent run.

## Limitations and future work

- The system currently relies primarily on publication metadata and abstracts, not verified full-text analysis.
- Publication coverage is an operational indicator, not proof that the evidence is comprehensive or sufficient.
- LLM-generated relevance and sufficiency judgements may be inaccurate and require evaluation.
- Runs may terminate early when execution limits are reached.
- Academic synthesis, independent source verification and final-report generation remain future work for the module submission.

## Collaboration and security

Use separate Git branches for changes, review code before merging, and avoid committing local secrets or generated temporary files. Keep shared configuration and documentation updated when module interfaces or setup requirements change.
