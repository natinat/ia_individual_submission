# ADR-006: Three-level evidence sufficiency for both systems

## Status

Accepted

Note (2026-12-20, dry run of the experiment's review): the definitions are ambiguous for open questions; this is recorded as a known limitation under Consequences, with a proposed revision as future work. The definitions are unchanged.

## Date

2026-12-19

## Context

The design specifies evidence sufficiency as one of three levels: Sufficient, Partial or Insufficient. The code recorded it as a yes/no value, `evidence_sufficient`, in the output schema that the adaptive Assessment Judge and the baseline synthesis share (R-022). A yes/no value cannot tell evidence that answers part of the question from evidence that answers none of it, so "no" covered both.

Both systems use the same schema and the same synthesis instructions, so the comparison is fair only if both judge sufficiency against the same reference. The adaptive agent has subquestions and the baseline does not, so that reference is the research question for both.

## Decision

The shared schema has one field, `evidence_sufficiency`, with the values `sufficient`, `partial` and `insufficient`. It replaces `evidence_sufficient` in both systems, and the assessment format becomes 3.

**Definitions.** Both systems are given these definitions in their instructions (`agent/sufficiency.py`):

- **Sufficient** (`sufficient`): the supplied abstracts support a qualified answer to the research question as a whole: each essential aspect of the research question is addressed by at least one cited publication. Limitations (for example associations only, small or narrow samples) may remain and must be stated; they do not lower the level by themselves.
- **Partial** (`partial`): the supplied abstracts support an answer to some aspects of the research question, but at least one important aspect has no supporting evidence in this sample. The assessment must name the aspects without evidence.
- **Insufficient** (`insufficient`): the supplied abstracts do not support an answer to the research question or any important part of it: the evidence is absent, off-topic, or does not address the outcome the question asks about.

The level judges the retrieved sample, not the wider literature. The reference is the research question for both systems. The adaptive agent's instructions add that its subquestions state the essential aspects, but that the reference is the research question.

Conflicting evidence on an aspect counts as addressing it, and the conflict is stated as a limitation.

Partial coverage of the population or age range is a limitation, unless no publication covers an essential part of it; only then is that part an aspect without evidence.

The wording of the assessment follows the level: "supports a qualified answer to the research question" is used only when the level is sufficient. For partial, the assessment states which aspects the evidence answers and which have no evidence.

Whether an aspect is essential is a judgement. It is left to the offline Agree / Disagree review, which uses the same definitions.

**Reports.** `report.md` and `report.html` show the level with its definition in plain words, for example "Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence)."

- Sufficient: the retrieved studies are enough for a qualified answer to the whole question
- Partial: the retrieved studies answer some parts of the question, but important parts have no evidence
- Insufficient: the retrieved studies are not enough to answer the question

When there is no screened-relevant evidence, no model is called, and the level is `insufficient`, set by rule. The report says "set by rule: no screened-relevant publications" instead of "model assessment", and the state records `evidence_sufficiency_source` as `rule` (otherwise `model`).

**Stored and exported.**

- The adaptive state keeps the level in `assessment_results` (`assessment_format_version` 3).
- The baseline state keeps it in `synthesis`, with `synthesis_format_version` 3, and in `evidence_outcome`, which no longer has the derived yes/no `insufficient_evidence`.
- `verification.json` records the level, its format and its source as `evidence_sufficiency`, and `comparison.json` copies it per workflow.
- The verifier compares the level the report shows with the state (ADR-004).

**Old saved data.** An older state is not converted.

- A state without format 3 (adaptive format 1 or 2, or a baseline state without `synthesis_format_version`) keeps the yes/no value and is rendered in its original wording.
- `report.md` is unchanged for these states, so they still re-verify; `report.html` and `verification.json` mark the value as the old yes/no format.
- A yes/no value is never mapped to a level, because "no" could mean partial or insufficient.

**Evaluation inputs.** The evaluation scripts refuse inputs in the yes/no format with a message that says why and that old files are not converted.

- `evaluation/evaluate_evidence_sufficiency.py` reads only scenario files of assessment format 3 with an `expected_evidence_sufficiency` level.
- `evaluation/evaluate_assessment.py` refuses a workbook with the yes/no columns (`assessment_evidence_sufficient`, `human_expected_evidence_sufficient`).
- A format-3 scenario file (`evidence_scenarios_v3.json`) and workbook template (`assessment_evaluation_template_v3.xlsx`) are deferred until those evaluations are next needed, and so is the choice of their expected levels. Until then the existing scenario files and templates are kept unchanged, and the scripts refuse them.

**Human review.** The human-review CSV is unchanged. The Agree / Disagree review of the sufficiency level is designed with the blind review sheet, and it must show all the evidence supplied to the final call, not only the cited abstracts.

## Alternatives considered

- **Keep the yes/no value.** *Rejected because* it does not follow the design, and it cannot tell evidence that answers part of the question from evidence that answers none of it.
- **A numeric score.** *Rejected because* it suggests a precision that the abstracts cannot support, each threshold would need its own definition, and a reviewer can agree or disagree with a defined level more reliably than with a number.
- **Map old yes/no values to levels.** *Rejected because* "no" could mean partial or insufficient, so any mapping would invent information.

## Consequences

**Positive**

- Both systems give the same three levels against the same reference, so their sufficiency can be compared.
- A reader sees the level with its definition, and a partial answer is no longer reported as insufficient.
- The human Agree / Disagree review uses the same definitions as the systems.
- Saved runs from trials 1 and 2 keep their meaning and still render and re-verify.

**Negative**

- Levels from format 3 cannot be compared with yes/no values from earlier runs.
- The sufficiency evaluations cannot run until their format-3 inputs are made.
- Which aspects are essential is a judgement, so the model and a reviewer may disagree. The Agree / Disagree review measures this.
- **Known limitations (live trial 4).** The baseline named no specific aspect without evidence, and gave samples extending beyond age 5 as a reason for `partial`, although partial age coverage is a limitation. The adaptive agent counted limited coverage as no evidence. No further prompt changes are made before the experiment; these cases are left to the human Agree / Disagree review.
- **Known limitation (dry run of the experiment's review).** The definitions do not say which parts of a question are essential, so they are ambiguous for open questions such as "What factors…". Both agents read them strictly, asking for evidence on every factor category and on the exact age range, so open questions are rated `partial`; the LLM judge read them leniently, so that several supported factors and sufficient age overlap count as `sufficient`. It is accepted and not changed before the experiment, because both systems share the definitions and the comparison stays fair; the review judges the level against the definitions as written (ADR-003). Future work: "essential aspects are the parts the question names; for open questions, the evidence is sufficient if it identifies several supported factors for the population; sufficient overlap with the target age range counts as covering it."

## Validation

- `tests/test_sufficiency_levels.py`:
  - The schema offers exactly the three levels and rejects anything else, including the old field
  - Both systems are given the definitions, including the rules on conflicting evidence, partial population coverage and the wording for each level, and only the adaptive agent the subquestion sentence
  - Each level is rendered in `report.md` and `report.html` and verified for both systems, and a report showing another level fails integrity
  - No evidence is `insufficient` by rule
  - Old states keep their wording, are marked in the HTML and are not mapped
- `tests/test_baseline.py`, `tests/test_controller_integration.py` and `tests/test_end_to_end.py`: the level and its source in both systems' saved outputs.
- `tests/test_run_comparison.py`: the level per workflow in `comparison.json`.
- `tests/test_evaluation_current.py`: format-3 scenarios run; yes/no scenario files and workbooks are refused and left unchanged.
- `evidence/tests/2026-12-19_36b8593_old-format-reverify.txt`: the saved runs of trials 1 and 2 (yes/no format) re-verified offline; the yes/no value is kept and not mapped.
- Live trial 3 (`evidence/trials/2026-12-19_681957e_trial-3.md`): both systems `partial` (model), accepted with the three-level schema. Its assessments opened with "support a qualified answer", which led to the two clarifications on wording and population coverage.
- Live trial 4 (`evidence/trials/2026-12-19_c565a41_trial-4.md`): both systems `partial` (model); neither uses "supports a qualified answer" for `partial`, and both state the aspects answered.

## Amendment history

| Date | What changed | Why | PR |
|------|--------------|-----|----|
| 2026-12-20 | A known limitation recorded under Consequences (R-024): the definitions are ambiguous for open questions; a revision is proposed as future work. The definitions are unchanged. | The dry run of the experiment's human review (ADR-003). | [PR #14](https://github.com/natinat/ia_individual_submission/pull/14) |
| 2026-12-29 | The references to remediation entry R-024 are removed from the Status note and the known limitation under Consequences; R-024 is withdrawn. The limitation and the definitions are unchanged. | An accepted limitation is recorded in the ADR, not in the remediation log. | [PR #16](https://github.com/natinat/ia_individual_submission/pull/16) |

🤖 The above documentation was generated with Claude Code with the repository owner's input, review and edits