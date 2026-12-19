# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

What factors impact the sleeping habits of children aged 1-5 years?

## 2. Research Plan

- **subq1:** Which child-level factors, including developmental, health, and behavioral characteristics, impact the sleeping habits of children aged 1–5 years?
- **subq2:** Which family, caregiving, and environmental factors impact the sleeping habits of children aged 1–5 years?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 3 publication(s) — Meets minimum
- **subq2:** 4 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 13993 tokens; 6943 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1090 | 0 | 220 | 0 | 3.52 | 0.0002 |
| planner_requery | yes | 1 | 1301 | 0 | 219 | 0 | 1.91 | 0.0002 |
| screening | yes | 3 | 6863 | 0 | 1906 | 0 | 10.89 | 0.0016 |
| assessment | yes | 1 | 5403 | 0 | 1540 | 0 | 7.02 | 0.0013 |
| openalex | yes | 3 | n/a | n/a | n/a | n/a | 2.59 | n/a |

- Budgeted calls: 9, tokens: 18542.
- Estimated LLM cost: $0.0034. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8166 | 1310 | 0 | 0.1604 |
| planner_requery | 1 | 3358 | 1520 | 0 | 0.4527 |
| screening | 3 | 16052 | 8769 | 0 | 0.6606 |
| assessment | 1 | 13993 | 6943 | 0 | 0.4962 |
- Estimate check: actual tokens exceeded the estimate in 0 of 6 calls (largest actual/estimate 0.6606).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Child age and sex are associated with some sleep patterns in preschool samples: younger age predicted earlier, longer, and more regular naps and aspects of nighttime sleep in a survey of children aged 2–5; in a Turkish sample aged 4–6, older children had later weekend bedtimes and girls had higher daytime sleepiness and sleep-onset-delay scores. These are associations or model predictions, not evidence of causal effects. [https://openalex.org/W7204195799, https://openalex.org/W4322772441]
- Behavioral and emotional difficulties are associated with sleep disturbance in preschool children. A cross-sectional study of children aged 4–6 with ADHD found strong correlations between sleep-disturbance and behavioral-problem scores; a longitudinal cohort of children aged 3–4 at enrollment reported that incident sleep disturbance was associated with lower odds of resolved emotional and behavioral difficulties. The latter abstract is truncated, limiting interpretation of the full results. [https://openalex.org/W4396522136, https://openalex.org/W4389728809]
- Family and caregiving context is associated with children’s sleep: parental napping beliefs predicted aspects of daytime and nighttime sleep, and mandatory childcare nap policies predicted aspects of daytime sleep in children aged 2–5. Among 30-month-old toddlers, bedtime-routine inconsistency, poorer home sleep environments, and emotional-security induction correlated with sleep measures, particularly sleep timing and night-to-night variability. [https://openalex.org/W7204195799, https://openalex.org/W3118093016]
- Sleep-related practices and schedules were associated with sleep outcomes in other samples: among Armenian children aged 6–36 months, bedtime regularity and sleep-onset conditions were associated with Infant Sleep scores after adjustment, while reported bedtime was not significant in the final model; nighttime nursing after awakenings was associated with lower scores. In a small sample of Black families with children aged 3–8, later bedtime was associated with bedtime resistance, permissive parenting, and parent stress. These findings are observational and do not establish causation. [https://openalex.org/W7225693596, https://openalex.org/W7170917622]

### Evidence gaps

- The retrieved abstracts do not provide evidence covering the full requested age range: the youngest directly represented children are 6 months in one study, while several relevant samples begin at ages 2–4; evidence specifically about children aged 1 year and about ages 3–5 for some family practices is limited or absent in this sample. [https://openalex.org/W7204195799, https://openalex.org/W4322772441, https://openalex.org/W4396522136, https://openalex.org/W7225693596]
- The abstracts provide little direct evidence about the impact of specific child health or developmental characteristics beyond ADHD and emotional/behavioral difficulties, and do not establish how a broad range of health conditions relates to sleep habits in children aged 1–5. [https://openalex.org/W4396522136, https://openalex.org/W4389728809]
- The retrieved sample offers limited evidence on family, caregiving, and environmental factors across the full 1–5 age range; for example, the Black-family study includes children aged 6–8 and does not report results separately for the target ages. [https://openalex.org/W7170917622, https://openalex.org/W3118093016, https://openalex.org/W7225693596]

### Evidence limitations

- Most reported relationships are observational, cross-sectional, correlational, or model-based associations; they cannot establish that the identified child, family, or environmental factors cause changes in sleep habits. [https://openalex.org/W4396522136, https://openalex.org/W4322772441, https://openalex.org/W7204195799, https://openalex.org/W3118093016, https://openalex.org/W7170917622, https://openalex.org/W7225693596]
- Several samples are narrow in population or setting, including children with ADHD, Turkish preschoolers, toddlers in a longitudinal study, Armenian families recruited at one hospital, and a small sample of Black families with children spanning ages 3–8; generalization to all children aged 1–5 is therefore uncertain. [https://openalex.org/W4396522136, https://openalex.org/W4322772441, https://openalex.org/W3118093016, https://openalex.org/W7170917622, https://openalex.org/W7225693596]
- The abstract for the large Shanghai cohort is truncated, so its remaining results cannot be evaluated; the structural-equation study also reports that its model explained substantially less variance in nighttime than daytime sleep, indicating that relevant nighttime determinants were not captured by that model. [https://openalex.org/W4389728809, https://openalex.org/W7204195799]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future studies should report age-stratified findings across ages 1–5 and include children outside the narrow clinical or single-setting samples represented here, to clarify how applicable the observed associations are across the requested age range. [https://openalex.org/W4396522136, https://openalex.org/W4322772441, https://openalex.org/W7170917622, https://openalex.org/W7225693596]
- Future work could examine a broader range of child health and developmental characteristics and distinguish their associations with sleep from those of family and environmental factors, since the supplied abstracts chiefly address ADHD and emotional/behavioral difficulties on the child side. [https://openalex.org/W4396522136, https://openalex.org/W4389728809]
- Longitudinal or intervention designs could help assess whether the observed associations involving routines, sleep environments, parental beliefs, childcare nap policies, and sleep-onset practices reflect causal influences; current abstracts primarily report observational associations. [https://openalex.org/W7204195799, https://openalex.org/W3118093016, https://openalex.org/W7225693596, https://openalex.org/W7170917622]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts support a qualified answer that child age and sex, behavioral/emotional characteristics, parental beliefs and practices, childcare nap policies, bedtime routines, and sleep environment are associated with aspects of sleep. Evidence is partial because important aspects remain unaddressed in this sample: the full 1–5 age range is not represented consistently, and evidence on child health/developmental factors beyond ADHD and emotional/behavioral difficulties is limited. Most findings are associations rather than causal effects. [https://openalex.org/W4396522136, https://openalex.org/W4389728809, https://openalex.org/W4322772441, https://openalex.org/W7204195799, https://openalex.org/W3118093016, https://openalex.org/W7170917622, https://openalex.org/W7225693596]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Sleep Habits and Behavioral Problems in Preschool-aged Children with ADHD** — Prakasit Wannapaschaiyong, Amornrat Penphattarakul, Pat Rojmahamongkol, Sureelak Sutchritpongsa; 2024  
OpenAlex ID: https://openalex.org/W4396522136 | DOI: https://doi.org/10.33192/smj.v76i3.267462
- **Sleep Disturbances and Emotional and Behavioral Difficulties Among Preschool-Aged Children** — Yujiao Deng, Zichen Zhang, Yiding Gui, Wen Li, Tingyu Rong, Yanrui Jiang, Qi Zhu, Jin Hua Zhao, Yunting Zhang, Guanghai Wang, Fan Jiang; 2023  
OpenAlex ID: https://openalex.org/W4389728809 | DOI: https://doi.org/10.1001/jamanetworkopen.2023.47623
- **Sleep Habits of Turkish Preschool Children** — Kazım Alat; 2023  
OpenAlex ID: https://openalex.org/W4322772441 | DOI: https://doi.org/10.18662/rrem/15.1/701
- **Determinants of Daytime and Nighttime Sleep in Preschool‐Aged Children: A Structural Equation Modelling Approach** — Rachel Pétrin, Marie‐Hélène Pennestri, Geneviève Forest; 2026  
OpenAlex ID: https://openalex.org/W7204195799 | DOI: https://doi.org/10.1111/jsr.70442
- **The Family Context of Toddler Sleep: Routines, Sleep Environment, and Emotional Security Induction in the Hour before Bedtime** — Caroline P. Hoyniak, John E. Bates, Maureen E. McQuillan, Lauren Albert, Angela D. Staples, Victoria J. Molfese, Kathleen Moritz Rudasill, Kirby D. Deater-Deckard; 2020  
OpenAlex ID: https://openalex.org/W3118093016 | DOI: https://doi.org/10.1080/15402002.2020.1865356
- **Sleep health in black families: bedtime routines and sleep patterns among young children** — Alicia Chung, Monica Stanton-Koko, Willa Johnson, Azizi A Seixas, Debbie P. Chung, Iheoma U. Iruka, Laurie Miller Brotman, Keng‐Yen Huang, Girardin A Jean‐Louis; 2026  
OpenAlex ID: https://openalex.org/W7170917622 | DOI: https://doi.org/10.3389/frsle.2026.1876293
- **Beyond bedtime routines: sleep-schedule organization, sleep-onset conditions, and nighttime parental practices associated with early-childhood sleep quality in Armenia** — Emma Arzieva, Գայանե Շավերդյան; 2026  
OpenAlex ID: https://openalex.org/W7225693596 | DOI: https://doi.org/10.3389/frsle.2026.1969541

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 7 (verified 6, conflict found 0, unresolved 1)
- Claim support is not checked automatically.
- https://openalex.org/W4396522136: unresolved (ambiguous_field)
- https://openalex.org/W4389728809: verified
- https://openalex.org/W4322772441: verified
- https://openalex.org/W7204195799: verified
- https://openalex.org/W3118093016: verified
- https://openalex.org/W7170917622: verified
- https://openalex.org/W7225693596: verified; note: author_list_differs
