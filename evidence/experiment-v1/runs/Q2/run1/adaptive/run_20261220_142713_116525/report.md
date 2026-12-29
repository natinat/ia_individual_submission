# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

How do Free School Meals affect attendance in UK secondary schools?

## 2. Research Plan

- **subq1:** What is the effect of eligibility for or receipt of Free School Meals on attendance in UK secondary schools?
- **subq2:** Through what mechanisms, and under what conditions, do Free School Meals affect attendance in UK secondary schools?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 2 publication(s) — Meets minimum
- **subq2:** 3 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 10906 tokens; 4246 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1087 | 1032 | 209 | 0 | 2.03 | 0.0001 |
| planner_requery | yes | 1 | 1283 | 0 | 205 | 0 | 1.83 | 0.0002 |
| screening | yes | 3 | 4749 | 0 | 1273 | 0 | 9.39 | 0.0011 |
| assessment | yes | 1 | 3301 | 0 | 945 | 0 | 4.58 | 0.0008 |
| openalex | yes | 3 | n/a | n/a | n/a | n/a | 2.34 | n/a |

- Budgeted calls: 9, tokens: 13052.
- Estimated LLM cost: $0.0023. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8166 | 1296 | 0 | 0.1587 |
| planner_requery | 1 | 3349 | 1488 | 0 | 0.4443 |
| screening | 3 | 13118 | 6022 | 0 | 0.5716 |
| assessment | 1 | 10906 | 4246 | 0 | 0.3893 |
- Estimate check: actual tokens exceeded the estimate in 0 of 6 calls (largest actual/estimate 0.5716).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- The supplied abstracts do not establish whether eligibility for or receipt of Free School Meals affects attendance in UK secondary schools. The attendance study concerns universal provision in the first three grades of Scottish primary schools and reports no attendance improvement overall; its alternative exposure measure produced small effects the authors considered not economically meaningful. [https://openalex.org/W4403599547]
- In secondary-school studies, the reported findings concern feasibility, food insecurity, meal uptake, stigma, and implementation—not attendance effects. A Welsh case study links school food practices, dining environments, and peer norms to meal uptake, but does not connect these factors to attendance. [https://openalex.org/W4319722934, https://openalex.org/W2408706218, https://openalex.org/W4353070719]

### Evidence gaps

- No supplied abstract reports an attendance outcome for Free School Meal eligibility or receipt among UK secondary-school pupils. [https://openalex.org/W4319722934, https://openalex.org/W2408706218, https://openalex.org/W4353070719]
- The supplied secondary-school abstracts do not test whether mechanisms such as reduced food insecurity, stigma, or meal uptake affect attendance, or identify conditions under which any attendance effect occurs. [https://openalex.org/W4319722934, https://openalex.org/W2408706218, https://openalex.org/W4353070719]

### Evidence limitations

- The only supplied study measuring attendance evaluates universal provision among Scottish primary-school pupils, not targeted eligibility or receipt in secondary schools; its findings therefore do not directly answer the population and intervention question. [https://openalex.org/W4403599547]
- The secondary-school evidence is limited to small-scale pilots in two English schools and a case study of four schools in one Welsh local authority. These settings and designs constrain how broadly their findings about implementation, perceptions, and uptake can be applied. [https://openalex.org/W4319722934, https://openalex.org/W2408706218, https://openalex.org/W4353070719]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future evaluations of Free School Meals in UK secondary schools should measure attendance directly and distinguish eligibility, receipt, and universal provision, since the supplied secondary-school studies do not report attendance outcomes and the attendance study concerns primary pupils receiving universal provision. [https://openalex.org/W4403599547, https://openalex.org/W4319722934, https://openalex.org/W2408706218, https://openalex.org/W4353070719]
- Future secondary-school evaluations should test whether proposed pathways—such as food insecurity, stigma, and uptake—are associated with attendance, rather than treating perceived benefits or uptake determinants as evidence of attendance effects. [https://openalex.org/W4319722934, https://openalex.org/W2408706218, https://openalex.org/W4353070719]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer only a limited aspect of the question: a Scottish primary-school study reports no overall attendance improvement from universal free meals, with small alternative-measure effects judged not economically meaningful. They provide no evidence on attendance effects of eligibility or receipt in UK secondary schools, nor on attendance-related mechanisms or conditions. Evidence sufficiency is therefore partial. [https://openalex.org/W4403599547, https://openalex.org/W4319722934, https://openalex.org/W2408706218, https://openalex.org/W4353070719]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Does the provision of universal free school meals improve school attendance?** — Dániel Borbély, Markus Gehrsitz, Stuart G. McIntyre, Gennaro Rossi; 2024  
OpenAlex ID: https://openalex.org/W4403599547 | DOI: https://doi.org/10.1016/j.econedurev.2024.102597
- **A qualitative process evaluation of universal free school meal provision in two London secondary schools** — Patricia E. Jessiman, Victoria R. Carlisle, Katie Breheny, Rona M. Campbell, Russell Jago, Marcus Robinson, Steve Strong, Judi Kidger; 2023  
OpenAlex ID: https://openalex.org/W4319722934 | DOI: https://doi.org/10.1186/s12889-023-15082-3
- **Free school meals in secondary schools in Wales; a socio ecological examination of policy implementation and the take up of entitlement** — Samia Addis; 2016  
OpenAlex ID: https://openalex.org/W2408706218
- **A Mixed Methods, Quasi-Experimental Evaluation Exploring the Impact of a Secondary School Universal Free School Meals Intervention Pilot** — Victoria R. Carlisle, Patricia E. Jessiman, Katie Breheny, Rona M. Campbell, Russell Jago, Naomi Ehrich Leonard, Marcus Robinson, Steve Strong, Judi Kidger; 2023  
OpenAlex ID: https://openalex.org/W4353070719 | DOI: https://doi.org/10.3390/ijerph20065216

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 4 (verified 3, conflict found 0, unresolved 1)
- Claim support is not checked automatically.
- https://openalex.org/W4403599547: verified
- https://openalex.org/W4319722934: verified
- https://openalex.org/W2408706218: unresolved (no_doi)
- https://openalex.org/W4353070719: verified
