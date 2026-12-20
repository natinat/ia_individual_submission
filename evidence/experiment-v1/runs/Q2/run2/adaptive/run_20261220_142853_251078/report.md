# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

How do Free School Meals affect attendance in UK secondary schools?

## 2. Research Plan

- **subq1:** What is the effect of Free School Meals on attendance in UK secondary schools?
- **subq2:** Through what mechanisms do Free School Meals affect attendance in UK secondary schools?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 2 publication(s) — Meets minimum
- **subq2:** 2 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 9525 tokens; 2972 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1087 | 1084 | 173 | 0 | 1.63 | 0.0001 |
| screening | yes | 1 | 1974 | 0 | 620 | 0 | 3.29 | 0.0005 |
| assessment | yes | 1 | 2313 | 0 | 659 | 0 | 3.56 | 0.0006 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.39 | n/a |

- Budgeted calls: 5, tokens: 6826.
- Estimated LLM cost: $0.0012. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8166 | 1260 | 0 | 0.1543 |
| screening | 1 | 4672 | 2594 | 0 | 0.5552 |
| assessment | 1 | 9525 | 2972 | 0 | 0.312 |
- Estimate check: actual tokens exceeded the estimate in 0 of 3 calls (largest actual/estimate 0.5552).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Among 4,620 secondary pupils in Scotland, free school meal registration was uniquely associated with overall school absences alongside other socioeconomic measures. This is an association, not evidence that providing Free School Meals causes a change in attendance. [https://openalex.org/W3036114656]

### Evidence gaps

- The supplied abstracts do not establish the effect of Free School Meal provision on attendance in UK secondary schools: the Scottish study examines registration and absence associations, while the pilot abstract does not report attendance results for secondary pupils. [https://openalex.org/W3036114656, https://openalex.org/W2493917292]
- The supplied abstracts do not report mechanisms linking Free School Meals to secondary-school attendance. The pilot mentions activities to encourage meal take-up and inform parents, but does not state whether or how these affected attendance. [https://openalex.org/W3036114656, https://openalex.org/W2493917292]

### Evidence limitations

- The Scottish study concerns pupils in Scotland and measures free school meal registration, not the effect of receiving or extending meal provision; its reported findings are observational associations. [https://openalex.org/W3036114656]
- The pilot covered three local authorities and combined entitlement changes with supporting activities. Its abstract describes universal provision in two authorities for primary pupils and an eligibility extension for primary and secondary pupils in the third, limiting what can be inferred from the supplied text about secondary-school provision alone. [https://openalex.org/W2493917292]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future evaluations relevant to this question should report secondary-school attendance outcomes separately and distinguish the effects of meal provision from accompanying activities, since the supplied pilot abstract describes a combined approach but reports no attendance findings. [https://openalex.org/W2493917292]
- Future work addressing mechanisms should directly examine how Free School Meal provision may relate to attendance, because the supplied abstracts report no such mechanism evidence. [https://openalex.org/W3036114656, https://openalex.org/W2493917292]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer part of the question by showing an association between free school meal registration and overall absences among Scottish secondary pupils. They do not establish the effect of Free School Meal provision on attendance, or provide evidence about mechanisms, so they do not support a qualified answer to the research question as a whole. [https://openalex.org/W3036114656, https://openalex.org/W2493917292]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Mapping inequalities in school attendance: The relationship between dimensions of socioeconomic status and forms of school absence** — Markus Klein, Edward M. Sosu, Shadrach Dare; 2020  
OpenAlex ID: https://openalex.org/W3036114656 | DOI: https://doi.org/10.1016/j.childyouth.2020.105432
- **Evaluation of the Free School Meals Pilot: Impact Report** — Lorraine Dearden, Claire Crawford, Ellen Greaves, Victoria Brown, Sarah Kitchen, Colin Payne, Susan Purdon, Emily K. Tanner; 2012  
OpenAlex ID: https://openalex.org/W2493917292 | DOI: https://doi.org/10.1920/re.ifs.2024.0669

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 2 (verified 2, conflict found 0, unresolved 0)
- Claim support is not checked automatically.
- https://openalex.org/W3036114656: verified
- https://openalex.org/W2493917292: verified
