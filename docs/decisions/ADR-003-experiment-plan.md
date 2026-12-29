# ADR-003: Experiment plan for comparing the adaptive agent with the fixed-search baseline

## Status

Accepted

Note (2026-12-29): after the experiment-v1 results, an exploratory human annotation of each citation was added to the LLM judge validation (R-025); the decision rule is unchanged. See the Amendment history.

Note (2026-12-29): experiment v1 is complete. Outcome: no demonstrated benefit. The results are in `evidence/experiment-v1/experiment-report.md`, and the human validation of citation relevance is done (R-025).

## Date

2026-12-19

## Context

The comparison of the two systems recorded cost and coverage, but no quality measures or success thresholds were defined before it was run (R-006). Without measures and a decision rule fixed in advance, any result could be read as a benefit after the event.

The in-run checks are built: the deterministic verifier checks citation integrity, bibliographic accuracy against Crossref and the report against the saved state (ADR-004), and both systems give a three-level evidence-sufficiency assessment (ADR-006). None of these says whether a statement is supported by the publications it cites. That needs a review of the statements against the cited abstracts.

This ADR fixes the experiment before any experiment data exists: the systems and settings, the questions, the runs, the review, the measures and the decision rule.

## Decision

**Systems.** The adaptive agent and the fixed-search baseline, both run from one frozen tag, `experiment-v1`. The baseline's query is the research question text alone: one query, with no hand-written queries, because that is the fixed-search design. The hand-written baseline queries of trials 1 to 4 were a trial-only choice.

**Evidence cap.** Both final reports are written from at most 9 publications; the baseline chooses them by a fixed rule, the adaptive agent through its plan-screen-requery cycle. The experiment tests whether the adaptive choice yields better-supported reports, and at what extra cost.

- **Baseline:** its one query fetches 9 results, and it uses them in OpenAlex order (a fixed rule). Its selection limit is raised from 8 to 9.
- **Adaptive agent:** retrieval, screening and requery are unchanged. Of its screened-relevant publications, at most 9 go to the assessment, chosen by highest relevance score, with ties broken by retrieval order. The state records the choice (`assessment_selection`), and its `report.md` and `report.html` list any screened-relevant publication left out under "Not passed to the assessment", which the verifier checks against the state.
- Differences in search effort are part of the adaptive design and are measured: retrieved publications, calls, tokens, time and cost.

**Questions.** Four new research questions, in `evaluation/experiment/questions.json`:

| ID | Field | Research question |
|----|-------|-------------------|
| Q1 | Health | What factors are associated with burnout among hospital nurses? |
| Q2 | Education | How do Free School Meals affect attendance in UK secondary schools? |
| Q3 | Health | How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK? |
| Q4 | Technology | What factors influence employees' compliance with cybersecurity policies in organisations? |

- The questions were written by the repository owner.
- They are of similar scope and answerable from abstracts.
- They vary in question type as well as field, so the comparison does not rest on one question type: factors (Q1, Q4), the effect of a policy (Q2) and the effect of an event over time (Q3).
- None of the four appears in any earlier evaluation or trial: not the sleep question of the trials, and none of the questions or subquestions of the screening, planner, sufficiency or relevance datasets. This avoids development bias, since the prompts were developed on those questions.
- A fifth candidate, on generative AI and critical thinking, was excluded because it was used in the screening evaluation.

**Settings.** Both systems use the frozen defaults: 3 iterations (adaptive only), 40 API calls, 100,000 tokens, 3 results per query for the adaptive agent, a 6,000-token allowance for the final call, `gpt-6-luna` at temperature 0 with reasoning effort `none`, and `--structured-input`. Both retrieve English publications only (OpenAlex `language:en`), alongside the existing abstract and work-type filters. The baseline makes 1 query with 9 results and selects at most 9 publications.

**Progress log.** Both systems print one line per step while running and save the same lines as `run_log.txt` in each run's folder: the plan, each search, each screening batch, each coverage decision (including the assessment reserve), the publications passed to the assessment, the sufficiency level, the verifier's outcome and the report path. The log only reports; a run's state and reports are the same with or without it. Paths in the log follow the evidence redaction rule.

**Crossref cache.** The experiment starts from an empty Crossref cache. `run_experiment.py` points the verifier at a new cache directory for the experiment, so the lookups of the trials are not reused; the trial cache is kept unchanged. Every lookup records the date it was made (`retrieved_at`).

**Runs.** Three runs per question per system: 24 runs. Run 1 of each question and system is the review run, fixed in advance; runs 2 and 3 feed the automatic measures only. `run_experiment.py` runs them in a fixed order (by run number, then question, then system, the adaptive agent first) and records the code version and tag, the settings, the hash of `questions.json` and the run order. It refuses to run unless the working tree is clean and HEAD is the tag; a dry run can lift that check, and its outputs then say so.

- An infrastructure failure, where a run produced no output because a service it depends on was unavailable (a connection error, a timeout, a server error or a rate limit from the API or OpenAlex), may be re-run once, and the re-run is recorded as such.
- Any run that completes, including one that fails a check, counts as it is.
- A run interrupted before it finished (Ctrl-C, a crash or a power cut) left no result to count. The experiment stops, and `run_experiment.py --resume` continues it: every run already counted is kept and never redone, and the interrupted run is tried once more, in a new folder, recorded as such. An interrupted run gets two tries in all; after a second interruption the experiment stops for the repository owner to decide.
- Resuming changes nothing else. It refuses unless the code version, settings, questions file, number of runs and run mode are those of the run it continues, and it records when it resumed, from which run and why.

**Sampling.** From each run-1 report, one statement of each type: finding, evidence gap, limitation, contradiction, recommendation and assessment (the `claims`, `evidence_gaps`, `limitations`, `contradictions`, `recommendations` and `assessment` fields that both systems share). Where a report has several statements of a type, one is chosen at random with a fixed seed, which is recorded. The seed is 20261220, chosen before any experiment run; it is not changed after the review sheet is generated. A type with no statement is recorded as missing and never substituted. This gives at most 24 statements per system (4 reports, 6 types).

**Blinding.** The review sheet removes the system names, the plan, the coverage and the report layout. Statements are shuffled across systems and questions. The key that maps statements to systems and runs is kept in a separate file and joined only after the human review is complete.

**Review.** Two reviews of the same sampled statements, with the same rules (`evaluation/experiment/rubric.md`, the one source of both the review-sheet instructions and the judge's prompt):

- **Human review (R1, one reviewer, blind).** Claim support per statement: Full, Partial or None, with a justification when not Full. As in attribution evaluation (Rashkin et al., 2023), a statement is judged only against the sources it cites. The unit is the claim: the claim is broken into its parts, and a part is supported when at least one cited publication supports it, so different parts may be supported by different publications. Full means every part is supported, Partial some, None none. Extra citations that support no part do not lower the support level: citation relevance is scored separately, by the LLM judge. Support is scored apart from whether the claim is important, and an assessment's factual content apart from whether its level is right, which is the sufficiency decision. Sufficiency: one Agree or Disagree, with a justification, per run-1 report whose level was set by the model (source `model`); reports whose level was set by rule are excluded. For sufficiency the reviewer sees the question, the level, the assessment paragraph, the definitions and all evidence supplied to the final call, not only the cited abstracts.
- **LLM judge (`gpt-6-sol`, a different model from the agents).** The same fields as the human review, plus citation relevance per cited publication: Relevant or Irrelevant. It gets the same inputs as the human reviewer. It runs after the experiment over all saved runs, never inside a run, and never sees the human labels. Its model, settings and prompt hash are recorded with every result, and its calls are logged in the usage ledger as the component `report_judge`, separately from the systems' costs. A judge run saves its output after every item and, if interrupted, continues with `--resume`, judging only the items it has no result for; it has hard limits on calls and tokens (`evaluation/README.md`).

**Order.** Freeze, then the 24 runs, then the LLM judge over all saved runs, then the human blind review (without seeing the judge's output), then unblinding, then the analysis.

**Primary measure.** Citation recall: the percentage of human-reviewed statements marked Full, pooled per system (total Full divided by total reviewed), reported with the counts and a 95% Wilson score interval (Wilson, 1927). The names citation recall and citation precision follow Liu, Zhang and Liang (2023).

**Decision rule.** Fixed before any data:

- **Indicative benefit** when all four hold:
  1. The adaptive agent's pooled citation recall is at least 5 percentage points higher than the baseline's.
  2. The adaptive agent's citation precision is not lower than the baseline's. Citation precision is the share of cited publications judged Relevant by the LLM judge, pooled per system over all statements of all runs, and is reported with the judge's validation figures.
  3. There are no integrity failures in either system: the verifier's integrity checks pass on every completed run.
  4. The adaptive agent's per-question citation recall is higher on at least 3 of the 4 questions; ties count as not higher.
- **Confirmed benefit** when, in addition, the 95% interval for the difference in pooled citation recall (Newcombe's hybrid score method; Newcombe, 1998) excludes zero. This is not expected at this sample size.
- Otherwise: **no demonstrated benefit**.

The 5-point margin is a practical judgement, not a statistical one. With about 20 to 24 statements per system, one statement moves a percentage by about 4 to 5 points.

**Secondary measures.**

- The Full, Partial and None distribution per system
- The sufficiency levels, and the human Agree rate
- The LLM judge's claim support over all statements of all runs, with its agreement figures
- The verifier outcomes
- The share of selected publications that are cited
- Coverage
- Cost and time per component from the usage ledger, the cost ratio of the two systems, and the cost per Full statement
- Variation across the 3 runs: the overlap of selected publications, and the stability of coverage and of the sufficiency level

**LLM judge validation.**

- Claim support against the human labels: agreement, the confusion matrix and Cohen's kappa (Cohen, 1960).
- Sufficiency Agree / Disagree: agreement with the human, noting how few reports it rests on (at most 8).
- Citation relevance against labels derived from the human scores of single-citation statements: Full gives Relevant, None gives Irrelevant, and Partial is excluded. Precision and recall are reported. Citation relevance on multi-citation statements is stated as unvalidated.

**Not in this experiment.** The parameter and model experiments are planned separately, against these baseline settings.

## Alternatives considered

- **Hand-written baseline queries, as in the trials.** *Rejected because* it is not the fixed-search design, and it would add the author's search knowledge to one system only.
- **Questions from the development datasets.** *Rejected because* the prompts were developed on them, which would favour the system tuned on them.
- **Human review of every statement of every run.** *Rejected because* of the workload for one reviewer. The LLM judge covers every statement, and the human sample validates it.
- **An LLM judge inside the run.** *Rejected because* it would become part of the systems being compared, add to their cost, and could not be validated blind.
- **One run per question.** *Rejected because* it gives no information on how much the results vary between runs.
- **Reusing the trial Crossref cache.** *Rejected because* its entries were made on earlier dates during development, so lookups in one experiment would come from different dates.

## Consequences

**Positive**

- The measures, the threshold and the decision rule are fixed before any data, so the result cannot be fitted to the outcome (R-006).
- The human review is blind, and the judge never sees the human labels, so neither influences the other.
- One rubric file drives both reviews, so the human and the judge apply the same rules.
- Runs 2 and 3, the judge over all runs and the ledger give the automatic measures far more data than the human sample.

**Negative**

- The adaptive agent searches more than the baseline before choosing its 9 publications. That is the design being compared, so the extra effort is measured and set against any gain, not removed.
- The assessment reserve (ADR-002) still sizes the final assessment for every screened-relevant publication, so when more than 9 are relevant it keeps more budget back than the capped assessment needs. Retrieval, screening and requery are unchanged, as decided.
- **Limitations.**
  - Only 4 questions.
  - One reviewer, so there is no inter-rater agreement between humans.
  - Small samples: the primary measure rests on at most 24 statements per system, and statements from one report are not independent, which the intervals do not account for.
  - The model complies with the sufficiency definitions only in part (trial 4, ADR-006).
  - The sufficiency definitions (ADR-006) are ambiguous for open questions, because they do not say which parts of a question are essential. Both agents read them strictly, asking for evidence on every factor category and on the exact age range, so open questions are rated `partial`. The LLM judge read them leniently: several supported factors and sufficient age overlap count as `sufficient`. The dry run of the review showed this. It is accepted and not changed before the experiment, because both systems are given the same definitions and the comparison stays fair; the reviewer and the judge judge the level against the definitions as written. Future work: "essential aspects are the parts the question names; for open questions, the evidence is sufficient if it identifies several supported factors for the population; sufficient overlap with the target age range counts as covering it."
  - In the dry run the LLM judge was stricter than the human reviewer on the precision of a claim's factual parts, and more lenient on sufficiency. These are differences of judgement on 12 items; the experiment's validation of the judge measures them.
  - Citation relevance is validated against a human annotation of the 110 citations in the experiment-v1 review sample (R-025). The reviewer and the judge labelled every citation Relevant, so the agreement is 100% and Cohen's kappa is undefined. The sample contains no irrelevant citation, so it does not show whether the judge detects one; the judge's three Irrelevant labels lie outside the sample and were not reviewed. This is accepted: citation precision remains the judge's measure, and the decision rule and its outcome are unchanged.
  - `gpt-6-luna` has no dated snapshot, so the model behind the alias may change.
  - OpenAlex results may change over time, so the runs cannot be repeated exactly.
  - The verifier compares bibliographic fields as Crossref returns them, so a fault in Crossref's own record counts as a conflict in the bibliography counts of the system that cites the publication. Trial 5 found one: a Crossref title with a mis-encoded apostrophe ("Childrenâ€™s" for "Children’s"). The report shows both values side by side, so a reader can see the cause.

## Validation

The freeze, recorded on 2026-12-20:

- Tag: `experiment-v1` (annotated), on commit `d174ca9a20b779e3e617e8a133d30f07d23d88ab`, the merge commit of PR #14
- `evaluation/experiment/questions.json`: SHA-256 `442e85535d6e591226815eaa1b4c6149d7e5ed2a60baedab6789d52e9e19c4de`
- `evaluation/experiment/rubric.md`: SHA-256 `513982d1eda734392eed16f2f912dc8b1bcd780f4e10b8e33085ac24936957cc`
- Judge prompt (`PROMPT_SHA256` in `report_judge.py`): SHA-256 `f37b7a1de2d95377250a1485250c3d91a8f0adf5f12adbef09864d5a72ebaac4`
- Sampling seed: 20261220
- Freeze check at the tag (`run_experiment.py --plan`, which runs nothing): `clean` true, `tag_commit` the commit above, `frozen` true


The tools and the changes to both systems are tested offline, on synthetic data with known answers, before any experiment data exists:

- `tests/test_experiment_tools.py`: the rubric for both audiences; sampling, missing types and blinding of the review sheet; the judge's inputs, schema, prompt and ledger; the freeze check, run order, settings, fresh cache and re-run rule of `run_experiment.py`; the statistics, and each branch of the decision rule, with missing statement types and ties
- `tests/test_experiment_changes.py`: the evidence cap and its tie rule, the reports and verifier with the cap, the baseline's selection of 9, the progress log leaving state and reports unchanged, and the experiment's Crossref cache

Live trial 5 (`evidence/trials/2026-12-19_940f42f_trial-5.md`) ran `run_experiment.py` in dry-run mode on one trial-only question, with the frozen settings and a new, empty Crossref cache:

- The baseline ran one query, the question text, with 9 results, and passed 9 publications to its synthesis
- The progress lines in the terminal match `run_log.txt` for both systems, with no personal paths
- The venue rule applied once in each system, and every Crossref lookup records its date
- The cap of 9 was not reached (7 screened relevant), so it is tested offline only

## References

Cohen, J. (1960) 'A coefficient of agreement for nominal scales', *Educational and Psychological Measurement*, 20(1), pp. 37–46. Available at: https://doi.org/10.1177/001316446002000104.

Liu, N., Zhang, T. and Liang, P. (2023) 'Evaluating verifiability in generative search engines', in Bouamor, H., Pino, J. and Bali, K. (eds) *Findings of the Association for Computational Linguistics: EMNLP 2023*. Singapore: Association for Computational Linguistics, pp. 7001–7025. Available at: https://doi.org/10.18653/v1/2023.findings-emnlp.467.

Newcombe, R.G. (1998) 'Interval estimation for the difference between independent proportions: comparison of eleven methods', *Statistics in Medicine*, 17(8), pp. 873–890. Available at: https://doi.org/10.1002/(SICI)1097-0258(19980430)17:8%3C873::AID-SIM779%3E3.0.CO;2-I.

Rashkin, H., Nikolaev, V., Lamm, M., Aroyo, L., Collins, M., Das, D., Petrov, S., Tomar, G.S., Turc, I. and Reitter, D. (2023) 'Measuring attribution in natural language generation models', *Computational Linguistics*, 49(4), pp. 777–840. Available at: https://doi.org/10.1162/coli_a_00486.

Wilson, E.B. (1927) 'Probable inference, the law of succession, and statistical inference', *Journal of the American Statistical Association*, 22(158), pp. 209–212. Available at: https://doi.org/10.1080/01621459.1927.10502953.

## Amendment history

| Date | What changed | Why | PR |
|------|--------------|-----|----|
| 2026-12-20 | Validation records the freeze: the `experiment-v1` tag and its commit, the hashes of `questions.json`, the rubric and the judge prompt, the sampling seed and the freeze check. The plan is unchanged. | The record the plan required at the freeze. | [PR #15](https://github.com/natinat/ia_individual_submission/pull/15) |
| 2026-12-29 | The reference to remediation entry R-024 is removed from the limitation on the sufficiency definitions; R-024 is withdrawn. The limitation and the plan are unchanged. | An accepted limitation is recorded in the ADR, not in the remediation log. | [PR #16](https://github.com/natinat/ia_individual_submission/pull/16) |
| 2026-12-29 | An exploratory follow-up is added to the LLM judge validation: a human annotation of each citation in the review sample as Relevant or Irrelevant, on a new sheet without judge labels, system names or support scores, with agreement with the judge reported as percentage agreement and Cohen's kappa (R-025). The decision rule, the measures and citation precision as the judge's measure are unchanged. | The experiment-v1 results showed that citation relevance had no human validation for multi-citation statements; the follow-up was added after the aggregate results were known, so it is reported as exploratory (`evidence/experiment-v1/experiment-report.md`). | [PR #16](https://github.com/natinat/ia_individual_submission/pull/16) |
| 2026-12-29 | A limitation records the result of the citation annotation (R-025): 110 of 110 citations labelled Relevant by both the reviewer and the judge, kappa undefined, and no irrelevant citation in the sample to test the judge's detection of one. The decision rule and its outcome are unchanged. | An accepted limitation is recorded in the ADR, not in the remediation log. | [PR #17](https://github.com/natinat/ia_individual_submission/pull/17) |
| 2026-12-29 | A Status note records that experiment v1 is complete, with its outcome (no demonstrated benefit) and where the results are. The plan is unchanged. | Records that the plan has been carried out. | [PR #17](https://github.com/natinat/ia_individual_submission/pull/17) |

🤖 The above documentation was generated with Claude Code with the repository owner's input, review and edits