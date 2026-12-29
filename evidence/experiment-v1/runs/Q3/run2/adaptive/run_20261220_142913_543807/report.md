# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 2. Research Plan

- **subq1:** How did uptake of routine vaccinations change during the COVID-19 pandemic across age groups in the UK?
- **subq2:** How did changes in uptake of routine vaccinations during the COVID-19 pandemic vary across age groups and over time in the UK, including any recovery or persistent disruption?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 3 publication(s) — Meets minimum
- **subq2:** 2 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 11586 tokens; 4752 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1094 | 1091 | 278 | 0 | 2.16 | 0.0002 |
| screening | yes | 2 | 4133 | 0 | 1151 | 0 | 5.89 | 0.0010 |
| assessment | yes | 1 | 3828 | 0 | 924 | 0 | 4.55 | 0.0008 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.84 | n/a |

- Budgeted calls: 6, tokens: 11408.
- Estimated LLM cost: $0.0020. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8195 | 1372 | 0 | 0.1674 |
| screening | 2 | 9784 | 5284 | 0 | 0.6154 |
| assessment | 1 | 11586 | 4752 | 0 | 0.4102 |
- Estimate check: actual tokens exceeded the estimate in 0 of 4 calls (largest actual/estimate 0.6154).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- The UK-specific study of routinely collected data reports that, in Scotland, uptake within four weeks of eligibility was higher during the first 2020 lockdown than in 2019 for all five infant and preschool vaccines assessed. The supplied abstract does not provide the complete England results. [https://openalex.org/W4220901600]
- For routine immunisation globally, the supplied reviews and modelling study describe disruption during the pandemic, with the global analysis finding peak disruption in 2021 and tentative recovery in 2022. These findings do not establish the pattern in the UK. [https://openalex.org/W3215262323, https://openalex.org/W4366463935, https://openalex.org/W4386484735]
- A global systematic review reports that most countries experienced a 1%–10% decrease in measles vaccination coverage, with substantial variation by region. This concerns measles coverage internationally and cannot establish changes in UK routine vaccination uptake across age groups. [https://openalex.org/W4412618959]

### Evidence gaps

- Within this sample, evidence does not establish how routine vaccination uptake changed across UK age groups beyond infant and preschool vaccinations; the UK-specific study is limited to those ages, while the other abstracts report global findings. [https://openalex.org/W4220901600, https://openalex.org/W3215262323, https://openalex.org/W4366463935, https://openalex.org/W4386484735, https://openalex.org/W4412618959]
- The supplied UK-specific abstract does not establish uptake trends across later pandemic phases or whether disruption persisted or recovered in the UK; it covers the first lockdown and is truncated before the full results. [https://openalex.org/W4220901600]

### Evidence limitations

- The UK-specific finding is observational and compares routinely collected uptake data across periods, so it describes changes over time but does not establish that the pandemic or lockdown caused them. Its reported higher uptake is specific to Scotland, five infant and preschool vaccines, and the first lockdown comparison. [https://openalex.org/W4220901600]
- The global reviews and modelling study provide context on international immunisation disruption and recovery, but their abstracts do not report UK-specific estimates or comparisons across UK age groups. [https://openalex.org/W3215262323, https://openalex.org/W4366463935, https://openalex.org/W4386484735, https://openalex.org/W4412618959]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future work addressing this question should report UK uptake by age group and routine vaccine, and follow trends across pandemic phases to assess recovery or persistent disruption; the supplied UK study is limited to infant and preschool vaccinations and the first lockdown period. [https://openalex.org/W4220901600]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer part of the question: one UK study reports higher first-lockdown uptake in Scotland for the infant and preschool vaccines it assessed, and global publications describe broader disruption and tentative recovery. They do not establish changes across UK age groups as a whole or UK trends over later pandemic phases, including recovery or persistent disruption. The evidence therefore supports only a partial answer. [https://openalex.org/W4220901600, https://openalex.org/W3215262323, https://openalex.org/W4366463935, https://openalex.org/W4386484735]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Impact of COVID-19 pandemic on routine immunization** — Martin O. C. Ota, Selim Badur, Luis Romano-Mazzotti, Leonard R. Friedland; 2021  
OpenAlex ID: https://openalex.org/W3215262323 | DOI: https://doi.org/10.1080/07853890.2021.2009128
- **The influence of the COVID-19 pandemic on measles vaccination coverage** — Gustavo de Almeida Santos, Expedito José de Albuquerque Luna; 2025  
OpenAlex ID: https://openalex.org/W4412618959 | DOI: https://doi.org/10.1590/0102-311xen183924
- **Impact of the COVID-19 pandemic on routine vaccine landscape: A global perspective** — Soumya Basu, Gayathri Ashok, Reetika Debroy, Sudha Ramaiah, Paul G. Livingstone, Anand Anbarasu; 2023  
OpenAlex ID: https://openalex.org/W4366463935 | DOI: https://doi.org/10.1080/21645515.2023.2199656
- **Analysis of global routine immunisation coverage shows disruption and stagnation during the first two-years of the COVID-19 pandemic with tentative recovery in 2022** — Beth Evans, Olivia Keiser, Laurent Kaiser, Thibaut Jombart; 2023  
OpenAlex ID: https://openalex.org/W4386484735 | DOI: https://doi.org/10.1016/j.jvacx.2023.100383
- **Uptake of infant and preschool immunisations in Scotland and England during the COVID-19 pandemic: An observational study of routinely collected data** — Fiona McQuaid, Rachel H. Mulholland, Yuma Sangpang, Utkarsh Agrawal, Helen E Bedford, J. Claire Cameron, Cheryl Gibbons, Partho Roy, Aziz Sheikh, Ting Shi, Colin R Simpson, Judith Tait, Elise Tessier, Steve Turner, Jaime Villacampa, Joanne M. White, Rachael Wood; 2022  
OpenAlex ID: https://openalex.org/W4220901600 | DOI: https://doi.org/10.1371/journal.pmed.1003916

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 5 (verified 5, conflict found 0, unresolved 0)
- Claim support is not checked automatically.
- https://openalex.org/W3215262323: verified
- https://openalex.org/W4412618959: verified
- https://openalex.org/W4366463935: verified
- https://openalex.org/W4386484735: verified
- https://openalex.org/W4220901600: verified; note: author_list_differs
