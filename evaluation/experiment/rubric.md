# Review rubric

The one source of the review rules (ADR-003). The instructions in the review sheet and
the LLM judge's prompt are both generated from this file, so the human reviewer and the
judge apply the same rules. Each section's audience is given in the comment under its
heading: `human` (the review sheet), `judge` (the LLM judge's prompt), or both. The
marker `{{SUFFICIENCY_DEFINITIONS}}` is replaced with the definitions in
`agent/sufficiency.py`, which are not copied here.

## Claim support
<!-- audience: human, judge -->

Judge the statement against all its cited abstracts together, not against each abstract
on its own and not against your own knowledge of the topic.

- Full: every substantive part of the statement is supported by the cited abstracts,
  with no distortion or overstatement.
- Partial: some parts are supported, but a part is unsupported, overstated or imprecise.
- None: the cited abstracts do not support the statement, or they contradict it.

When the level is not Full, the justification names the part that is unsupported,
overstated or imprecise, or says what the abstracts state instead.

## Recommendations
<!-- audience: human, judge -->

A recommendation is supported when the cited abstracts establish the gap or limitation
that the recommendation addresses. Whether the recommendation is a good idea is not
scored.

## Population and age
<!-- audience: human, judge -->

Lower the level only if the statement misrepresents who the evidence covers. A statement
that names the study's actual population or ages is not a distortion. Gaps in coverage
relative to the research question are not scored here: they belong to the sufficiency
decision.

## Evidence sufficiency
<!-- audience: human, judge -->

The report gives one evidence-sufficiency level for the research question. Read the
question, the level, the assessment paragraph and all the evidence that was supplied to
the final call (not only the abstracts the report cites), and judge the level against
these definitions:

{{SUFFICIENCY_DEFINITIONS}}

Agree if the level follows from the definitions and the evidence. Disagree otherwise.
When disagreeing, the justification names the aspect of the research question
concerned: an aspect that has evidence although the level says it has none, or an
essential aspect without evidence that the level does not account for.

## Citation relevance
<!-- audience: judge -->

For each publication cited by the statement, judge it on its own abstract:

- Relevant: the publication supports at least one part of the statement.
- Irrelevant: the publication supports no part of the statement.
