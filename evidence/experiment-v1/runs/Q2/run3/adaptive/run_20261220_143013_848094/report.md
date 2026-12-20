# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

How do Free School Meals affect attendance in UK secondary schools?

## 2. Research Plan

- **subq1:** What is the effect of Free School Meals on attendance in UK secondary schools?
- **subq2:** Through what mechanisms, if any, do Free School Meals affect attendance in UK secondary schools?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 2 publication(s) — Meets minimum
- **subq2:** 2 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 9601 tokens; 2981 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1087 | 1084 | 181 | 0 | 1.85 | 0.0001 |
| screening | yes | 1 | 1986 | 0 | 683 | 0 | 3.34 | 0.0005 |
| assessment | yes | 1 | 2357 | 1211 | 624 | 0 | 3.26 | 0.0004 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.32 | n/a |

- Budgeted calls: 5, tokens: 6918.
- Estimated LLM cost: $0.0011. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8166 | 1268 | 0 | 0.1553 |
| screening | 1 | 4678 | 2669 | 0 | 0.5705 |
| assessment | 1 | 9601 | 2981 | 0 | 0.3105 |
- Estimate check: actual tokens exceeded the estimate in 0 of 3 calls (largest actual/estimate 0.5705).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Among 4,620 secondary pupils in Scotland, free school meal registration was associated with overall school absences alongside other socioeconomic measures. This is an association with registration, not evidence that providing free meals changes attendance. [https://openalex.org/W3036114656]
- The supplied pilot report describes expanded free-meal provision in one area that included secondary pupils, but its supplied abstract does not report attendance findings; it therefore does not establish an attendance effect for secondary pupils. [https://openalex.org/W2493917292]

### Evidence gaps

- The supplied abstracts do not establish the effect of providing Free School Meals on attendance in UK secondary schools: the Scottish study reports associations with registration, while the pilot abstract gives no attendance results. [https://openalex.org/W3036114656, https://openalex.org/W2493917292]
- The supplied abstracts do not identify mechanisms through which Free School Meals might affect secondary-school attendance. The pilot mentions supporting activities but does not connect them to attendance outcomes or explain a mechanism. [https://openalex.org/W3036114656, https://openalex.org/W2493917292]

### Evidence limitations

- The Scottish study is observational and concerns free-meal registration as one socioeconomic measure; its reported associations cannot establish a causal effect of meal provision. [https://openalex.org/W3036114656]
- The pilot tested different provision approaches across three local authorities, and its abstract says findings should be interpreted in relation to the whole pilot approach, including supporting activities, rather than provision alone. The supplied description also indicates that universal provision was for primary pupils in two areas; secondary pupils were included in the expanded-eligibility approach in the third. [https://openalex.org/W2493917292]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future evaluations relevant to this question should report attendance outcomes for secondary pupils and distinguish the effects of meal provision from accompanying activities, since the supplied pilot abstract reports no attendance results and describes a combined intervention approach. [https://openalex.org/W2493917292]
- Research addressing mechanisms should measure and report pathways linking meal provision to attendance; the supplied abstracts report socioeconomic associations or pilot activities but do not establish such pathways. [https://openalex.org/W3036114656, https://openalex.org/W2493917292]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer part of the question by showing an association between free school meal registration and overall absences among Scottish secondary pupils. They do not provide evidence of the effect of providing meals on attendance, or evidence about mechanisms linking provision to attendance. The evidence therefore supports only a partial answer to the research question. [https://openalex.org/W3036114656, https://openalex.org/W2493917292]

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
