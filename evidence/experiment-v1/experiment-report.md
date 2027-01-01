# Experiment v1: the adaptive agent against the fixed-search baseline (ADR-003)

- Experiment Date: 2026-12-20
- Report updated 2026-12-29 (section 13) and 2027-01-01 (section 8)
- Code: the tag `experiment-v1`, commit `d174ca9` (the merge commit of PR #14), with a clean working tree (`runs/experiment.json`: `freeze_check.frozen` true, `dry_run` false)
- Plan: `docs/decisions/ADR-003-experiment-plan.md`, with the questions, rubric, judge prompt and sampling seed recorded in its Validation section before any run
- Model: `gpt-6-luna` for both systems, temperature 0, reasoning effort `none`; the LLM judge is `gpt-6-sol`
- The runs and the judge were run by the repository owner, from the repository root, at the tag. The review sheet, the judge estimates and the analysis were produced by Claude Code with the commands below


## 1. What was run
🤖 *This was generated with Claude Code with the repository owner's input, review and edits*

| Step | Command | When (UTC) |
|---|---|---|
| 24 runs | `caffeinate -is .venv/bin/python -m evaluation.experiment.run_experiment --output-dir reports/experiment-v1` | 13:26:21 to 13:31:06 |
| Review sheet | `python -m evaluation.experiment.make_review_sheet --experiment reports/experiment-v1 --seed 20261220 --output-dir reports/experiment-v1-review` | 13:34 |
| LLM judge, all statements | `report_judge all --experiment reports/experiment-v1 --output reports/experiment-v1-judge/judge_all.json` | 15:37:43 to 15:47:19 |
| LLM judge, the review sample | `report_judge sample --items reports/experiment-v1-review/review_items.json --output reports/experiment-v1-judge/judge_sample.json` | 15:47:19 to 15:48:54 |
| Human review | The repository owner scored `review_sheet.xlsx`, blind (3.5 hours) | sheet last saved 17:00 |
| Analysis | `python -m evaluation.experiment.analyse --experiment reports/experiment-v1 --sheet … --key … --judge-sample … --judge-all … --output-dir reports/experiment-v1-analysis` | after the review |


## 2. Method and terms

**Systems.** The adaptive agent (plans subquestions, searches OpenAlex, screens, may search again, then writes its report from at most 9 screened-relevant publications) and the fixed-search baseline (one search with the question text, the first 9 results, one synthesis call). Both write the same kinds of statement and are checked by the same verifier.

**Questions.** Four research questions, new to this experiment:

| ID | Field | Research question |
|----|-------|-------------------|
| Q1 | Health | What factors are associated with burnout among hospital nurses? |
| Q2 | Education | How do Free School Meals affect attendance in UK secondary schools? |
| Q3 | Health | How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK? |
| Q4 | Technology | What factors influence employees' compliance with cybersecurity policies in organisations? |

**Runs.** Each system ran each question three times (run-1, run-2 and run-3): 4 questions × 2 systems × 3 runs = 24 runs, in a fixed order. **Run 1** of each question and system was fixed in advance as the **review run**; its 8 reports (4 questions × 2 systems) are the **run-1 reports**. Runs 2 and 3 feed only the automatic measures (the LLM judge over all statements, cost and time, and the variation across runs); they were not reviewed by the human.

**Human review sample.** Drawn only from the 8 run-1 reports, with the seed 20261220: from each report, one statement of each of six types (finding, evidence gap, limitation, contradiction, recommendation and assessment), chosen at random where a report had several. That gives at most 48 statements; no report had a contradiction, so 40 were reviewed (20 per system). The sample also includes each run-1 report's sufficiency decision: 8 decisions. The sheet removes system names and shuffles statements across systems and questions; the key that maps them back was joined only after the review.

**Two reviews.**
- The **human review** (one reviewer, R1, blind) scored each statement's **claim support** against the abstracts it cites: **Full** (every part of the claim supported), **Partial** (some parts) or **None** (no part), and each sufficiency decision as **Agree** or **Disagree**. It did not score individual citations.
- The **LLM judge** (`gpt-6-sol`, same rubric) scored the same fields, and also each cited publication's **citation relevance** (Relevant or Irrelevant). It ran twice: over the human review sample (48 items: 40 statements and 8 decisions), to validate it against the human labels, and over every statement and sufficiency decision of all 24 runs (312 items: 288 statements and 24 decisions).

**Terms used in this report.**
- **Citation recall:** the share of human-reviewed statements scored Full, pooled per system. The primary measure.
- **Lenient citation recall:** same as citation recall, but counts statements scored Full or Partial.
- **Citation precision:** the share of cited publications the LLM judge scored Relevant, pooled per system over all statements of all runs.
- **Evidence:** the publications a run passed to its final call (the adaptive assessment, the baseline synthesis), from which its report is written; not everything it retrieved.
- **Sufficiency level:** the report's own rating of its evidence for the question (sufficient, partial or insufficient; ADR-006).
- **Overlap:** for two runs of the same question and system, the publications their evidence shares divided by the publications it contains in all; 1.0 is identical evidence.
- **Decision rule:** the conditions fixed in ADR-003 before any data that give the outcome (indicative benefit, confirmed benefit or no demonstrated benefit).

## 3. Departures from the plan

- **Order.** ADR-003 sets the order runs, LLM judge, human review. I decided to start with some human reviews before the judge ran, to make sure there were no issues. I then ran the judge when about half of the human review was done. The review was blind, meaning I did not open judge's output until the review was complete.
- **Scoring time.** The review of 40 statements and 8 decisions took 3.5 hours. The dry run (12 items in 16 minutes) suggested about 75 minutes. My assumption is that the dry run included less variety of questions, and therefore it was quicker to run through the samples.
- **Two columns added to the sheet.** I have added `Reviewer` and `Date` columns to the Statements tab just for my records. These columns were not part of the analysis. The `Reviewer` column held my name; in the copy in this folder, a script replaced each of those cells with `R1` and changed no other cell.

🤖 The figures in the following tables were generated with Claude Code with the repository owner's input, review and edits
## 4. Run health

| | Adaptive | Baseline |
|---|---|---|
| Runs completed (counted attempt 0, no re-run, no resume) | 12 of 12 | 12 of 12 |
| Status | `coverage_met` 12 | `completed` 12 |
| Verifier integrity passed | 12 of 12 | 12 of 12 |
| Citations checked against the run's evidence (citation integrity) / failures | 302 / 0 | 391 / 0 |
| References verified / conflict / unresolved | 45 / 4 / 6 of 55 | 99 / 0 / 9 of 108 |
| Conflicts by field | authors 4 | none |
| Judge items without a result | 0 | 0 |

## 5. Primary measure: citation recall (human, pooled)

| System | Full | Partial | None | Reviewed | Citation recall | 95% Wilson interval |
|---|---:|---:|---:|---:|---:|---|
| Adaptive | 12 | 7 | 1 | 20 | 60.0% | 38.7% to 78.1% |
| Baseline | 18 | 2 | 0 | 20 | 90.0% | 69.9% to 97.2% |

Difference (adaptive minus baseline): −30.0 percentage points; 95% Newcombe interval −52.5 to −2.9. The interval excludes zero, in the baseline's favour.

Per question (Full of 5 reviewed):

| Question | Adaptive | Baseline |
|---|---:|---:|
| Q1 | 2 | 4 |
| Q2 | 3 | 4 |
| Q3 | 3 | 5 |
| Q4 | 4 | 5 |

## 6. Decision rule

| Condition | Value | Met |
|---|---|---|
| Recall at least 5 points higher | −30.0 points | No |
| Citation precision not lower (LLM judge) | adaptive 99.7% (301 of 302), baseline 99.5% (389 of 391) | Yes |
| No integrity failures | 0 | Yes |
| Higher on at least 3 of 4 questions | 0 of 4 | No |

**Outcome: no demonstrated benefit.** The rule has no outcome for a result in the other direction; the baseline's recall is higher, and the 95% interval for the difference excludes zero.

## 7. LLM judge against the human labels

- **Claim support:** agreement between judge and human review stands at 80.0% on 40 statements; Cohen's kappa is 0.37 (Cohen, 1960). Of the 10 statements the human review scored Partial or None, the judge scored 6 Full. The judge scored 1 statement Partial that the human reviewer scored Full.
- **Sufficiency:** agreement on all 8 decisions (7 Agree, 1 Disagree); this is based on one decision per run-1 report.
- **Citation relevance:** validated on 11 of the 12 single-citation statements (all Relevant, all agreed); the twelfth, scored Partial by the human reviewer, has no derived relevance label and was left out. The 28 multi-citation statements were not originally validated. These were done after the experiment and documented in section 13.
- Over all statements of all runs, the judge scored adaptive 117 of 133 Full (88.0%) and baseline 142 of 155 Full (91.6%), with no None.

## 8. Secondary analysis

Two calculations added after the results, outside the plan of ADR-003. They do not change the decision rule or its outcome. Computed offline by `analysis/secondary_analysis.py`, output in `analysis/secondary_analysis.json`; the intervals use the same Wilson and Newcombe methods as the primary measure.

🤖 *The figures in the 2 tables below were generated with Claude Code with the repository owner's input, review and edits*

### 8.1. Sensitivity analysis: Partial counted as supported

A sensitivity analysis treating partially supported statements as supported reduced the performance gap from 30 to 5 percentage points. This suggests that the observed difference was largely driven by statements that were partly rather than fully supported. However, the adaptive agent still did not outperform the baseline.

| System | Full + Partial | Reviewed | Lenient citation recall | 95% Wilson interval |
|---|---:|---:|---:|---|
| Adaptive | 19 | 20 | 95.0% | 76.4% to 99.1% |
| Baseline | 20 | 20 | 100.0% | 83.9% to 100.0% |

Difference (adaptive minus baseline): −5.0 percentage points; 95% Newcombe interval −23.6 to 11.6. The interval includes zero. Per question (of 5 reviewed), the adaptive agent had 4, 5, 5 and 5 and the baseline 5 on every question; the only statement not counted is the adaptive statement scored None (Q1).

### 8.2. LLM-assessed citation recall: all statements

The full LLM-based evaluation showed a smaller performance gap while preserving the direction of the human-reviewed results. The evaluation did not demonstrate an improvement in citation recall for the adaptive agent.

| System | Full | Judged statements | Citation recall (LLM judge) | 95% Wilson interval |
|---|---:|---:|---:|---|
| Adaptive | 117 | 133 | 88.0% | 81.4% to 92.5% |
| Baseline | 142 | 155 | 91.6% | 86.2% to 95.0% |

Difference (adaptive minus baseline): −3.6 percentage points; 95% Newcombe interval −11.1 to 3.4. The interval includes zero. The judge scored the remaining statements Partial (adaptive 16, baseline 13) and none None. Per question, the adaptive share was higher only on Q3 (29 of 33 against 28 of 32). The interval assumes independent statements, but the 288 statements come from 24 runs of 4 questions, so statements of the same run or question are not independent, and the interval is narrower than the data justify. The LLM judge agreed with the human reviewer on 80% of claim support assessments (κ = 0.37). However, it classified six of the ten statements rated as partially supported or unsupported by the human reviewer as fully supported. This suggests a potential tendency towards more lenient assessments, which may inflate automated citation recall estimates.

## 9. Secondary measures

- **Evidence used.** The adaptive agent retrieved 3 to 8 publications per run (mean 5.75) and passed 2 to 6 to its assessment (mean 4.58); the cap of 9 was never reached. The baseline retrieved and used 9 in every run.
- **Share of selected publications cited.** Adaptive 95.1%, baseline 73.1% (mean per run).
- **Coverage.** Every adaptive run met the coverage target on both of its subquestions.
- **Sufficiency levels (model).** Adaptive: partial 10, sufficient 2. Baseline: partial 8, sufficient 4. Human review agreement with the level: adaptive 3 of 4, baseline 4 of 4.
- **Variation across runs.** As expected, the baseline agent's evidence was identical across runs (overlap = 1.0), since it runs the same query, receives the same OpenAlex results and synthesises at temperature 0; its sufficiency level was also unchanged. The adaptive agent's evidence varied more (overlap 0.17 to 0.58 between runs), and its sufficiency level changed for Q1 and Q4. This variation likely arises in its LLM steps (the plans and queries it writes, and the screening), which are not fully deterministic even at temperature 0; this was not tested.
- **Cost and time.** See Usage below.

## 10. Usage: time, API calls, tokens and cost

The following covers all 12 runs of each system. Costs are estimates from list prices, not billing figures; OpenAlex and Crossref requests are not priced here. API calls are those counted against each run's budget (LLM and OpenAlex); the verifier's Crossref requests come after the run and are listed apart.

🤖 The figures in the 3 tables below were generated with Claude Code with the repository owner's input, review and edits:

| | Adaptive | Baseline |
|---|---:|---:|
| Run time, all runs (mean per run) | 183.8 s (15.3 s) | 78.9 s (6.6 s) |
| API calls, all runs (mean per run) | 76 (6.3) | 24 (2.0) |
| of which LLM calls | 50 | 12 |
| of which OpenAlex requests | 26 | 12 |
| Crossref requests (verifier) | 30 | 31 |
| Tokens, all runs (mean per run) | 134,583 (11,215) | 68,536 (5,711) |
| LLM cost, all runs (mean per run) | 0.0231 USD (0.0019) | 0.0089 USD (0.0007) |
| Cost per Full statement (LLM judge, all statements) | 0.00020 USD | 0.00006 USD |

The adaptive agent cost 2.6 times as much as the baseline. By component:

| Component | Calls | Tokens | Latency (s) | Cost (USD) |
|---|---:|---:|---:|---:|
| Adaptive: initial plan | 12 | 15,666 | 24.7 | 0.0015 |
| Adaptive: requery plan | 2 | 3,034 | 3.8 | 0.0004 |
| Adaptive: screening | 24 | 60,563 | 71.3 | 0.0107 |
| Adaptive: assessment | 12 | 55,320 | 62.3 | 0.0105 |
| Adaptive: OpenAlex | 26 | – | 21.1 | – |
| Baseline: synthesis | 12 | 68,536 | 65.5 | 0.0089 |
| Baseline: OpenAlex | 12 | – | 12.8 | – |

The LLM judge (`gpt-6-sol`):

| Judge run | Calls | Tokens | Wall time | Cost (USD) |
|---|---:|---:|---:|---:|
| All statements | 312 | 675,712 | 9 min 37 s | 1.6013 |
| Review sample | 48 | 115,710 | 1 min 34 s | 0.0760 |

In all, the experiment's LLM cost was about 1.71 USD: 0.032 for the 24 runs and 1.68 for the judge.

## 11. Observations, not tested

- The adaptive agent worked with fewer publications than the baseline (a mean of 4.58 compared with 9). It retrieved three results per query and retained between two and six publications following screening. This design decision may have disadvantaged the adaptive agent by limiting the evidence available for synthesis. However, the adaptive agent cited almost all of its retained publications, whereas the baseline cited a smaller proportion. The extent to which evidence volume influenced citation recall was not tested.
- The adaptive agent’s lower citation recall was largely attributable to a higher number of partially supported statements (7 compared with 2). As the scoring methodology assigns no credit to partially supported statements, even minor unsupported elements result in the entire statement being excluded from the recall numerator. This was partially addressed in section 8.1 in this report. Future work may involve breaking down each statement into claims and scoring each of them, with the score being the share of claims that are supported out of all claims in the statement, as in the faithfulness measure of RAGAS (Es et al., 2024). In this way, partially supported statements would then receive proportional credit instead of none. This will require guidelines and a mechanism for splitting statements into claims, and a new annotation round.

## 12. Limitations

- The evaluation relied on a single human reviewer and a sample of 20 statements per agent, making the results sensitive to individual annotation decisions. A single statement can change an agent’s citation recall by five percentage points.
- The relatively wide Wilson confidence intervals (Wilson, 1927) reflect substantial uncertainty due to the small sample size. Given the educational and exploratory nature of this exercise, this limitation was considered acceptable, although a larger sample would be required to draw more robust conclusions.
- The outcome 'no demonstrated benefit' is the one the pre-set rule gives; the rule defined no outcome for a difference in the baseline's favour. The interval (−52.5 to −2.9 points) excludes zero (Newcombe, 1998), which points to lower citation recall for the adaptive agent, but it assumes independent statements; statements from the same report and question are not independent, so this is treated as preliminary.
- No report contained a contradiction, so that statement type is missing for all 8 run-1 reports (recorded, not substituted).
- Despite the high observed agreement rate (80%), Cohen’s Kappa (κ = 0.37) indicated only fair agreement after accounting for chance, on the benchmarks of Landis and Koch (1977), which its authors present as arbitrary but useful for interpretation. This may partly reflect the uneven distribution of annotation labels, with 75% of statements classified as fully supported by the human reviewer. The small sample size (n = 40) further limits the precision of this estimate.
- The human review tested the validity of the statements, marking as Full even if one citation could explain a given statement. This was sufficient for the 11 single-citation statements. However, since there were also multi-citations, where more than one citation was associated to a single statement, it highlighted a gap in the design, so a second human review was needed, evaluating each citation against its statement. This was done using the same sample, as the human reviewer did not yet observe the judge output, but only the total numbers listed in this report. Details on this can be found in section 13 (R-025).
- The sufficiency definitions are ambiguous for open questions (ADR-006 Consequences; ADR-003 Limitations).
- The comparison is of the two complete workflows as configured (ADR-003 Settings), not of search quality alone.

## 13. Follow-up citation annotation

To resolve the identified design gap on citation evaluation (R-025), another annotation run was done for each citation in the same sample of statements as Relevant (it supports at least part of the claim) or Irrelevant. The labels were made on a new sheet with no judge labels, system names or earlier support scores, in an order newly shuffled from the recorded seed. These were committed before any comparison with the judge. Agreement between the reviewer and the judge is reported as percentage agreement. Since both the reviewer and the judge labelled every citation Relevant, Cohen's kappa cannot be calculated. The decision rule is unchanged: citation precision remains the judge's measure, and this review only tests how far that measure can be trusted. Precision computed from the human labels is reported as exploratory. Limitations: the review was added after the aggregate results were known (it was blind at the item level only), and it uses a single annotator.

The blank sheet, `citation-review/citation_sheet.xlsx`, has 110 rows: one per statement and cited publication, for all 40 statements of the sample (12 cite one publication, 28 cite several). It was built offline by `citation-review/make_citation_sheet.py` (seed 20261220; a copy of the script as run, from `reports/` at the repository root) and committed before any labelling; the key that maps its rows to the statements is committed after the labelling, because it links each row to the earlier support score.

The labelled sheet, `citation-review/citation_sheet_labelled.xlsx`, and the key, `citation-review/citation_key.json`, were committed before any comparison with the judge. Only the `relevance` and `justification` columns differ from the blank sheet. Labelling took 1 hour 35 minutes.

### 13.1. Results

🤖 The figures in the table below were generated with Claude Code with the repository owner's input, review and edits:

Computed offline by `citation-review/compare_citations.py`, output in `citation-review/comparison.json`.

| Pairs | Human Relevant | Judge Relevant | Agreement | Cohen's kappa |
|---|---|---|---|---|
| All (110) | 110 | 110 | 110 of 110 (100%) | undefined |
| Single-citation statements (12) | 12 | 12 | 12 of 12 | undefined |
| Multi-citation statements (98) | 98 | 98 | 98 of 98 | undefined |

- The human reviewer and the judge agreed on every pair, and both labelled every citation Relevant. Cohen's kappa is undefined: with one category used by both raters, the agreement expected by chance is 1, so kappa is 0/0.
- Human-label precision (exploratory) is 110 of 110 (100%, Wilson 95% interval 96.6% to 100%) for the citations in the sample. This agrees with the judge's citation precision for all statements (adaptive 301 of 302, baseline 389 of 391).
- The reviewer added a note to two Relevant labels (C050, C063): each citation supports one part of its statement, but the statement rests mainly on the evidence as a whole, so the citation was hard to assess on its own.

Limitations of this result: the sample contained only Relevant scores, and therefore it can confirm that the judge does not label Relevant publications as Irrelevant. However, it did not contain any Irrelevant scores, and so it cannot confirm the judge would not label Irrelevant publications as Relevant. The judge's three Irrelevant labels (one adaptive, two baseline) lie outside the sample and were not reviewed. The decision rule and its outcome are unchanged.

## 14. Evidence in this folder

🤖 *This section was generated with Claude Code with the repository owner's input, review and edits*

- `runs/`: the experiment record (`experiment.json`), and for every run its `comparison.json`, states, reports (`report.md`, `report.html`), `verification.json`, `run_log.txt`, evidence files and Crossref records; `runs/crossref-cache/` is the experiment's Crossref cache
- `review/`: `review_sheet.xlsx` (the scored sheet), `review_items.json` and `review_key.json`
- `judge/`: `judge_all.json`, `judge_sample.json` and their console output
- `analysis/`: `results.json` and `summary.md`, and the secondary analysis (`secondary_analysis.py`, `secondary_analysis.json`)

Every text file was redacted by the rule of `evidence/README.md` (the home path becomes `~`, the hostname `<host>`); the workbook's metadata names no person, and its `Reviewer` cells read `R1` (see Departures from the plan).

Eight raw Crossref records are left out, because the repository's pre-commit secret check matches ordinary hyphenated words in them (a word ending in "risk" followed by a hyphen and more letters, in a paper title and in a URL); they contain no credential. They are the records for DOIs `10.3390/s22020538` (Q4 baseline, runs 1 to 3) and `10.1080/07853890.2021.2009128` (Q3 adaptive, runs 1 to 3), and two files of `runs/crossref-cache/` for the same DOIs. The verifier's results for those references remain in each run's `verification.json`, and the analysis does not read the records, so it still reproduces; those two references cannot be re-checked offline from this folder alone. Running the analysis on this folder, with the command above and these paths, gives `results.json` and `summary.md` identical to the ones here.

## References

Cohen, J. (1960) 'A coefficient of agreement for nominal scales', *Educational and Psychological Measurement*, 20(1), pp. 37–46. Available at: https://doi.org/10.1177/001316446002000104.

Es, S., James, J., Espinosa Anke, L. and Schockaert, S. (2024) 'RAGAs: automated evaluation of retrieval augmented generation', in Aletras, N. and De Clercq, O. (eds) *Proceedings of the 18th Conference of the European Chapter of the Association for Computational Linguistics: System Demonstrations*. St. Julians, Malta: Association for Computational Linguistics, pp. 150–158. Available at: https://doi.org/10.18653/v1/2024.eacl-demo.16.

Landis, J.R. and Koch, G.G. (1977) 'The measurement of observer agreement for categorical data', *Biometrics*, 33(1), pp. 159–174. Available at: https://doi.org/10.2307/2529310.

Newcombe, R.G. (1998) 'Interval estimation for the difference between independent proportions: comparison of eleven methods', *Statistics in Medicine*, 17(8), pp. 873–890. Available at: https://doi.org/10.1002/(SICI)1097-0258(19980430)17:8%3C873::AID-SIM779%3E3.0.CO;2-I.

Wilson, E.B. (1927) 'Probable inference, the law of succession, and statistical inference', *Journal of the American Statistical Association*, 22(158), pp. 209–212. Available at: https://doi.org/10.1080/01621459.1927.10502953.
