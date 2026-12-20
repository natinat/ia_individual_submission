# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 2. Research Plan

- **subq1:** How did uptake of routine vaccinations in the UK change during the COVID-19 pandemic compared with pre-pandemic levels, and how did those changes vary across age groups?
- **subq2:** What pandemic-related factors contributed to changes in uptake of routine vaccinations across age groups in the UK?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 2 publication(s) — Meets minimum
- **subq2:** 3 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 11723 tokens; 5272 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1094 | 1091 | 305 | 0 | 2.62 | 0.0002 |
| screening | yes | 2 | 4403 | 0 | 1265 | 0 | 7.04 | 0.0011 |
| assessment | yes | 1 | 3928 | 0 | 1344 | 0 | 5.94 | 0.0011 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.62 | n/a |

- Budgeted calls: 6, tokens: 12339.
- Estimated LLM cost: $0.0023. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8195 | 1399 | 0 | 0.1707 |
| screening | 2 | 10168 | 5668 | 0 | 0.6363 |
| assessment | 1 | 11723 | 5272 | 0 | 0.4497 |
- Estimate check: actual tokens exceeded the estimate in 0 of 4 calls (largest actual/estimate 0.6363).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- The retrieved abstracts do not establish how routine vaccination uptake changed in the UK across age groups. International and non-UK evidence indicates pandemic-period disruption in routine childhood immunisation, but it cannot be treated as a UK estimate or as evidence covering all ages. [https://openalex.org/W4283589330, https://openalex.org/W3215262323, https://openalex.org/W7221172343]
- For childhood vaccination, the international systematic review reports moderate evidence of inequity in coverage reductions during lockdowns and moderately strong evidence that inequity increased relative to pre-pandemic months; two studies found greater inequity among children under one year. These findings concern inequity, not a UK-wide comparison of uptake across age groups. [https://openalex.org/W4283589330]
- A review of low- and middle-income countries identifies parental fear of COVID-19 and avoidance of health services as common reported reasons for missed childhood immunisations, with transport barriers also reported. A separate chapter describes movement restrictions, clinic suspension or inaccessibility, and fear as possible barriers. These sources suggest potential mechanisms but do not establish their contribution to uptake in the UK or across age groups. [https://openalex.org/W4317893067, https://openalex.org/W4298414277]
- A nationwide Netherlands study found lower first-dose childhood DTaP-IPV uptake during and after the pandemic than before it. The authors caution that the post-pandemic decline may reflect lingering pandemic effects and/or new factors; this is not evidence of the UK pattern or of specific causes. [https://openalex.org/W7221172343]

### Evidence gaps

- The retrieved abstracts provide no UK-specific estimates comparing routine vaccination uptake during the pandemic with pre-pandemic levels, and no UK comparison of changes across age groups. [https://openalex.org/W4283589330, https://openalex.org/W3215262323, https://openalex.org/W4317893067, https://openalex.org/W4298414277, https://openalex.org/W7221172343]
- The retrieved sample does not establish which pandemic-related factors contributed to changes in routine vaccination uptake in the UK, or how such factors varied across age groups. The factors reported come from LMIC childhood studies or are presented as possible barriers in a chapter, rather than as UK-specific measured contributions. [https://openalex.org/W4317893067, https://openalex.org/W4298414277]

### Evidence limitations

- The evidence on uptake and disruption is geographically indirect for the UK: the reviews describe global or LMIC evidence, and the cohort study is from the Netherlands. Their findings should not be assumed to represent UK services or populations. [https://openalex.org/W3215262323, https://openalex.org/W4317893067, https://openalex.org/W7221172343]
- Most directly relevant evidence concerns childhood vaccination; the Netherlands study is limited to first-dose DTaP-IPV by six months, and the inequity review reports only limited age-specific findings. The sample therefore does not support broad conclusions across age groups or routine vaccine types. [https://openalex.org/W4283589330, https://openalex.org/W7221172343]
- Reported barriers in the LMIC review and chapter do not demonstrate causal effects on uptake in the UK. The Netherlands study reports associations and explicitly leaves open whether post-pandemic changes reflect lingering pandemic effects or other factors. [https://openalex.org/W4317893067, https://openalex.org/W4298414277, https://openalex.org/W7221172343]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future work addressing this question should report UK routine-vaccination uptake against pre-pandemic levels by age group, since the retrieved evidence is international or non-UK and largely limited to childhood vaccination. [https://openalex.org/W4283589330, https://openalex.org/W3215262323, https://openalex.org/W7221172343]
- Future UK-focused studies should assess and distinguish the contribution of proposed barriers—such as fear, access restrictions, clinic availability, and transport—to uptake, and examine whether contributions differ by age; the retrieved sources identify these factors outside the UK or as possible mechanisms without establishing UK effects. [https://openalex.org/W4317893067, https://openalex.org/W4298414277, https://openalex.org/W7221172343]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts support an answer to some aspects: they describe childhood immunisation disruption and inequity in international evidence, possible barriers reported outside the UK, and lower childhood uptake in a Netherlands study. They provide no evidence for the essential UK-specific change in uptake across age groups, nor for UK-specific contributing factors or their variation by age. Evidence sufficiency is therefore partial for this research question. [https://openalex.org/W4283589330, https://openalex.org/W3215262323, https://openalex.org/W4317893067, https://openalex.org/W4298414277, https://openalex.org/W7221172343]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **The Impact of COVID-19 Pandemic on Inequity in Routine Childhood Vaccination Coverage: A Systematic Review** — Nick J Spencer, Wolfgang A. Markham, Samantha Ann Johnson, Emmanuelle Arpin, Rita Nathawad, Geir Gunnlaugsson, Nusrat Homaira, María Lucía Mesa Rubio, Catalina Jaime Trujillo; 2022  
OpenAlex ID: https://openalex.org/W4283589330 | DOI: https://doi.org/10.3390/vaccines10071013
- **Impact of COVID-19 pandemic on routine immunization** — Martin O. C. Ota, Selim Badur, Luis Romano-Mazzotti, Leonard R. Friedland; 2021  
OpenAlex ID: https://openalex.org/W3215262323 | DOI: https://doi.org/10.1080/07853890.2021.2009128
- **Reasons for reductions in routine childhood immunisation uptake during the COVID-19 pandemic in low- and middle-income countries: A systematic review** — Alexandra Cardoso Pinto, Sameed Shariq, Lasith Ranasinghe, Shyam Sundar Budhathoki, Helen Skirrow, Elizabeth A. Whittaker, James A. Seddon; 2023  
OpenAlex ID: https://openalex.org/W4317893067 | DOI: https://doi.org/10.1371/journal.pgph.0001415
- **Hesitancy for COVID-19 Vaccines and Its Implications for Routine Immunisation** — Mohan Kumar M, V. L. Surya; 2023  
OpenAlex ID: https://openalex.org/W4298414277 | DOI: https://doi.org/10.5772/intechopen.106362
- **Assessing the impact of the COVID-19 pandemic on routine childhood vaccination uptake, the Netherlands, 2016 to 2025** — Joyce Pijpers, Manon R. Haverkate, Ruben I. van Gaalen, Susan Hahné, Hester de Melker, Susan van den Hof; 2026  
OpenAlex ID: https://openalex.org/W7221172343 | DOI: https://doi.org/10.2807/1560-7917.es.2026.31.40.2600159

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 5 (verified 4, conflict found 1, unresolved 0)
- Claim support is not checked automatically.
- https://openalex.org/W4283589330: verified
- https://openalex.org/W3215262323: verified
- https://openalex.org/W4317893067: verified
- https://openalex.org/W4298414277: conflict_found
- https://openalex.org/W7221172343: verified
