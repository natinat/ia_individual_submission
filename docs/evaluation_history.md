# Evaluation history of the group phase (retrospective)

This record reconstructs how the LLM components were evaluated and changed during the group phase, up to the tag `group-submission` (R-026). It was written on 2026-12-29, after the group phase. It is built from the files committed at that tag, the group-phase git history, and the group's design report (Grant et al., 2026), referred to below as "the design report". The design report is not in the repository; references to it give its section, appendix or table.

The development itself was not recorded step by step. What changed between rounds, why, and what was concluded were not committed. However, design changes and experiments were documented in the submitted design report, and some of the older versions of the files are available in the archive folder. I have therefore reconstructed, as much as possible, the evidence for these changes with Claude Code's help. Each step below is marked by how far it can be traced:

- **Recorded:** the inputs, the outputs and any human labels are committed.
- **Partly recorded:** some of these are committed, but not all.
- **Not recorded:** The design report describes it, but nothing in the repository shows it.

Figures marked "recomputed" were calculated for this record from the committed files, offline, by `evidence/group-phase-recompute/recompute_steps_1_2.py` (output in `recompute.json`). They were not reported in this form during the group phase, and so some small discrepancies are expected.

**Group and individual work.** This record covers group-phase implementations and evaluations. I recomputed results in steps 1 and 2 retrospectively. For the individual assignment, I also compared the Screening Judge’s predictions with R1’s labels (step 5) and summarised R1’s Planner ratings (step 6). Both analyses used group-phase outputs and annotations without changing either component.

All human labels in the committed group-phase files were made by me, marked as **R1**, the
repository owner.

## Group-phase commits

🤖 *The table in section was generated with Claude Code with the repository owner's input, review and edits*

The group phase has 8 commits. Most bundle several changes, so a change cannot be linked to the result that motivated it. The design report describes three to four testing rounds per design iteration (section 5); the rounds were not committed separately.

| Commit | Date | Message |
|--------|------|---------|
| `159cde0` | 2026-10-25 | Initial commit |
| `bc35a44` | 2026-11-05 | Add literature research agent workflow |
| `9a537a8` | 2026-11-07 | Trim evaluations-2 to selected project files |
| `0509ea8` | 2026-11-08 | Checkpoint existing project before package reorganisation |
| `df5e114` | 2026-11-08 | Reorganise project packages and update agent workflow and offline tests |
| `a670242` | 2026-11-09 | Update judge schemas and evaluations with offline tests and review templates |
| `32fb556` | 2026-11-10 | Constrain planner requery mappings and add evaluation templates |
| `32caa6e` | 2026-11-16 | Update assessment workflow, planner diagnostics and comparison evaluations |

### 1. Relevance judge: zero-shot and few-shot (`bc35a44`)

**What was evaluated.** A relevance judge that scored each publication from 1
to 5 for the research question "intelligent agents academic literature
retrieval"; a score of 3 or more counts as relevant
(`archive/evaluate_relevance.py`). Two prompt variants exist:
`archive/relevance_judge.py` (zero-shot) and
`archive/relevance_judge_few_shot.py` (few-shot).

**Data.** `evaluation/data/relevance-test-1.csv` (16 publications) and
`relevance-test-3.csv` (28 publications), scored by R1. The result files are
`relevance-test-1-results.csv`, `relevance-test-2-results.csv`,
`relevance-test-3-zeroshots.results.csv` and
`relevance-test-3-fewshots.results.csv`.

**Results (recomputed;** `evidence/group-phase-recompute/recompute.json`**).**

🤖 *The figures in this table were generated with Claude Code with the repository owner's input, review and edits*
| Test | Publications | Relevant / not relevant agreement | Exact score agreement |
|------|--------------|-----------------------------------|-----------------------|
| 1 | 16 | 11 of 16 | 3 of 16 |
| 2 (same 16, same human scores) | 16 | 16 of 16 | 12 of 16 |
| 3, zero-shot | 28 | 20 of 28 | 9 of 28 |
| 3, few-shot | 28 | 23 of 28 | 11 of 28 |

Test 3 is the comparison in the design report (Appendix F, Table F1), on 28
publications (R-007): precision 66.7% zero-shot and 90.9% few-shot, recall
85.7% and 71.4%, 6 and 1 false positives, 2 and 4 false negatives, exact
agreement 9 of 28 and 11 of 28. The recomputed agreement matches it: 28 minus
the false positives and false negatives.

**Why.** Zero-shot was kept because recall matters more than precision for
early-stage literature exploration: missed publications limit the evidence and
the coverage of the subquestions (design report, section 5 and Appendix F).

**Between tests 1 and 2.** The publications and human scores are the same, and
11 of the 16 predictions changed. The change was attributed retrospectively to revised prompt instructions. The predictions alone cannot establish the cause. The earlier prompt is not committed, and what was changed in it is not
recorded. Only the final prompt of each variant is committed, together with all
three tests' results.

**Limitation.** This exploratory comparison tested two prompting strategies on one component using 28 publications for a single research question. Further testing across questions and components would be needed to generalise the findings.

**Traceability:** partly recorded (inputs, outputs and labels; no earlier
prompt; the reason for the zero-shot choice is documented in the design report).

### 2. First pipeline: mapping, coverage, sufficiency and Replan (`bc35a44`, `0509ea8`)

**What was evaluated.** A first pipeline with further LLM and rule-based steps:

- a few-shot subquestion mapping judge (`archive/subquestion_mapping_judge.py`),
  a separate call from the relevance judge;
- a coverage rule: a subquestion counts as covered with at least 2 mapped
  publications (`archive/coverage.py`);
- a sufficiency judge that returned `refine_search`, `revise_plan` or `stop`,
  with its own suggested search queries and subquestion revision
  (`archive/sufficiency_judge.py`).

**Replan.** The loop first allowed both replanning and requerying. The archived
code shows the replanning path: `archive/assessment-depracated.py` decides
`keep_plan` or `revise_plan`, and `archive/test_controller_mock.py` tests a plan
revision that adds a subquestion. Replan was removed, because having both added
considerable complexity to development and evaluation (design report,
section 5; Appendix E, "From two to one iterative decision").

**Data.** The sheet "Sufficiency evaluation sample" in
`evaluation/data/screening_judge_deduplicated_76.xlsx` has 23 cases, 21 of them
scored by R1 with a sufficiency score and a recommended action. The archived
scripts `archive/evaluate_sufficiency*.py` use synthetic fixtures and expected
decisions. `archive/assessement_evaluation_sample_assessed.xlsx` holds the
action-based assessment's output for 9 of its 10 scenarios, including a
`review_plan` value (all 9 "no"). Its human columns are empty there. R1's
labels for the same 9 scenarios, made on 2026-11-08, are in
`evaluation/data/human_annotations/assessment/assessment_R1.xlsx`: revise
search, revise plan and the final decision, with expected new subquestions for
7 of them. They agree with the judge on all three decisions in 9 of 9
scenarios (recomputed; `evidence/group-phase-recompute/recompute.json`). The "Full evidence" scenario has neither output nor
labels.

**Limitation.** Six cases required a refined search and three required stopping. Neither R1 nor the judge recommended revising the plan in any scored case. The 9/9 agreement therefore provides no evidence about the judge’s ability to identify when replanning is needed.

**Not recorded.** The sufficiency judge's outputs for the 21 scored cases, and
the outputs of the archived sufficiency scripts. Several prompt versions of
these components existed; none of the earlier ones is committed.

**Traceability:** partly recorded (inputs, labels and the replanning code; no
sufficiency judge outputs; the reason for removing Replan is in the design report).

### 3. Consolidated API calls (`0509ea8`, `df5e114`)

**What changed.** Before: relevance and subquestion mapping were separate LLM
calls (`archive/relevance_judge.py`, which returns a score and a justification,
and `archive/subquestion_mapping_judge.py`). After: one Screening Judge call
returns, for each publication, the relevance score and justification, key
findings, limitations and the mapped subquestions (`agent/screening_judge.py`
at `df5e114`, `ScreeningItem`). The design report describes this change as
combining relevance assessment with the extraction of findings and gaps
(Appendix E, "Consolidated API calls").
`evaluation/data/screening_judge_annotation.xlsx` is an annotation sheet whose
guide states its purpose as "Evaluate current combined screening judge using
human-labelled publications".

**Why.** To remove redundant LLM processing and lower cost. On one run, the
design report gives API calls 9 to 6 (−33.3%), tokens 13,058 to 11,887 (−9.0%)
and runtime 31.92 s to 28.55 s (−10.6%), with the same 4 publications and 4
sufficiency assessments (Appendix E, Table E2).

**Data.** `evaluation/data/screening_judge_deduplicated_76.xlsx` (sheet
"screening evaluation") lists 76 publications, 28 of them with a human
relevance score and human subquestion mappings.
`screening_judge_deduplicated_76_results.xlsx` holds the combined judge's
relevance scores for 36 of the 76 (77 retrieval rows, deduplicated). Its
annotation guide says its comparison columns are "keyword-assisted
annotations; NOT independently reviewed human ground truth": they were filled
automatically as a provisional aid, not by a person.

**Not recorded.** The two runs behind Table E2, the judge's scores for the
other 40 publications, and a comparison of the judge with R1's 28 labels (the
step 4 sample). No human labels were recorded for the other 48 publications in that file.

**Traceability:** partly recorded (the before and after code and the combined
judge's outputs; the reason and the figures are in the design report, not
their runs).

### 4. Current screening schema and deterministic coverage (`a670242`)

**What changed.** The Screening Judge adopted the group-submission schema: a relevance score
from 1 to 4, key findings and gaps by subquestion, with no subquestion mapping.
Coverage is a count of relevant publications for each subquestion, from the
subquestions each publication was retrieved for (`agent/controller.py`,
`coverage_counts`). Citation count and recency became optional user filters
(design report, Appendix E, "Deterministic coverage assessment").

**Why.** The LLM's coverage judgements, based on publication count, citations
and recency, were inconsistent and could not always be justified; a count is
transparent and reproducible (design report, section 5 and Appendix E). The
committed prompt that weighs recency and citation counts per subquestion is the
archived sufficiency judge's (`archive/sufficiency_judge.py`); no committed
Screening Judge version makes coverage judgements.

**Data and results.**
`evaluation/data/screening_evaluation_sample_current_screened.xlsx` compares the
current judge with R1's relevance scores for 28 publications on remote working:
precision 0.93, recall 1.0, F1 0.96, mean absolute error 0.18 on the 1–4 scale
(its metrics sheet). 26 of the 28 are scored 4, so the sample has almost no
irrelevant publications to test against.

**Not recorded.** The runs that showed the coverage judgements to be
inconsistent.

**Traceability:** partly recorded (the schema evaluation; the reason is in the
design report, not its runs).

### 5. Screening samples (`32caa6e`)

**What was evaluated.** The current Screening Judge on two samples of 12
publications each, on bedtime routines and on generative AI tools. The blank
workbooks are `evaluation/data/screening_evaluation_sample_bedtime.xlsx` and
`screening_evaluation_sample_ai.xlsx`; the judge's outputs are in the
`_current_screened` copies.

**Human labels.** On 2026-11-11, R1 reviewed 24 publications and provided usable ratings for 23. One AI publication was marked N/A. The review was blind, with judge output columns hidden during annotation. The annotated workbooks, with the judge's scores beside R1's labels, were kept in Google Sheets and committed
after the tag (R-013): `evaluation/data/human_annotations/screening/screening_bedtime.xlsx`
and `screening_ai.xlsx`, originally titled "screening_evaluation_sample_bedtime"
and "screening_evaluation_sample_ai".

**Not recorded in the group phase.** A computed comparison of the judge's
scores with R1's labels. The metrics sheets of the `_current_screened` copies
were generated before the labelling, so they say "Pending human annotations".

**Comparison computed after the group phase (2026-12-29).** This is individual
work, not group-phase work. `evidence/group-phase-screening/compare_screening.py`
computes it offline from the annotated workbooks; the output is in
`evidence/group-phase-screening/comparison.json`. A score of 3 or more counts
as relevant. One publication in the AI sample, which R1 marked "N/A", is
excluded. The judge's scores in the annotated workbooks are identical to those
in the `_current_screened` copies committed in `32caa6e`.

🤖 *The figures in this table were generated with Claude Code with the repository owner's input, review and edits*
| Sample | Compared | Precision | Recall | F1 | Relevant / not relevant agreement | Exact score agreement | Mean absolute error |
|--------|----------|-----------|--------|----|-----------------------------------|-----------------------|---------------------|
| Bedtime | 12 | 0.70 | 1.00 | 0.82 | 9 of 12 | 6 of 12 | 0.58 |
| AI | 11 | 1.00 | 0.91 | 0.95 | 10 of 11 | 6 of 11 | 0.45 |
| Both | 23 | 0.85 | 0.94 | 0.89 | 19 of 23 | 12 of 23 | 0.52 |

- The judge scored higher than R1 for 8 publications and lower for 3. On the
  bedtime sample, all 3 disagreements on relevance are publications the judge
  rated relevant and R1 did not.
- R1 rated the judge's extracted findings 4.61 on average (1 to 5; 22 of 23
  scored 4 or 5) and its gaps 4.65 (22 of 23 scored 4 or 5).

**Interpretation.** The judge identified 17 of the 18 publications R1 considered relevant (94% recall). It correctly rejected only two of five irrelevant publications (40% specificity). All 11 scored AI publications were relevant according to R1. Because most publications in the sample were relevant, simply classifying every publication as relevant would have achieved an F1 score of 0.88, almost the same as the Screening Judge’s score of 0.89. This makes it difficult to assess how well the judge distinguishes relevant from irrelevant publications.

R1 rated the extracted findings and gaps highly. The small, imbalanced sample, two research questions and single annotator limit generalisability. Future evaluations should include more irrelevant publications and a wider range of questions.

**Traceability:** recorded (inputs, outputs and labels; the comparison was
computed after the group phase).

### 6. Planner (`a670242`, `32fb556`, `32caa6e`)

**What changed.**

- **Mapping at the planning stage (`a670242`).** Each search query carries the
  IDs of the subquestions it was written for (`subquestion_ids`, required by
  the planner prompt), and each retrieved publication keeps them
  (`retrieved_for_subquestion_ids`). Coverage is counted from this mapping, and
  the Screening Judge no longer maps publications to subquestions (step 4).
- **Planner modes.** With the Assessment Judge out of the loop (step 7), the
  Planner generates the refined search queries. It has an initial and a requery mode,
  which replaced queries generated by the Assessment Judge (design report,
  Appendix E, "Planner modes"; prompt in Appendix I).

**Why.** The change aimed to reduce the complexity of individual LLM tasks
and to improve retrieval traceability:

| Motivation | Reason |
|---|---|
| Reduce LLM task complexity | The Screening Judge was responsible for relevance, findings, gaps and subquestion mapping. Removing mapping simplified its responsibilities. |
| Improve retrieval traceability | Explicit query-to-subquestion mapping allowed the Controller to track retrieval coverage and target later searches at undercovered subquestions. |
| Reduce computational costs | Reusing existing screening results and screening only newly retrieved publications reduced unnecessary token consumption. |

A query mapping records retrieval intent. A relevant publication may address the overall question without answering the specific subquestion that led to its retrieval. Coverage counts may therefore overstate the evidence available for a subquestion.

Several changes were made at the same time, so the cost saving cannot be
directly compared with the earlier state.

The reason for the planner modes is in the design report (Appendix E, "Planner
modes").

**What was evaluated.** The new planner on 16 cases: 12 initial plans and 4
requeries (`evaluation/planner_scenarios.json`,
`evaluation/data/planner_evaluation_sample_evaluated.xlsx`). Structural
acceptance was 16 of 16, with no duplicate or repeated queries and each requested target assigned at least one query. R1’s quality review was blind. R1 scored the criteria on 2026-11-10 and 2026-11-11
(`evaluation/data/human_annotations/planner/planner_R1.xlsx`; rubric in the
design report, Appendix H). There is no before-and-after comparison: the
evaluation covers only the new planner.

**Summary computed after the group phase (2026-12-29).** R1's scores were never
summarised in the group phase. This summary is individual work, computed
offline from R1's workbook
(`evidence/group-phase-planner/summarise_planner_scores.py`, output in
`summary.json`). Scores are out of 5.

🤖 *The figures in this table were generated with Claude Code with the repository owner's input, review and edits*
| Criterion | Cases | Mean | Lowest | Scores of 5 |
|---|---|---|---|---|
| Fit with the research question (initial) | 12 | 4.58 | 3 | 9 |
| Subquestion coverage (initial) | 12 | 4.58 | 3 | 8 |
| Subquestion distinctness (initial) | 12 | 4.92 | 4 | 11 |
| Query usefulness (initial) | 12 | 4.83 | 4 | 10 |
| Requery novelty (requery) | 4 | 3.00 | 3 | 0 |

- The lowest initial scores are for narrow questions whose plans lost the
  question's specific focus: "fully remote" in RUN1_narrow, and TikTok in
  RUN4_narrow, where two of the four subquestions were about social media in
  general.
- All four requeries scored 3 for novelty, with the same rationale: they
  rephrased the earlier query rather than offering a new angle. R1 did not
  score fit or query usefulness for the requeries.
- R1's requery scores are for the outputs generated again after `32fb556`
  (`planner_evaluation_sample_requery_evaluated.json`): the queries in R1's
  workbook match those, not the first run. The first-run requeries were not
  scored, so the scores cannot show whether the rerun improved them.

**Changes following the initial automated evaluation.** An audit found requery targets that did not
match the original plans (RUN1 and RUN4 IDs, a RUN3 topic mismatch;
`evaluation/README.md`). Requery mappings were constrained (`32fb556`), and the
four requeries were run again against the corrected targets with the initial
results reused (`planner_evaluation_sample_requery_evaluated.xlsx`).

**Count diagnostics (`32caa6e`).** Per-subquestion retrieval and relevance
diagnostics were introduced to support more informed query reformulation. For
each subquestion it is asked to requery, the Planner receives the number of
publications retrieved, screened and judged relevant, and the relevance rate
(`SubquestionDiagnostics` in `agent/planner.py`, built in `agent/controller.py`).

- *Why.* To enable the Planner to make more informed requery decisions by
  distinguishing between insufficient retrieval and low relevance among
  retrieved publications.
- *Problem addressed.* Without diagnostic information, the Planner knew which
  subquestions were undercovered but had limited information about why. This
  could lead to ineffective query reformulation.
- *Intended improvement.* The diagnostics give the Planner quantitative
  feedback on previous retrieval attempts, so that it can adapt its search
  strategy to the observed retrieval and relevance patterns (the heuristics are
  in the planner prompt; design report, Appendix I):

| Diagnostic observation | Potential Planner response |
|---|---|
| Few publications retrieved | Broaden the search by relaxing restrictive terms. |
| Many publications retrieved but few relevant | Refine the query to improve specificity. |
| Few publications retrieved but a high relevance rate | Seek another angle of evidence within the subquestion's scope, without broadening the research question. |

- *Limitation.* The diagnostics provide an indication of potential retrieval
  problems but cannot establish their underlying cause. Their effectiveness in
  improving subsequent retrieval would require a comparative evaluation.

**Traceability:** recorded for the evaluation and the changes; the reasons for
the mapping change and the count diagnostics are written retrospectively, not
recorded in the group phase.

### 7. Post-loop assessment, deterministic stopping and evidence verification (`df5e114`, `32caa6e`)

**What changed.** The action-based judges (`archive/sufficiency_judge.py`,
`archive/assessment-depracated.py`) were replaced by a single Assessment Judge
that runs after the loop. From the package reorganisation (`df5e114`) on, it
returns claims, gaps, limitations, contradictions, recommendations and a
sufficiency value, and no stop, refine or revise action. The loop stops
deterministically: when every subquestion meets its coverage target, when no
new queries remain, or at the operational limit (`agent/controller.py`,
statuses `coverage_met`, `no_new_queries` and `operational_limit_reached`).

**Why.** The LLM-based sufficiency assessment repeatedly continued retrieval
until the execution limits were reached; the aim was predictable stopping and
fewer unnecessary iterations. The design report notes the cost: meeting the
coverage target does not mean the evidence is sufficient, and the qualitative
sufficiency assessment left the retrieval loop (section 5; Appendix E,
"Deterministic stopping decisions"). The committed assessment sample is
consistent with this but does not show it: the action-based assessment chose
`refine_search` in 6 of its 9 scenarios (step 2).

**Evidence verification (`32caa6e`).** The Assessment Judge first received only
the Screening Judge's findings and gaps. Following observations of unsupported statements, the
publications' titles and abstracts were passed to it again, and its
verification and synthesis became one call (`agent/assessment_judge.py`). The
design report says human evaluation showed better alignment between claims,
limitations, recommendations and cited evidence, at a higher token cost
(section 6 and Appendix E, “Evidence verification”).

**Timing of the human review.** Table G2 mentions an additional reasoning task and aligned output formats. The reports reviewed on 14 November may therefore have been generated after evidence verification was introduced. The shared commit of 16 November does not establish the order of implementation and review. The partial annotations described in step 8 cannot establish whether verification improved alignment without comparable pre-change ratings.

**Standardised synthesis.** The output categories of the two systems' syntheses
were aligned, for human annotation and comparison (design report, Appendix E,
"Standardised synthesis").

**Data.** Synthetic sufficiency scenarios (`evaluation/evidence_scenarios.json`,
`evidence_scenarios_v2.json`); their labels are hypotheses for inspection, not
validated targets (`evaluation/README.md`).

**Not recorded.** The runs in which the sufficiency judge reached the limits,
and a before-and-after comparison of the reports, so the improvement cannot be
shown from the repository.

**Traceability.** Partly recorded. The implementation and evaluation scenarios are available. The link between the review in step 8 and the verification change remains unconfirmed.

### 8. Baseline comparison (`32caa6e`)

**What was evaluated.** The adaptive agent against the fixed-search baseline
(`agent/baseline.py`, `evaluation/run_comparison.py`), in two iterations
(design report, Appendix G, Tables G1 and G2). Between them, a reasoning task was
added to the Assessment Judge and the output formats were aligned. The adaptive
agent used more API calls and tokens (iteration 1: 9 API calls and 12,744
tokens against 2 and 2,102; iteration 2: 13 and 18,594 against 2 and 2,327),
and neither agent reached sufficient evidence. The design report concludes that
there was no conclusive benefit from the adaptive agent, on only two
comparative tests (section 5).

**Human review on 14 November 2026.** Following the second iteration of the baseline and adaptive agent comparison, a sample of outputs from both agents was manually annotated to assess the feasibility of the qualitative evaluation framework (`evaluation/data/human_annotations/comparison/comparison_R1.xlsx`, R1, 2026-11-14). The workbook contains the research question, the adaptive agent’s research plan, both agents’ search queries and their report statements, alongside the supporting abstracts. Each reviewed statement was scored from 1 (unsupported or contradicted) to 4 (fully supported), and citation attribution was assessed. All 11 baseline statements and 5 of the 15 adaptive statements were scored. The review was not blind, as R1 knew which agent produced each statement.

**Missing records.** The repository lacks the original execution logs needed to verify the figures in G1 and G2. The group-phase review scores were not summarised.

**Limitations.** The partial review tested whether the annotation framework could be applied. It cannot establish comparative performance. A full end-to-end comparison, with a
sampled blind human review, was subsequently completed as part of the
individual assignment (ADR-003).

**Traceability.** Partly recorded. The iteration 2 human annotations are available in the repository. The original execution logs were not committed, preventing independent verification of the quantitative results reported in Appendix G.

## Summary

🤖 *The summary was generated with Claude Code with the repository owner's input, review and edits*
| Step | Inputs | Outputs | Human labels | Reason for the change |
|------|--------|---------|--------------|-----------------------|
| 1. Relevance judge | Recorded | Recorded | Recorded (R1) | Design report (zero-shot); tests 1 to 2 written retrospectively |
| 2. First pipeline, Replan | Recorded | Partly (assessment sample only) | Recorded (R1) | Design report (Replan removed) |
| 3. Consolidated calls | Recorded | Partly (no Table E2 runs) | Partly (R1, 28 of 76; the results file's comparison columns are keyword-assisted) | Design report |
| 4. Screening schema, coverage | Recorded | Recorded | Recorded (R1) | Design report |
| 5. Screening samples | Recorded | Recorded | Recorded (R1, committed after the tag) | Comparison computed after the group phase |
| 6. Planner | Recorded | Recorded | Recorded (R1); summary computed after the group phase | Design report (modes); audit in `evaluation/README.md`; mapping and count diagnostics written retrospectively |
| 7. Assessment, stopping, verification | Partly | No paired runs | Partial review in step 8, version uncertain | Design report |
| 8. Baseline comparison | Code and review question | Partial reports and review workbook | Recorded (R1, sample, not blind) | Design report |

## Limitations

- Earlier prompt versions and some execution records could not be located in the repository (R-026).
- The design report's figures in steps 3, 7 and 8 cannot be checked against the
  repository, because their runs were not committed.
- The recomputed figures in step 1 use the committed result files as they are;
  how those runs were made is not recorded.
- The chronology is reconstructed retrospectively. Interpretations of the available records remain subject to the limitations described above.
- The subsequent development practice specified in CLAUDE.md (“Prompts and evaluations”) is to commit each prompt change alongside its results.

## References

Grant, A., de Jonge-Gryciuk, A., Lopez, J.C. and Halimi, N. (2026) *Academic
Research Assistant: System Design Proposal Report*. Unpublished group report,
Intelligent Agents Module. University of Essex.
