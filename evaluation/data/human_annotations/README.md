# Human annotations

Human labels for the evaluation of the Screening Judge and the Planner. They were
kept in Google Sheets during the group phase and never committed (R-013 in
[`docs/remediation_log.md`](../../../docs/remediation_log.md)). The workbooks here
are anonymised copies of the exports.

## Provenance

All three workbooks are **group-phase work**. They were created and scored on 10
and 11 November 2026, before the tag `group-submission`. They are committed after
the tag only as a record of that work, which was missing from the repository.
They are not new individual work. Any annotation made after this commit will be
listed separately as individual work.

- **R1** is the repository owner. Every scored item in these files was scored by
  R1.
- **R2** is another Group B member. R2 scored planner cases in a separate sheet,
  which is not included here.

## Files

| File | What was labelled | Items | Reviewer | Review dates | Original Sheet title |
|------|-------------------|-------|----------|--------------|----------------------|
| [`screening/screening_bedtime.xlsx`](screening/screening_bedtime.xlsx) | Screening Judge output for 12 publications on the research question "How do bedtime routines and sleep habits affect sleep quality among children aged 6–12 years?" | 12 of 12 scored | R1 | 2026-11-11 | `screening_evaluation_sample_bedtime` |
| [`screening/screening_ai.xlsx`](screening/screening_ai.xlsx) | Screening Judge output for 12 publications on the research question "How does the use of generative AI tools affect critical thinking skills among undergraduate university students?" | 12 of 12 scored | R1 | 2026-11-11 | `screening_evaluation_sample_ai` |
| [`planner/planner_R1.xlsx`](planner/planner_R1.xlsx) | Planner output for 16 cases: 12 initial plans and 4 requeries | 16 of 16 scored (two scores added after export; see below) | R1 | 2026-11-10 (initial cases), 2026-11-11 (requeries) | `Planner evaluation` |

All three files were exported on 2026-12-17. The Sheet titles are the export file
names without the `-annotated` suffix.

## Scales and rubrics

Each workbook contains its full rubric, in its "Review guide" or "Review rubric"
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

- **Blind labelling.** R1 labelled blind. **All judge output columns were
  hidden during annotation**, until scoring was complete. The exported files do not
  reflect this. In `screening_ai.xlsx` only the judge's relevance column (K) is still hidden, and
  in the other files no column is hidden. The hidden or visible state in these
  files is therefore not evidence of how the labelling was done.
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
