# Judge evaluations

Run package commands from the repository root. `--list`/`--validate` commands below do not call APIs. Actual judge evaluations call OpenAI and require your own key; they are not run automatically by tests.

## Current judge interfaces

| Evaluator | Current component | Inputs and outputs |
| --- | --- | --- |
| `evaluate_planner` | Planner | Fixed initial/requery requests; structural metrics, offline saved-plan evaluation and blank human-review rubric fields. |
| `evaluate_screening` | Screening Judge | Synthetic titles/abstracts with explicit retrieval associations; checks relevance, findings presence and per-subquestion gap structure. |
| `evaluate_screening_sample` | Screening Judge | Workbook inputs; adds `current_*` result columns and a separate current relevance metrics sheet. |
| `evaluate_assessment` | Post-loop Assessment Judge | Workbook scenario evidence and supplied associations; adds semantic `assessment_*` fields. |
| `evaluate_evidence_sufficiency` | Post-loop Assessment Judge | Explicit JSON findings/gaps scenarios with synthetic sufficiency hypotheses; saves all seven semantic response fields. |

The Screening Judge returns `relevance_score`, `relevance_justification`, `key_findings` and `gaps_by_subquestion`. It does not predict semantic mappings or a separate limitations field. Retrieval associations are supplied inputs, not predictions or human mapping labels.

The Assessment Judge returns synthesis, evidence strengths/limitations, contradictions, future directions, justification and `evidence_sufficient`. It does not return stop/refine/revise actions or new search queries. Coverage counts are supplied context, not evidence-sufficiency ground truth.

## Validate inputs offline

```bash
python -m evaluation.evaluate_planner --list
python -m evaluation.evaluate_planner --validate
python -m evaluation.evaluate_screening --list
python -m evaluation.evaluate_screening --validate
python -m evaluation.evaluate_screening_sample --input evaluation/data/screening_judge_deduplicated_76.xlsx --validate
python -m evaluation.evaluate_screening_sample --input evaluation/data/screening_judge_deduplicated_76_results.xlsx --validate
python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --list
python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --rows 3 4 5 6 7 8 9 10 11 --legacy-input --validate
python -m evaluation.evaluate_evidence_sufficiency --validate
```

Known source-data issue: assessment row 2 references S020, S022, S023, S024, S025, S028, S029, S032, S033 and S034, which are missing from its exported evidence. Excel cell truncation is a possible cause. The evaluator rejects the incomplete scenario before calling OpenAI. Supply complete evidence (JSON publication records are supported) to evaluate that row. Rows 3–11 validate without changes to the dataset.

## Run current evaluations deliberately (paid API calls)

```bash
python -m evaluation.evaluate_screening --scenario 1 --output reports/screening_synthetic_current.json
python -m evaluation.evaluate_screening_sample --input evaluation/data/screening_judge_deduplicated_76.xlsx --limit 4 --output reports/screening_current.xlsx
python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --rows 3 4 --legacy-input --output reports/assessment_current.xlsx
python -m evaluation.evaluate_evidence_sufficiency --output reports/evidence_sufficiency_current.json
```

Create the `reports/` directory if needed for other tooling; these evaluators create output parents automatically. Outputs must be separate files. Assessment/JSON evaluations refuse existing output files. Screening also refuses an existing output unless `--resume` is explicitly selected. Resume skips only predictions marked with the current `gaps_v1` schema; historical judge scores are never treated as current results.

### Planner evaluation

`evaluate_planner.py` uses six fixed requests in `planner_scenarios.json`: three initial planning cases (literature exploration, child sleep and financial fraud) and three requery cases (one, several and all existing targets). Review guidance is separate from the request sent to the planner; it is not a gold-standard answer or an extra model prompt.

Offline scenario validation:

```bash
python -m evaluation.evaluate_planner --validate
```

Offline evaluation of saved raw responses:

```bash
python -m evaluation.evaluate_planner --plans path/to/plans.json --output reports/planner_offline.json
```

The `--plans` file is a JSON object mapping each selected scenario name to a raw `ResearchPlan` object (research_question, subquestions, search_queries and reasoning). Use `--case NAME` to select a subset. All selected names must be present. The evaluator reports both raw structural checks and checks after the active planner's unambiguous case/whitespace ID normalisation. It preserves the supplied raw objects.

A deliberate live evaluation would use the following command; it makes one planner call per selected case and requires approval for paid API testing:

```bash
python -m evaluation.evaluate_planner --case initial_literature --output reports/planner_live.json
```

Outputs must be new files; results are checkpointed after each case. No other agent stage is called. In live mode, the active planner validates before returning, so rejected raw responses are unavailable. Such rejections are counted separately without fabricated raw metrics. A service error is saved and stops further requests. The evaluator does not retry failed cases itself; the existing SDK settings are unchanged.

Quantitative results include structural acceptance over attempted cases, status counts, per-check pass rates, target coverage, duplicate-query rate and reuse of previous query text. Per-check rates use only checks available for that case; missing schemas and service errors are separately reported, not silently treated as structurally valid. These are measurements on the selected cases, not a population accuracy estimate.

Qualitative fields remain blank for human review: RQ alignment, initial subquestion coverage/distinctness, query usefulness and requery novelty. Follow [planner_rubric.md](planner_rubric.md), record the reviewer and rationale, and retain `null` for unreviewed scores. Structural acceptance does not assign a quality score. Retrieval effectiveness requires a separate labelled retrieval evaluation and is outside this evaluator.

### Screening evaluation (updated separately)

Previous versions are archived as `archive/evaluate_screening.py` and `archive/evaluate_screening_sample.py`. Active replacements keep the same names under `evaluation/` and use only the current Screening Judge schema. They do not import archived code or change the judge prompts/model.

The synthetic evaluator retains the source abstracts and relevance/findings hypotheses but removes obsolete mapping and limitations expectations. Explicit retrieval associations are fixture inputs. It checks current scores, findings presence, gap keys and gap structure; semantic gap accuracy still requires human review. `--output` optionally writes a new JSON results file after each scenario. A failed automated hypothesis check produces exit code 1; malformed responses are rejected before writing a successful result.

The workbook evaluator validates all inputs and populated human-relevance labels before any paid calls. Each returned batch is checked completely before cells are updated, and successful batches are saved incrementally. It writes the current relevance score/justification, findings and gap dictionary to `current_*` columns while preserving the original annotations and sheets.

### Screening workbook layouts

Both the `screening evaluation` sheet in the original 75-record file and the `Screening annotations` sheet in the 76-record result file are supported. `Sheet1` is also detected automatically. `--tab` selects another sheet. Subquestion text is read from `Subquestions`, `Mapping pairs`, `Sufficiency publications backup` or `Sufficiency evaluation sample`. Alternatively, supply `--subquestions path.json` with a list of `{ "id": "SQ1", "question": "..." }` objects.

For `--resume`, saved predictions must have the current schema marker, complete valid result fields and an input fingerprint. Original source inputs must match the output copy, and fingerprints must still match the research question, subquestion definitions and publication inputs. Changed/corrupted results or old outputs without fingerprints are rejected before additional API calls; choose a new output for those runs. Human/provisional/old judge annotations are not part of model inputs.

The input must include `retrieved_for_SQ` or `retrieved_for_subquestion_ids`. IDs may be comma/semicolon-separated or a JSON list. Human labels, old judge mappings and provisional AI annotations are never passed to the current judge. Rows must have unique publication IDs.

For the simple sample workbook, use `human_relevance_1_4` for scores 1–4 and include a `Subquestions` sheet with `subquestion_id` and `subquestion_text`. No manual findings/gap labels are required for qualitative review. A blank `jung_identified_gaps` display column is populated with the generated gap dictionary in the output copy. Existing notes in that column are retained; the complete model output is always in `current_gaps_by_subquestion`. Human relevance labels and review notes are never included in judge inputs.

```bash
python -m evaluation.evaluate_screening_sample --input "/path/to/screening_evaluation_sample.xlsx" --validate
```

The matching remote-work subquestion definitions are also available in `evaluation/screening_sample_subquestions.json` for the optional `--subquestions` argument.

Relevance precision/recall/F1 and 1–4 MAE retain the existing threshold of 3. They use only current predictions and populated supplied human-relevance columns. Those labels still require independent annotation review. Historical mapping metrics remain in the workbook but are not regenerated or reported as performance of the current judge. Gap/findings quality requires manual review; no gap-accuracy metric is invented in the absence of human gap labels.

### Assessment evaluation (updated separately)

The previous working evaluator is archived at `archive/evaluate_assessment.py`. The replacement is `evaluation/evaluate_assessment.py` and imports only active/shared evaluation components; it does not depend on the archived implementation.

Preferred worksheet headers are `research_question`, `subquestions`, `scenario_description`, `publication_mappings`, and `publications`. `subquestions` and `publications` contain JSON arrays; `publication_mappings` contains a JSON object of SQ IDs to publication ID lists. The old header aliases `all_existing_subquestions` and `screened_publication_evidence` are accepted too. An optional `execution_status` column overrides the `--execution-status` argument; otherwise the context is `evaluation_scenario`.

A publication record supplies explicit current-schema evidence, for example:

```json
{
  "publication_id": "P1",
  "title": "Example screened study",
  "relevance_score": 4,
  "key_findings": ["An explicitly extracted finding."],
  "gaps_by_subquestion": {"SQ1": ["An explicitly extracted evidence gap."]}
}
```

Scores must be 3 or 4 because the current Assessment Judge receives screened-relevant publications only. Missing findings/gaps are rejected rather than invented. Subquestion keys, coverage associations and referenced publications are checked before any API calls. All selected rows must pass this preflight; an invalid later row prevents calls for earlier rows too.

Current output headers are derived from `EvidenceAssessment`: synthesis, evidence strengths/limitations, contradictions, future directions, justification and `evidence_sufficient`. Coverage counts, status context and conversion notes are added separately. Historical human labels and controller-action columns remain intact in the output copy and are never sent to the judge or treated as current predictions. Outputs must be new files; the source and prior results are not overwritten. Successful rows are saved incrementally if a later API call fails.

The supplied old workbook uses prose evidence. Reading it requires explicit `--legacy-input`. That adapter retains the prior pre-screened relevance-4 assumption and abstract fallback where extracted findings are absent; both are recorded in `assessment_input_notes`. Legacy study limitations are not invented as subquestion gaps. For a fully current-schema experiment, provide JSON with actual extracted findings and gaps instead. Supplied legacy associations are only scenario coverage context, not validated semantic-support or retrieval labels.


### Current sufficiency scenarios

`evidence_scenarios.json` contains synthetic extracted evidence for coverage with gaps, no evidence, conflicting findings and complementary comparative evidence. Boolean sufficiency labels are hypotheses for inspection, not independently validated accuracy targets. Legacy action labels are not translated into sufficiency labels.

## Preserved legacy experiments

The following retain their historical judges, fixtures, rubrics and methodology. Their modules are safe to import; API calls occur only when executing `main()`.

- `archive/evaluate_relevance.py` uses `archive.relevance_judge` (the historical 1–5 score), including its original result CSV path/overwrite behavior. It is not a benchmark of the current 1–4 Screening Judge.
- The archived `evaluate_sufficiency`, `evaluate_sufficiency_test2`, `evaluate_sufficiency_consolidated` and `evaluate_sufficiency_revise_plan` scripts use `archive.sufficiency_judge`, which predicts legacy actions. Their expected decisions do not apply to the current post-loop Assessment Judge.
- `mock_assessment_responses.json` and `data/mock_assessment_responses.json` are historical fixtures, retained for archived experiments rather than rewritten as current-schema ground truth.
- `prepare_sufficiency_publications` remains the OpenAlex data-collection helper. It performs retrieval, not judge evaluation, and retains its original candidate CSV output behavior.

All supplied datasets and saved results are preserved. New current-schema outputs should be compared only with appropriate current annotations, not silently pooled with old judge scores/actions.

## Regression checks

```bash
python -m pytest -q tests
```

Evaluation tests use temporary output workbooks and mocked judge responses with sockets blocked. They check the supplied workbook layouts, current function arguments, gap propagation, absence of label leakage, preservation of historical columns, explicit resume behavior and rejection of incomplete evidence before API calls.
