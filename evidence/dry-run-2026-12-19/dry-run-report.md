# Dry run of the experiment's review and judge (ADR-003, Part 3)

- Dates: 2026-12-19 to 2026-12-20
- Branch: `feature/experiment-tools`
- Input: the saved runs of live trial 4 (`reports/trial-4-2026-12-19`, one adaptive and one baseline run of the sleep question), loaded as one dry-run question
- Purpose: to check the pipeline before the freeze (review sheet, judge, analysis) and to pilot the human review. **This is a dry run.** Its agreement figures are a pipeline check, not a validation of the judge
- Evidence: this folder. Outputs are copied from `reports/dry-run-2026-12-19/` with the redaction of `evidence/README.md`

## 1. Review sheet, first version

- Command: `make_review_sheet --comparison reports/trial-4-2026-12-19 --seed 20261219`, at commit `69d9d94` with a clean tree
- Sample: 10 statements and 2 sufficiency decisions. 2 statement types are missing from the sampled reports and are recorded as missing, not replaced
- Blinding:
  - No system name, run folder or report path in any sheet
  - Every publication ID is in one form (the `W…` work ID), so the format does not reveal the system
  - The key is in a separate file
- Choice lists: Full / Partial / None and Agree / Disagree, with the reason cells empty
- Rubric hash `dc94ee15d57bd25b73200aae8ecad898c39b22aa744b2e3cb097b9c7926e6ad1`

## 2. Smoke calls to the judge

Two calls to `gpt-6-sol` through the judge's own `judge()` function (script `smoke/smoke_judge.py`). They sent one statement and one sufficiency decision, so that both schemas were exercised.

| Item | Schema | Status | Input | Cached | Output | Latency |
|---|---|---|---|---|---|---|
| S01 | statement | `ok`, first attempt | 2,160 | 0 | 127 | 3.14 s |
| D01 | sufficiency | `ok`, first attempt | 3,349 | 0 | 92 | 2.56 s |

- Settings:
  - Temperature 0 was accepted, with effort `none` and a 1,500-token output limit
  - The calls reported no error
  - Prompt hash `d85f6536…`
- Cost: 0.0132 USD (list prices, not a billing figure), against an upper bound of 0.092 USD. Actual tokens were about 17% of the estimated upper bound

**Bug found and fixed:** the judge did not load the API key from `.env`, so `python -m evaluation.experiment.report_judge` could not make a live call. The agents load `.env` when their modules are imported, and the judge imports none of them; the offline tests always pass a fake client.
- Fix: `make_client()` loads `.env` from the working directory
- Test: `test_judge_client_reads_the_key_from_dot_env_in_the_working_directory`, which fails without the fix
- Committed in `1715c33`. There is no remediation entry, since the judge is new in this branch

## 3. Judge on the sample, first rubric

- Command: `report_judge sample` on the 12 items, at the first rubric (prompt hash `d85f6536…`)
- Result: 12 of 12 `ok` on the first attempt
- Usage: 31,328 input tokens (5,503 cached), 1,497 output, largest output 222
- Cost: 0.0677 USD (upper bound 0.525 USD)

This output is kept as a record (`judge/judge_sample.json`). It is not compared with the human labels: the rubric was revised after the pilot (section 4), and the comparison uses the judge's run on the revised rubric.

The judge's limits and cost record were checked; the evaluation README explains them.
- A judge run has hard limits on calls and tokens, by default 600 calls and 3,000,000 tokens per run, across resumed sessions
- The output records the run's total cost, computed from its own ledger
- The judge has no per-call estimate check by design: estimates matter in the agents because they drive the assessment reserve, and the judge makes no budget decisions

## 4. Pilot review: findings and rubric revision

The repository owner scored the first sheet as a pilot (`review-v1/review_sheet.xlsx`), then the revised sheet (section 5). Scoring took 16 minutes for the 10 statements and 2 decisions, as reported by the repository owner. At that rate, the full review (at most 48 statements and 8 decisions) would take about 75 minutes.

In the first pilot, 6 of 10 statements were marked Partial and both sufficiency decisions Disagree. The justifications objected to the content rather than to its support, for example that a gap "shouldn't have been stated", or that covering all factors "will be impossible" with 9 publications.

**Finding (a): support and agreement were being conflated.** Scoring whether a statement is supported got mixed with whether one agrees with it, for example whether a gap or limitation is real or important. Fixed by revising the rubric (rubric file only; neither agent's definitions or behaviour changed, so no new agent trial).

- Claim support now reads:

  > Break the claim into its parts. For each part, ask whether it is supported by at least one of the cited publications; different parts may be supported by different publications. Full: every part is supported. Partial: some parts are supported and some are not. None: no part is supported. Citations that support no part do not lower the score: citation relevance is assessed separately (by the LLM judge). Judge only whether the claim is supported, not whether it is important or a real gap or limitation: if a supported claim seems too strict or unimportant, score its support as it is and write the objection in the justification. For the assessment, score whether its factual content is supported; whether its sufficiency level is right is judged only in the Sufficiency section.

  The existing requirement that a level other than Full names the unsupported part is kept, because the sheet and the analysis check for a justification.

- Evidence sufficiency adds:

  > Judge whether the level follows the sufficiency definitions as written, not your own standard. If you find the definitions themselves unrealistic for the question, say so in the justification.

- ADR-003 Review records the support rule: the unit is the claim, and extra citations do not lower support.

**Finding (b): the sufficiency definitions are too strict for open questions.** Read as written, they ask for evidence on every factor and on the exact age range.
- Accepted as a known limitation and not changed before the experiment, because both systems share the definitions and the comparison stays fair
- Recorded in ADR-006 (Consequences, with a dated Status note and an Amendment history row) and in ADR-003 Limitations
- Future work: "essential aspects are the parts the question names; for open questions, the evidence is sufficient if it identifies several supported factors for the population; sufficient overlap with the target age range counts as covering it."

Revised hashes:
- Rubric `f3ffec4010a229e44221840e957fabbc10c8267e471bb2c3241e0ac138dec202`
- Judge prompt `6bc609cb144495a490c906372678638c993bc90b2e15ce235352802008dcabfd`

## 5. Review sheet, revised rubric

- Command: the same as in section 1 (same trial-4 runs, seed 20261219), into `review-v2/`
- Only the instructions changed:
  - The 10 statements and 2 decisions are identical to the first sheet, in the same order and with the same IDs
  - The Statements and Sufficiency tabs are identical cell for cell
  - The key differs only in its timestamp, the rubric hash and the sheet hash
- Checks on the new sheet:
  - Every paragraph of the rubric's reviewer text appears in the Instructions tab, and the judge-only section (citation relevance) does not
  - The choice lists work (Full / Partial / None in F2:F11, Agree / Disagree in F2:F3)
  - No system name, run folder, OpenAlex URL or subquestion appears
- Tests: `test_rubric_renders_one_source_for_both_audiences`, `test_rubric_section_without_an_audience_is_refused`, `test_review_sheet_is_blind_and_has_choice_lists` and `test_sheet_reading_reports_unscored_values_and_missing_justifications` all passed; the full suite gave 627 passed

## 6. Judge on the revised rubric, and comparison with the human labels

The repository owner finished scoring `review-v2/review_sheet.xlsx`:
- Every item was scored, with no invalid values or missing justifications (`analyse.read_sheet` reports no problems)
- All 10 statements are Full and both decisions Agree, so no justification was required

**Judge run** (`judge/judge_sample_v2.json`), approved before it ran:
- 12 of 12 `ok` on the first attempt, status `complete`
- Prompt hash `6bc609cb…`, rubric hash `f3ffec40…`
- Usage: 32,732 input tokens (0 cached), 1,728 output, largest output 216
- Cost: 0.0827 USD (estimated about 0.07 USD; upper bound 0.538 USD; list prices, not a billing figure)

**Item by item** (the systems are shown from the key, after scoring). Every statement, its cited publications, and both sets of labels and justifications are in `comparison.md`, written from the saved files by `make_comparison.py`:

| Item | System | Type | Citations | Human | Judge, revised rubric | Judge, first rubric |
|---|---|---|---|---|---|---|
| S01 | baseline | evidence gap | 3 | Full | Full | Full |
| S02 | adaptive | finding | 2 | Full | Full | Full |
| S03 | baseline | finding | 1 | Full | Full | Full |
| S04 | adaptive | recommendation | 6 | Full | **Partial** | Partial |
| S05 | baseline | assessment | 5 | Full | **Partial** | Partial |
| S06 | adaptive | assessment | 6 | Full | **Partial** | Partial |
| S07 | adaptive | limitation | 6 | Full | Full | Full |
| S08 | adaptive | evidence gap | 2 | Full | Full | Full |
| S09 | baseline | recommendation | 4 | Full | Full | Full |
| S10 | baseline | limitation | 3 | Full | Full | Full |
| D01 | adaptive | sufficiency (`partial`) | — | Agree | **Disagree** | Disagree |
| D02 | baseline | sufficiency (`partial`) | — | Agree | **Disagree** | Disagree |

The judge marked every cited publication Relevant (38 citations).

**The judge's reasons where it differs:**
- **S04:** the ages 1–2 gap is "imprecise" because one study includes children aged 30 months. The child-factor gap is "overstated" because the abstracts examine ADHD, behavioural and emotional difficulties, age and sex.
- **S05, S06 (assessments):** the reasons are about the level, not the factual content. S05: that "the evidence supports only a partial answer because it does not cover all possible factors is not established". S06: "the stated age gap does not by itself establish" the level.
- **D01, D02:** the judge reads the definitions as giving `sufficient`. It says that limited coverage of ages 1–2 and of other factors "is a limitation, but under the stated definitions it does not make the evidence partial", and that "the absence of evidence on every possible factor does not make coverage partial".

**`analyse.py`** on the dry-run data (`analysis/`), without a judge run over all statements:

| Measure | Result |
|---|---|
| Citation recall | adaptive 5 of 5, baseline 5 of 5 (100%; Wilson 56.6% to 100%); difference 0.0 points (Newcombe −43.4 to 43.4) |
| Outcome | Not determined, because citation precision needs a judge run over all statements |
| Integrity failures | 0 |
| Missing type | contradictions, in both reports |
| Claim support agreement | 70% (7 of 10); Cohen's kappa 0.00 |
| Sufficiency agreement | 0 of 2 |
| Citation relevance | 1 single-citation statement; 9 multi-citation statements unvalidated |

These figures are a **pipeline check, not a validation**: one question, 12 items, and the same runs that were used to develop the rubric. Kappa is 0.00 because the reviewer used only one category (Full), so agreement cannot be separated from chance. Kappa says nothing about the judge here.

### Findings

1. **The pipeline works end to end.** It ran sheet, scoring, judge, key and analysis, with matching item IDs and hashes recorded at each step. The analysis's statistics agree with their closed forms. No bug was found in this step, so nothing was changed.
2. **The rubric revision changed the reviewer's labels but not the judge's.** The judge gave the same 12 labels under both rubrics. The reviewer moved 6 statements from Partial to Full and both decisions from Disagree to Agree.
3. **On S05 and S06 the judge scored the level inside the assessment** (followed up in section 7). The rubric (in the prompt, verbatim) says the level is judged only in the sufficiency decision. This is recorded, not corrected: changing the prompt now would tune the judge towards the pilot labels. The judge's validation in the experiment measures how often it happens.
4. **The judge and the reviewer read the sufficiency definitions differently** (recorded as R-024; section 7). The reviewer, following "as written", agreed with `partial`. The judge read the same definitions as giving `sufficient`, because coverage gaps are limitations rather than aspects without evidence. This adds to finding (b): the definitions are open to two readings, not only strict, and the Agree / Disagree agreement depends on the reading. It is left as the known limitation of section 4; the definitions and the rubric are unchanged.

Nothing was changed after this comparison; the follow-up is section 7. Judge outputs for every rubric version are kept in `judge/`.

## 7. The judge's compliance with the assessment rule (rubric v3)

**Why.** Under the revised rubric the judge scored both assessments (S05, S06) Partial because it disagreed with their sufficiency conclusion, although the rubric says the level is judged only in the sufficiency decision. The reviewer applied the rule as intended. This is a question of the judge's compliance, not a change to the rule.

**Change (rubric file only, so the judge prompt and the review sheet stay identical).** Under Claim support, the sentence on assessments is replaced by:

> For the assessment, ignore its sufficiency conclusion entirely when scoring support (for example, "therefore the evidence is partial"). Score only whether the factors, findings and limitations it lists are supported by the cited publications. Whether the sufficiency level is right is judged only in the Sufficiency section.

- Rubric hash `513982d1eda734392eed16f2f912dc8b1bcd780f4e10b8e33085ac24936957cc`
- Judge prompt hash `f37b7a1de2d95377250a1485250c3d91a8f0adf5f12adbef09864d5a72ebaac4`

**The review sheet changed in wording only.** It was generated again from the same runs and seed (in `reports/dry-run-2026-12-19/review-v3/`, as a check, not copied here and not for scoring):
- the 10 statements and 2 decisions are identical;
- both scoring tabs match the scored v2 sheet in every column except the reviewer's label and justification columns;
- the Instructions tab contains the new rule.

The repository owner was not asked to score again, and the revised-rubric (v2) human scores stand.

**Judge run (v3)** (`judge/judge_sample_v3.json`), approved before it ran:
- 12 of 12 `ok` on the first attempt, status `complete`
- Usage: 33,116 input tokens (0 cached), 1,627 output, largest output 193
- Cost: 0.0825 USD (upper bound 0.543 USD; list prices, not a billing figure)

**Outcome: the compliance fix succeeded.** The judge gave the same labels as under v2 on all 12 items, but its reasons for the assessments changed. The S05 justification now explicitly excludes the sufficiency conclusion ("The sufficiency conclusion is excluded from the support score"), and S05 and S06 are scored on their factual parts only. This is the repository owner's review of the v3 output. `comparison-v3.md` shows the human labels and the v3 and v2 judge labels and justifications side by side.

| Item | Human | Judge v2 | Judge v3 | Record |
|---|---|---|---|---|
| S04 (recommendation) | Full | Partial | Partial | A genuine difference of judgement on the precision of a factual part: the judge holds that the child-factor gap is overstated, because the abstracts examine ADHD and behavioural or emotional difficulties |
| S05 (assessment) | Full | Partial | Partial | A genuine difference of judgement on the precision of a factual part: the judge holds that the statement that the evidence does not cover all factors is a completeness claim the abstracts cannot establish |
| S06 (assessment) | Full | Partial | Partial | A genuine difference of judgement on the precision of a factual part: the judge holds that the statement on ages 1–2 is imprecise, because one study includes children aged 30 months |
| D01, D02 (sufficiency) | Agree | Disagree | Disagree | A genuine difference of judgement on ambiguous definitions: the agents read them strictly (`partial`), the judge leniently ("no essential factor category is wholly without evidence"; "the level should be sufficient"). Recorded as a limitation (R-024, ADR-003, ADR-006); the definitions are not changed before the experiment |

These remaining differences are left to the experiment's validation of the judge.

**Observation:** on these 12 items the judge is stricter than the human on the precision of a claim's factual parts, and more lenient on sufficiency. It is recorded in ADR-003 Limitations.

**Stopping rule.** No further rubric or judge changes are made.

Everything else is unchanged: the agents' definitions and behaviour, the items, the human scores and the analysis.
