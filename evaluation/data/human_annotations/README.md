# Human annotations

Human labels for the evaluation of the Screening Judge, the Planner and the
comparison of the adaptive agent with the baseline. They were
kept in Google Sheets during the group phase and never committed (R-013 in
[`docs/remediation_log.md`](../../../docs/remediation_log.md)). The workbooks here
are anonymised copies of the exports.

## Provenance

All the workbooks here are **group-phase work**, scored before the tag
`group-submission` (2026-11-16). They are committed after
the tag only as a record of that work, which was missing from the repository.
They are not new individual work. Any annotation made after this commit will be
listed separately as individual work.

- **R1** is the repository owner. Every scored item in these files was scored by
  R1.

## Files

| File | What was labelled | Items | Reviewer | Review dates | Original Sheet title |
|------|-------------------|-------|----------|--------------|----------------------|
| [`screening/screening_bedtime.xlsx`](screening/screening_bedtime.xlsx) | Screening Judge output for 12 publications on the research question "How do bedtime routines and sleep habits affect sleep quality among children aged 6–12 years?" | 12 of 12 scored | R1 | 2026-11-11 | `screening_evaluation_sample_bedtime` |
| [`screening/screening_ai.xlsx`](screening/screening_ai.xlsx) | Screening Judge output for 12 publications on the research question "How does the use of generative AI tools affect critical thinking skills among undergraduate university students?" | 12 of 12 scored | R1 | 2026-11-11 | `screening_evaluation_sample_ai` |
| [`planner/planner_R1.xlsx`](planner/planner_R1.xlsx) | Planner output for 16 cases: 12 initial plans and 4 requeries | 16 of 16 scored (two scores added after export; see below) | R1 | 2026-11-10 (initial cases), 2026-11-11 (requeries) | `Planner evaluation` |
| [`comparison/comparison_R1.xlsx`](comparison/comparison_R1.xlsx) | Report statements (claims, evidence gaps, limitations, recommendations, assessment) of the baseline and the adaptive agent for the research question "Factors impacting sleeping habits of 1–5-year-old children", against the cited abstracts | Baseline: 11 of 11 scored; adaptive agent: 5 of 15 scored (items 1 to 5) | R1 | 2026-11-14 | `Baseline__Adaptive agent Human review` |
| [`assessment/assessment_R1.xlsx`](assessment/assessment_R1.xlsx) | Action-based assessment output for 10 scenarios on remote working (from `archive/assessement_evaluation_sample_assessed.xlsx`): whether to revise the search, whether to revise the plan, the final decision, and expected new subquestions | 9 of 10 labelled (the "Full evidence" scenario has no output and no labels) | R1 | 2026-11-08 (from R1; the workbook has no date column) | Not recorded; added on 2026-12-29 as a tab of a combined workbook |

The screening and planner files were exported on 2026-12-17; their Sheet titles
are the export file names without the `-annotated` suffix. The comparison file
was added on 2026-12-29; its Sheet title is its export file name. The assessment
file comes from one tab of a combined workbook of group-phase datasets, added on
2026-12-29. Its sheet is renamed "Assessment evaluation", as in the archived
file. The workbook's other tabs repeated labels already committed in
`evaluation/data/` (relevance tests, sufficiency cases and the 76-publication
screening data) and were not copied, so that each label set is kept once. The
assessment labels are the latest version of
`archive/assessement_evaluation_sample_assessed.xlsx`, whose human columns are
empty; `archive/` is not edited.

## Scales and rubrics

Each workbook contains its full rubric, in its "Review guide", "Review rubric" or
"Instructions"
sheet. In summary:

- **Screening** (sheet "Screening annotations"):
  - `human_relevance_1_4`: relevance of the publication to the research
    question, from 1 (not relevant) to 4 (highly relevant).
  - `human_relevant_3plus`: whether that relevance is 3 or more.
  - `human_findings_quality_1_5`: whether the judge's key findings are
    grounded in the abstract and useful, from 1 (very poor) to 5 (excellent).
  - `human_gaps_quality_1_5`: whether the judge's gaps fit their subquestions
    and are justified by the abstract, from 1 to 5. "N/A" means no gaps were
    identified.
  - Each score has a rationale column.
  - One publication in `screening_ai.xlsx` has the relevance label `N/A`.
- **Planner** (sheet "Planner evaluation"):
  - Five criteria, each scored 1 (poor) to 5 (strong), each with a rationale:
    `rq_alignment` (column X), `subquestion_coverage` (Z),
    `subquestion_distinctness` (AB), `query_usefulness` (AD) and
    `requery_novelty` (AF).

- **Assessment** (sheet "Assessment evaluation"): `human_revise_search (yes/no)`,
  `human_revise_plan (yes/no)`, `human_final_decision` (`refine_search` or
  `stop`) and `human_expected_new_subquestions` (free text), beside the judge's
  columns of the same names. The workbook has no rubric sheet.
- **Comparison** (sheets "baseline" and "Adaptive"; the plans and queries are in
  "Research Plan"):
  - `score`: support of the statement by the cited abstracts, from 1
    (unsupported or contradicted) to 4 (fully supported). Recommendations use
    a 1–4 justification scale, also in "Instructions".
  - `correct_attribution`: whether the cited publications support the
    statement.
  - `supporting_quote` and `notes` hold the evidence and the justification.
  - Adaptive item 5 is scored, but its `reviewer` and `review_date` are empty.
    Adaptive items 6 to 15 are unscored.

### Planner: which criteria apply to which cases

- **Initial cases (12)** are scored on columns X, Z, AB and AD. Column AF
  (`requery_novelty`) is `N/A`, because it applies only to requeries.
- **Requery cases (4)** are scored on column AF only. Columns X, Z, AB and AD
  are `N/A`.
- `N/A` therefore means "not applicable to this case", by design. It is not a
  missing score.

### Planner: two scores added after export

In the export, two score cells were empty: neither a score nor `N/A`. R1 gave
both scores in November 2026 but never typed them into the Sheet. They were
entered on 2026-12-18 by R1. The review date is left as the original annotation
date.

| Row | Case | Mode | Cell | Export | Now | Review date (unchanged) |
|-----|------|------|------|--------|-----|-------------------------|
| 13 | `RUN3_requery` | requery | AF `human_requery_novelty_1_5` | empty | 3 | 2026-11-11 |
| 15 | `RUN4_narrow` | initial | AD `human_query_usefulness_1_5` | empty | 4 | 2026-11-10 |

The matching rationale cell for row 15 (AE) is empty in the export and is still
empty. With these two scores, all 16 planner cases are scored on every criterion
that applies to them.

## Protocol

- **Blind labelling.** R1 labelled the screening, planner and assessment files blind. **All judge output columns were
  hidden during annotation**, until scoring was complete. The exported files do not
  reflect this. In `screening_ai.xlsx` only the judge's relevance column (K) is still hidden, and
  in the other files no column is hidden. The hidden or visible state in these
  files is therefore not evidence of how the labelling was done.
- **Comparison review not blind.** In `comparison/comparison_R1.xlsx`, R1 knew
  which agent produced each statement (the sheets are named by agent).
- **No inter-rater agreement.** The planner cases were scored by different
  reviewers with no overlap. These files contain only R1's scores, so
  inter-rater agreement cannot be computed. A second, overlapping set of labels
  is future work.

## Anonymisation

The exports' raw files are not in the repository. The copies here differ from
them in four ways only:

- Every reviewer name is replaced by `R1`.
- Two planner scores, missing from the export, are added (see "Planner: two
  scores added after export").
- Document metadata (author, last modified by, title) is removed.
- Empty comment-author and drawing parts are dropped.

The exports contained no cell comments, emails, Google links or hidden sheets.
The copies were checked against the exports: they have the same sheets, the
same row and column counts, and identical values in every cell except the
`reviewer` column and the two added planner scores.
