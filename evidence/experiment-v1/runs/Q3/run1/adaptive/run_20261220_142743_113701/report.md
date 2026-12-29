# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 2. Research Plan

- **subq1:** How did uptake of routine vaccinations change during the COVID-19 pandemic across age groups in the UK?
- **subq2:** How did changes in uptake of routine vaccinations during the COVID-19 pandemic vary across age groups and routine vaccine types in the UK, and what pandemic-related factors were associated with those changes?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 2 publication(s) — Meets minimum
- **subq2:** 3 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 11484 tokens; 4726 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1094 | 1032 | 313 | 0 | 2.13 | 0.0002 |
| planner_requery | yes | 1 | 1311 | 1056 | 235 | 0 | 1.92 | 0.0002 |
| screening | yes | 3 | 6447 | 0 | 1666 | 0 | 9.15 | 0.0015 |
| assessment | yes | 1 | 3657 | 0 | 1069 | 0 | 4.65 | 0.0009 |
| openalex | yes | 3 | n/a | n/a | n/a | n/a | 3.04 | n/a |

- Budgeted calls: 9, tokens: 15792.
- Estimated LLM cost: $0.0027. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8195 | 1407 | 0 | 0.1717 |
| planner_requery | 1 | 3386 | 1546 | 0 | 0.4566 |
| screening | 3 | 15273 | 8113 | 0 | 0.6326 |
| assessment | 1 | 11484 | 4726 | 0 | 0.4115 |
- Estimate check: actual tokens exceeded the estimate in 0 of 6 calls (largest actual/estimate 0.6326).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- In Scotland, uptake within four weeks of eligibility was higher during the first UK lockdown than in 2019 for all five infant and preschool vaccines studied. The supplied abstract is truncated, so it does not establish the complete results for England or later pandemic phases. [https://openalex.org/W4220901600]
- Among UK adults aged 65 and older in one longitudinal sample, self-reported influenza vaccination increased from 83.6% in 2020 to 91.6% in 2021. This is evidence about older adults and influenza, not a comparison across all age groups or routine vaccine types. [https://openalex.org/W4200012610]
- A global review reports widespread disruption to routine childhood immunisation, especially early in the pandemic, followed by recovery in rates, but it does not establish UK-specific patterns. [https://openalex.org/W3215262323]

### Evidence gaps

- The supplied abstracts do not provide a UK-wide comparison of routine vaccination uptake across age groups: the UK-specific studies cover infant/preschool vaccinations or adults aged 65 and older, while the global review does not report UK-specific results. [https://openalex.org/W3215262323, https://openalex.org/W4200012610, https://openalex.org/W4220901600]
- The abstracts do not establish how pandemic-related factors were associated with uptake changes in the UK. The childhood study compares pandemic phases but its supplied results do not identify associated factors; the older-adult study reports changing attitudes alongside uptake but does not establish that those attitude changes caused the uptake increase. [https://openalex.org/W4200012610, https://openalex.org/W4220901600]
- The supplied UK evidence does not give a complete comparison of changes by routine vaccine type across age groups or across the pandemic period; the childhood study's abstract is truncated, and the older-adult study reports influenza uptake only. [https://openalex.org/W4200012610, https://openalex.org/W4220901600]

### Evidence limitations

- The older-adult study followed 372 participants aged 65 and older and used self-reported uptake, limiting its representation of other ages and the certainty of the reported uptake measure. [https://openalex.org/W4200012610]
- The childhood study is observational and its supplied abstract is truncated; its reported higher uptake in Scotland during lockdown is a comparison, not evidence that lockdown or another pandemic factor caused the change. [https://openalex.org/W4220901600]
- The global review concerns multiple countries and focuses on childhood immunisation, so its reported disruption and recovery cannot be treated as a UK-specific or across-age finding. [https://openalex.org/W3215262323]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future work should report comparable UK uptake trends across age groups, routine vaccine types, and pandemic phases, addressing the age and vaccine coverage limits of the supplied UK studies. [https://openalex.org/W4200012610, https://openalex.org/W4220901600]
- Future analyses should assess pandemic-related factors alongside uptake and distinguish observed associations from causal effects, since the supplied UK abstracts do not establish which factors account for the reported changes. [https://openalex.org/W4200012610, https://openalex.org/W4220901600]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer some aspects of the question: they report higher uptake for five childhood vaccines in Scotland during the first lockdown and increased self-reported influenza uptake among older UK adults. They do not provide evidence for a UK-wide comparison across age groups, a complete comparison across routine vaccine types and pandemic phases, or which pandemic-related factors were associated with uptake changes. Therefore, the evidence supports an answer to some aspects but leaves important aspects without evidence in this sample. [https://openalex.org/W4200012610, https://openalex.org/W4220901600]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Impact of COVID-19 pandemic on routine immunization** — Martin O. C. Ota, Selim Badur, Luis Romano-Mazzotti, Leonard R. Friedland; 2021  
OpenAlex ID: https://openalex.org/W3215262323 | DOI: https://doi.org/10.1080/07853890.2021.2009128
- **Changes in attitudes to vaccination as a result of the COVID-19 pandemic: A longitudinal study of older adults in the UK** — Allyson J. Gallant, Louise A. Brown, Susan A. Rasmussen, Nicola Ann Cogan, David Young, Lynn Williams; 2021  
OpenAlex ID: https://openalex.org/W4200012610 | DOI: https://doi.org/10.1371/journal.pone.0261844
- **Uptake of infant and preschool immunisations in Scotland and England during the COVID-19 pandemic: An observational study of routinely collected data** — Fiona McQuaid, Rachel H. Mulholland, Yuma Sangpang, Utkarsh Agrawal, Helen E Bedford, J. Claire Cameron, Cheryl Gibbons, Partho Roy, Aziz Sheikh, Ting Shi, Colin R Simpson, Judith Tait, Elise Tessier, Steve Turner, Jaime Villacampa, Joanne M. White, Rachael Wood; 2022  
OpenAlex ID: https://openalex.org/W4220901600 | DOI: https://doi.org/10.1371/journal.pmed.1003916

### Bibliography

Screened-relevant publications that no statement cites.

- **The prolonged impact of the COVID-19 pandemic on routine childhood vaccinations in Armenia: a time-series analysis** — Anya Agopian, Tamara Sedrakyan, Diana Muradyan, Gayane Sahakyan; 2025  
OpenAlex ID: https://openalex.org/W4416210607 | DOI: https://doi.org/10.1186/s12889-025-24912-5

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 4 (verified 4, conflict found 0, unresolved 0)
- Claim support is not checked automatically.
- https://openalex.org/W3215262323: verified
- https://openalex.org/W4200012610: verified; note: author_list_differs
- https://openalex.org/W4220901600: verified; note: author_list_differs
- https://openalex.org/W4416210607: verified
