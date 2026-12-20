# Experiment v1: the adaptive agent against the fixed-search baseline (ADR-003)

- Date: 2026-12-20
- Code: the tag `experiment-v1`, commit `d174ca9` (the merge commit of PR #14), with a clean working tree (`runs/experiment.json`: `freeze_check.frozen` true, `dry_run` false)
- Plan: `docs/decisions/ADR-003-experiment-plan.md`, with the questions, rubric, judge prompt and sampling seed recorded in its Validation section before any run
- Model: `gpt-6-luna` for both systems, temperature 0, reasoning effort `none`; the LLM judge is `gpt-6-sol`
- The runs and the judge were run by the repository owner, from the repository root, at the tag. The review sheet, the judge estimates and the analysis were produced by Claude Code with the commands below

## What was run

| Step | Command | When (UTC) |
|---|---|---|
| 24 runs | `caffeinate -is .venv/bin/python -m evaluation.experiment.run_experiment --output-dir reports/experiment-v1` | 13:26:21 to 13:31:06 |
| Review sheet | `python -m evaluation.experiment.make_review_sheet --experiment reports/experiment-v1 --seed 20261220 --output-dir reports/experiment-v1-review` | 13:34 |
| LLM judge, all statements | `report_judge all --experiment reports/experiment-v1 --output reports/experiment-v1-judge/judge_all.json` | 15:37:43 to 15:47:19 |
| LLM judge, the review sample | `report_judge sample --items reports/experiment-v1-review/review_items.json --output reports/experiment-v1-judge/judge_sample.json` | 15:47:19 to 15:48:54 |
| Human review | The repository owner scored `review_sheet.xlsx`, blind (3.5 hours) | sheet last saved 17:00 |
| Analysis | `python -m evaluation.experiment.analyse --experiment reports/experiment-v1 --sheet … --key … --judge-sample … --judge-all … --output-dir reports/experiment-v1-analysis` | after the review |

## Departures from the plan

- **Order.** ADR-003 sets the order runs, LLM judge, human review. The repository owner began the human review before the judge ran, to make sure there were no issues with the data before running the judge, and ran the judge when more than half of the review was done. The judge's output was not opened until the review was complete, so the review stayed blind to it, which is what the order is for.
- **Two unscored decisions.** The first analysis refused the sheet: sufficiency decisions D06 and D07 had no value. The repository owner scored them and saved the sheet; the analysis then ran. No result had been produced or seen before that.
- **Scoring time.** The review of 40 statements and 8 decisions took 3.5 hours. The dry run (12 items in 16 minutes) suggested about 75 minutes.
- **Two columns added to the sheet.** The reviewer added `Reviewer` and `Date` columns to the Statements tab. The analysis does not read them. `Reviewer` held the reviewer's name in 29 rows; in the copy in this folder, a script replaced each of those cells with `R1` and changed no other cell (every other value checked identical). The analysis in this folder was produced from that copy; it is identical to the analysis of the original sheet except for the sheet's hash (`inputs.sheet_sha256`).

## Run health

| | Adaptive | Baseline |
|---|---|---|
| Runs completed (counted attempt 0, no re-run, no resume) | 12 of 12 | 12 of 12 |
| Status | `coverage_met` 12 | `completed` 12 |
| Verifier integrity passed | 12 of 12 | 12 of 12 |
| References verified / conflict / unresolved | 45 / 4 / 6 of 55 | 99 / 0 / 9 of 108 |
| Judge items without a result | 0 | 0 |

## Primary measure: citation recall (human, pooled)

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

## Decision rule

| Condition | Value | Met |
|---|---|---|
| Recall at least 5 points higher | −30.0 points | No |
| Citation precision not lower (LLM judge) | adaptive 99.7% (301 of 302), baseline 99.5% (389 of 391) | Yes |
| No integrity failures | 0 | Yes |
| Higher on at least 3 of 4 questions | 0 of 4 | No |

**Outcome: no demonstrated benefit.** The rule has no outcome for a result in the other direction; the baseline's recall is higher, and the 95% interval for the difference excludes zero.

## LLM judge against the human labels

- Claim support: agreement 80.0% on 40 statements; Cohen's kappa 0.37. Of the 10 statements the reviewer scored Partial or None, the judge scored 6 Full. The judge scored 1 statement Partial that the reviewer scored Full.
- Sufficiency: agreement on all 8 decisions (7 Agree, 1 Disagree); this rests on one decision per run-1 report.
- Citation relevance: validated on the 11 single-citation statements (all Relevant, all agreed); the 28 multi-citation statements are not validated.
- Over all statements of all runs, the judge scored adaptive 117 of 133 Full (88.0%) and baseline 142 of 155 Full (91.6%), with no None.

## Secondary measures

- **Evidence used.** The adaptive agent retrieved 3 to 8 publications per run (mean 5.75) and passed 2 to 6 to its assessment (mean 4.58); the cap of 9 was never reached. The baseline retrieved and used 9 in every run.
- **Share of selected publications cited.** Adaptive 95.1%, baseline 73.1% (mean per run).
- **Coverage.** Every adaptive run met the coverage target on both of its subquestions.
- **Sufficiency levels (model).** Adaptive: partial 10, sufficient 2. Baseline: partial 8, sufficient 4. Human agreement with the level: adaptive 3 of 4, baseline 4 of 4.
- **Variation across runs.** The baseline's evidence was identical across its three runs of each question (overlap 1.0), and so was its level. The adaptive agent's evidence overlapped 0.17 to 0.58 between runs, and its level changed between runs for Q1 and Q4.
- **Cost and time.** LLM cost (list prices, not a billing figure): adaptive 0.0231 USD, baseline 0.0089 USD (ratio 2.6). API calls: adaptive 76, baseline 24 (OpenAlex and Crossref requests not priced). Run time: adaptive 183.8 s, baseline 78.9 s in all. The LLM judge cost 1.60 USD (all) and 0.08 USD (sample).

## Observations, not tested

- The adaptive agent worked from fewer publications than the baseline (mean 4.58 against 9), because it retrieves 3 results per query and its screening kept 2 to 6. Its reports cited almost all of them. Fewer publications per report may explain part of the lower recall, but the experiment was not designed to test this, and it is not tested here.
- The adaptive agent's lower recall comes mainly from Partial scores (7 against 2); the reviewer's justifications say which parts were unsupported.

## Limitations

- One reviewer, 20 statements per system; a single statement moves a system's recall by 5 points.
- The relatively wide Wilson intervals indicate substantial uncertainty due to the small sample size.
- The 95% Newcombe confidence interval (−52.5 to −2.9 percentage points) indicates a statistically significant deterioration in citation recall for the adaptive agent compared with the baseline, assuming independent observations. However, given the small sample size and potential dependence between statements generated for the same research question, this finding should be treated as preliminary. The pre-registered decision rule has no outcome for a result in this direction, so the formal outcome is “no demonstrated benefit”; the interval is reported so that the direction of the difference is not hidden.
- No report contained a contradiction, so that statement type is missing for all 8 run-1 reports (recorded, not substituted).
- Despite the high observed agreement rate (80%), Cohen’s Kappa (κ = 0.37) indicated only fair agreement after accounting for chance, on the benchmarks of Landis and Koch (1977), which its authors present as arbitrary but useful for interpretation. This may partly reflect the uneven distribution of annotation labels, with 75% of statements classified as fully supported by the human reviewer. The small sample size (n = 40) further limits the precision of this estimate.
- The judge was more lenient than the reviewer on claim support; citation precision rests on the judge, and multi-citation relevance is not validated.
- The sufficiency definitions are ambiguous for open questions (R-024; ADR-003 Limitations).
- The comparison is of the two workflows as configured (ADR-003 Settings), not of search quality alone.

## Evidence in this folder

- `runs/`: the experiment record (`experiment.json`), and for every run its `comparison.json`, states, reports (`report.md`, `report.html`), `verification.json`, `run_log.txt`, evidence files and Crossref records; `runs/crossref-cache/` is the experiment's Crossref cache
- `review/`: `review_sheet.xlsx` (the scored sheet), `review_items.json` and `review_key.json`
- `judge/`: `judge_all.json`, `judge_sample.json` and their console output
- `analysis/`: `results.json` and `summary.md`

Every text file was redacted by the rule of `evidence/README.md` (the home path becomes `~`, the hostname `<host>`); the workbook's metadata names no person, and its `Reviewer` cells read `R1` (see Departures from the plan).

Eight raw Crossref records are left out, because the repository's pre-commit secret check matches ordinary hyphenated words in them (a word ending in "risk" followed by a hyphen and more letters, in a paper title and in a URL); they contain no credential. They are the records for DOIs `10.3390/s22020538` (Q4 baseline, runs 1 to 3) and `10.1080/07853890.2021.2009128` (Q3 adaptive, runs 1 to 3), and two files of `runs/crossref-cache/` for the same DOIs. The verifier's results for those references remain in each run's `verification.json`, and the analysis does not read the records, so it still reproduces; those two references cannot be re-checked offline from this folder alone. Running the analysis on this folder, with the command above and these paths, gives `results.json` and `summary.md` identical to the ones here.

## References

Landis, J.R. and Koch, G.G. (1977) ‘The measurement of observer agreement for categorical data’, *Biometrics*, 33(1), pp. 159–174. Available at: https://doi.org/10.2307/2529310.
