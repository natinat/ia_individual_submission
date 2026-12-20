# Review rubric

The one source of the review rules (ADR-003). The instructions in the review sheet and
the LLM judge's prompt are both generated from this file, so the human reviewer and the
judge apply the same rules. Each section's audience is given in the comment under its
heading: `human` (the review sheet), `judge` (the LLM judge's prompt), or both. The
marker `{{SUFFICIENCY_DEFINITIONS}}` is replaced with the definitions in
`agent/sufficiency.py`, which are not copied here.

## Claim support
<!-- audience: human, judge -->

Break the claim into its parts. For each part, ask whether it is supported by at least
one of the cited publications; different parts may be supported by different
publications.

- Full: every part is supported.
- Partial: some parts are supported and some are not.
- None: no part is supported.

Citations that support no part do not lower the score: citation relevance is assessed
separately (by the LLM judge).

Judge only whether the claim is supported, not whether it is important or a real gap or
limitation: if a supported claim seems too strict or unimportant, score its support as it
is and write the objection in the justification.

For the assessment, ignore its sufficiency conclusion entirely when scoring support (for
example, "therefore the evidence is partial"). Score only whether the factors, findings
and limitations it lists are supported by the cited publications. Whether the
sufficiency level is right is judged only in the Sufficiency section.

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
Judge whether the level follows the sufficiency definitions as written, not your own
standard. If you find the definitions themselves unrealistic for the question, say so in
the justification.
When disagreeing, the justification names the aspect of the research question
concerned: an aspect that has evidence although the level says it has none, or an
essential aspect without evidence that the level does not account for.

## Citation relevance
<!-- audience: judge -->

For each publication cited by the statement, judge it on its own abstract:

- Relevant: the publication supports at least one part of the statement.
- Irrelevant: the publication supports no part of the statement.
