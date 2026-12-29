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
- **Final assessment budget:** estimated 12217 tokens; 5554 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1085 | 1082 | 182 | 0 | 1.58 | 0.0001 |
| screening | yes | 2 | 4149 | 0 | 976 | 0 | 5.32 | 0.0009 |
| assessment | yes | 1 | 4138 | 0 | 1416 | 0 | 7.94 | 0.0011 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.56 | n/a |

- Budgeted calls: 6, tokens: 11946.
- Estimated LLM cost: $0.0021. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8162 | 1267 | 0 | 0.1552 |
| screening | 2 | 9964 | 5125 | 0 | 0.587 |
| assessment | 1 | 12217 | 5554 | 0 | 0.4546 |
- Estimate check: actual tokens exceeded the estimate in 0 of 4 calls (largest actual/estimate 0.587).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Across hospital-nurse studies, work-related stressors and conditions were associated with burnout. Reported factors included doctor–nurse conflict, inadequate nursing personnel, frequent night duties, high nursing hierarchy, poor wages, role conflict and work overload; in a separate hospital sample, high demand and low control were also associated with burnout. These are reported associations or predictors, not evidence that the factors cause burnout. [https://openalex.org/W1996123498, https://openalex.org/W1970203148, https://openalex.org/W2887431845]
- Low social support was associated with burnout among nursing workers on both day and night shifts in one hospital study. That study also reported shift-specific associations involving sleep and financial-resource dissatisfaction and worker characteristics; the abstract does not establish causal effects. [https://openalex.org/W2887431845]
- A cross-sectional study of nurses from four hospitals found that broadly described staff issues were associated with burnout, but its abstract does not specify those issues. Workplace security risks were reported to affect job satisfaction and health, not explicitly burnout. [https://openalex.org/W1974303463]
- In a four-year prospective study of 118 hospital nurses, organizational stress positively predicted burnout, while affective-normative commitment was a negative predictor; personality traits were weak predictors overall. Some interactions between personality and organizational stress or work attitudes predicted particular burnout dimensions. [https://openalex.org/W1970203148]
- A survey-based structural equation model of nurses in two hospitals placed burnout dimensions as mediators between practice-environment dimensions and job outcomes and nurse-assessed care quality. This supports a modeled relationship between organizational conditions and burnout, but the abstract does not identify which specific practice-environment dimensions were associated with burnout and does not establish causation. [https://openalex.org/W2015861669]

### Evidence gaps

- The retrieved abstracts provide limited detail on which specific staff issues were associated with burnout in the four-hospital study, and the structural equation study does not name the practice-environment dimensions linked to burnout. This leaves the specific organizational conditions implicated by those studies unclear. [https://openalex.org/W1974303463, https://openalex.org/W2015861669]
- The supplied abstracts do not establish how hospital-level conditions differ from unit-level conditions in their relationship with nurse burnout. One study models practice-environment dimensions across units and hospitals but does not specify the dimensions associated with burnout; another examines unit-manager leadership but reports satisfaction and retention outcomes rather than burnout. [https://openalex.org/W2015861669, https://openalex.org/W1484571381]
- Individual factors are addressed unevenly: one hospital study reports worker characteristics associated with burnout, and another examines personality prospectively, but the abstracts do not provide a comprehensive account of individual factors across hospital-nurse populations. [https://openalex.org/W2887431845, https://openalex.org/W1970203148]

### Evidence limitations

- Several findings come from cross-sectional studies, which can identify associations but cannot establish temporal order or causal effects. The prospective study offers temporal evidence, but its sample comprised 118 hospital nurses and personality traits were weak predictors overall. [https://openalex.org/W1974303463, https://openalex.org/W1996123498, https://openalex.org/W2887431845, https://openalex.org/W1970203148]
- The findings come from particular settings and samples, including a Nigerian general hospital, a South African four-hospital sample, a philanthropic hospital, and a small prospective sample. Their applicability to other hospital contexts is uncertain from the abstracts alone. [https://openalex.org/W1996123498, https://openalex.org/W1974303463, https://openalex.org/W2887431845, https://openalex.org/W1970203148]
- The Australian ward-level leadership study examines job satisfaction and retention, not burnout, so its findings about leadership cannot be treated as direct evidence about burnout. [https://openalex.org/W1484571381]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future studies should report the specific practice-environment and staff conditions associated with each burnout dimension and distinguish hospital-level from unit-level conditions, addressing the limited detail in the supplied organizational studies. [https://openalex.org/W1974303463, https://openalex.org/W2015861669]
- Future research should use designs that can better establish temporal ordering and assess whether reported associations persist across different hospital settings, given the cross-sectional evidence and setting-specific samples in this retrieved set. [https://openalex.org/W1974303463, https://openalex.org/W1996123498, https://openalex.org/W2887431845]

### Evidence sufficiency

Evidence sufficiency (model assessment): Sufficient (the retrieved studies are enough for a qualified answer to the whole question).
- The supplied abstracts support a qualified answer to the research question as a whole: they identify individual and work-related factors associated with burnout and report relationships involving organizational stress, social support, staffing, work schedules, and practice environments. The evidence is mainly observational, and specific hospital- versus unit-level conditions are not consistently identified; these limitations qualify the answer but do not leave either essential aspect wholly without evidence. [https://openalex.org/W1996123498, https://openalex.org/W1970203148, https://openalex.org/W2887431845, https://openalex.org/W2015861669]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Work Related Stress, Burnout, Job Satisfaction and General Health of Nurses** — Natasha Khamisa, Brian F. Oldenburg, Karl Peltzer, Dragan Ilić; 2015  
OpenAlex ID: https://openalex.org/W1974303463 | DOI: https://doi.org/10.3390/ijerph120100652
- **Burnout among Nurses in a Nigerian General Hospital: Prevalence and Associated Factors** — Victor Olufolahan Lasebikan, Modupe Olusola Oyetunde; 2012  
OpenAlex ID: https://openalex.org/W1996123498 | DOI: https://doi.org/10.5402/2012/402157
- **Personality, organizational stress, and attitudes toward work as prospective predictors of professional burnout in hospital nurses** — Jasna Hudek‐Knežević, Barbara Kalebić Maglica, Nada Krapić; 2011  
OpenAlex ID: https://openalex.org/W1970203148 | DOI: https://doi.org/10.3325/cmj.2011.52.538
- **Burnout Syndrome and shift work among the nursing staff** — Viviane Vidotti, Renata Perfeito Ribeiro, Maria José Quina Galdino, Júlia Trevisan Martins; 2018  
OpenAlex ID: https://openalex.org/W2887431845 | DOI: https://doi.org/10.1590/1518-8345.2550.3022
- **Nursing unit managers, staff retention and the work environment** — Christine Margaret Duffield, Michael Anthony Roche, Nicole Blay, Helen Stasa; 2010  
OpenAlex ID: https://openalex.org/W1484571381 | DOI: https://doi.org/10.1111/j.1365-2702.2010.03478.x
- **Hospital nurse practice environment, burnout, job outcomes and quality of care: test of a structural equation model** — Peter Van Bogaert, Herman Meulemans, Sean Patrick Clarke, Karel M. Vermeyen, Paul Van de Heyning; 2009  
OpenAlex ID: https://openalex.org/W2015861669 | DOI: https://doi.org/10.1111/j.1365-2648.2009.05082.x

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 6 (verified 6, conflict found 0, unresolved 0)
- Claim support is not checked automatically.
- https://openalex.org/W1974303463: verified
- https://openalex.org/W1996123498: verified
- https://openalex.org/W1970203148: verified
- https://openalex.org/W2887431845: verified
- https://openalex.org/W1484571381: verified
- https://openalex.org/W2015861669: verified
