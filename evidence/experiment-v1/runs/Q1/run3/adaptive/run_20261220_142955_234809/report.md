# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

What factors are associated with burnout among hospital nurses?

## 2. Research Plan

- **subq1:** What individual and work-related factors are associated with burnout among nurses working in hospitals?
- **subq2:** How do hospital and unit-level organizational conditions relate to burnout among nurses working in hospitals?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 3 publication(s) — Meets minimum
- **subq2:** 3 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 12336 tokens; 5903 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1085 | 1082 | 185 | 0 | 1.52 | 0.0001 |
| screening | yes | 2 | 4111 | 0 | 1098 | 0 | 5.76 | 0.0010 |
| assessment | yes | 1 | 4222 | 0 | 1681 | 0 | 6.11 | 0.0013 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.76 | n/a |

- Budgeted calls: 6, tokens: 12382.
- Estimated LLM cost: $0.0023. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8162 | 1270 | 0 | 0.1556 |
| screening | 2 | 9830 | 5209 | 0 | 0.6235 |
| assessment | 1 | 12336 | 5903 | 0 | 0.4785 |
- Estimate check: actual tokens exceeded the estimate in 0 of 4 calls (largest actual/estimate 0.6235).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Among hospital nurses, cross-sectional studies associate burnout with psychosocial strain and work stressors. Reported correlates include role overload, job conflicts, role boundary, professional uncertainty, and role ambiguity; higher overall psychosocial strain was also associated with greater likelihood of burnout. These are associations, not evidence that the factors cause burnout. [https://openalex.org/W2582961814, https://openalex.org/W1512523506]
- Hospital studies also report associations between burnout dimensions and work organization or relationships: doctor/nurse conflict, inadequate nursing personnel, frequent night duties, high nursing hierarchy, and poor wages were identified as predictors for particular burnout dimensions in a Nigerian general hospital. In Australian public hospitals, supervisor support was associated with depersonalisation and personal accomplishment, while work support did not buffer the stress–burnout relationship. [https://openalex.org/W1996123498, https://openalex.org/W1512523506]
- Individual characteristics are associated with some burnout dimensions in the supplied hospital studies. In a Beijing teaching hospital, age, experience, and professional title were positively related to emotional exhaustion and personal accomplishment; older, married nurses with more personal responsibilities and in more senior positions experienced higher emotional exhaustion. These findings do not establish causal effects. [https://openalex.org/W2012516971]
- Across 34 Chilean public hospitals, a better work environment was associated with lower burnout, whereas the study established no association for staffing or skill mix. This differs from the Nigerian hospital findings, where inadequate nursing personnel was a predictor for emotional exhaustion; the studies assess different settings and burnout outcomes, so the findings are not directly equivalent. [https://openalex.org/W3196059177, https://openalex.org/W1996123498]
- A study of nurses in Puno, Peru associated counterproductive behavior with higher burnout and task and context performance with lower burnout. The abstract does not establish that these nurses worked in hospitals, so this finding has limited direct applicability to the hospital-nurse question. [https://openalex.org/W4297257596]

### Evidence gaps

- The supplied abstracts provide little direct evidence about unit-level organizational conditions and their relationship with burnout. The Australian and Chilean studies report hospital-level or broader work conditions, while the Beijing abstract describes coworker and manager relationships as possible contributors without reporting specific measured associations. [https://openalex.org/W1512523506, https://openalex.org/W3196059177, https://openalex.org/W2012516971]
- The Peruvian study examines performance factors but does not establish a hospital setting; therefore, its findings do not directly answer whether those factors are associated with burnout among hospital nurses. [https://openalex.org/W4297257596]

### Evidence limitations

- The studies reporting associations use cross-sectional designs, which do not establish temporal order or causation. The Swedish study included 97 nurses, and the Beijing study had a 51% response rate (128 of 249 selected nurses), limiting confidence and generalisability. [https://openalex.org/W2582961814, https://openalex.org/W2012516971, https://openalex.org/W1512523506, https://openalex.org/W3196059177, https://openalex.org/W4297257596]
- Burnout was measured or reported by different dimensions and instruments across studies, including emotional exhaustion, depersonalisation, reduced personal accomplishment, and overall burnout. Consequently, findings about particular dimensions should not be treated as interchangeable estimates of a single outcome. [https://openalex.org/W1996123498, https://openalex.org/W2012516971, https://openalex.org/W1512523506, https://openalex.org/W3196059177, https://openalex.org/W2582961814]
- The evidence comes from specific countries and settings, including public hospitals, a teaching hospital, and a general hospital; the Peruvian sample's hospital status is not stated. These samples may not represent hospital nurses in other contexts. [https://openalex.org/W4297257596, https://openalex.org/W1996123498, https://openalex.org/W2012516971, https://openalex.org/W1512523506, https://openalex.org/W3196059177, https://openalex.org/W2582961814]

### Contradictions

- Staffing findings differ across the supplied abstracts: inadequate nursing personnel predicted emotional exhaustion in the Nigerian general hospital, while the Chilean study established no association between staffing and burnout. Differences in setting, measurement, and burnout outcome may contribute; the abstracts do not resolve the discrepancy. [https://openalex.org/W1996123498, https://openalex.org/W3196059177]

### Future research recommendations

- Future studies could directly measure unit-level organizational conditions and relate them to clearly specified burnout dimensions, addressing the limited unit-level evidence in the supplied hospital studies. [https://openalex.org/W1512523506, https://openalex.org/W3196059177, https://openalex.org/W2012516971]
- Future research could use designs that establish temporal ordering and consistent burnout measures, given that the supplied association studies are cross-sectional and use differing burnout dimensions and instruments. [https://openalex.org/W2582961814, https://openalex.org/W1996123498, https://openalex.org/W2012516971, https://openalex.org/W1512523506, https://openalex.org/W3196059177]
- Further work could clarify the differing staffing findings by examining staffing measures and burnout outcomes across hospital settings, since the Nigerian and Chilean abstracts report different results. [https://openalex.org/W1996123498, https://openalex.org/W3196059177]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer aspects of the question about individual and work-related correlates and broader hospital work conditions, including psychosocial strain, role stressors, work environment, staffing, and support. They do not provide adequate direct evidence on unit-level organizational conditions, an essential aspect of the question. The evidence therefore supports only a partial answer, and the reported associations do not establish causation. [https://openalex.org/W2582961814, https://openalex.org/W1512523506, https://openalex.org/W3196059177, https://openalex.org/W1996123498, https://openalex.org/W2012516971]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Work-Related Factors Associated With Burnout Among Peruvian Nurses** — Caleb Sucapuca, Wilter C. Morales-García, Jacksaint Saintila; 2022  
OpenAlex ID: https://openalex.org/W4297257596 | DOI: https://doi.org/10.1177/21501319221127085
- **The Association of Psychosocial Factors with Burnout among Swedish Hospital Nurses** — Jessica Naeser; 2017  
OpenAlex ID: https://openalex.org/W2582961814
- **Burnout among Nurses in a Nigerian General Hospital: Prevalence and Associated Factors** — Victor Olufolahan Lasebikan, Modupe Olusola Oyetunde; 2012  
OpenAlex ID: https://openalex.org/W1996123498 | DOI: https://doi.org/10.5402/2012/402157
- **Burnout among hospital nurses in China** — Frances Fengzhi Lin, Winsome St John, Carol A. McVeigh; 2008  
OpenAlex ID: https://openalex.org/W2012516971 | DOI: https://doi.org/10.1111/j.1365-2834.2008.00914.x
- **Determinants of burnout among public hospital nurses** — Rebecca Spooner‐Lane, Wendy Patton; 2007  
OpenAlex ID: https://openalex.org/W1512523506 | DOI: https://doi.org/10.37464/2007.251.1859
- **Environment, workload, and nurse burnout in public hospitals in Chile** — Marta Simonetti, Ana María Vásquez Aqueveque, Alejandra Galiano; 2021  
OpenAlex ID: https://openalex.org/W3196059177 | DOI: https://doi.org/10.1590/1980-220x-reeusp-2020-0521

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 6 (verified 4, conflict found 0, unresolved 2)
- Claim support is not checked automatically.
- https://openalex.org/W4297257596: verified
- https://openalex.org/W2582961814: unresolved (no_doi)
- https://openalex.org/W1996123498: verified
- https://openalex.org/W2012516971: unresolved (ambiguous_field)
- https://openalex.org/W1512523506: verified
- https://openalex.org/W3196059177: verified
