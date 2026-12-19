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
- **Final assessment budget:** estimated 13612 tokens; 6549 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1090 | 0 | 225 | 0 | 3.01 | 0.0002 |
| planner_requery | yes | 1 | 1301 | 0 | 206 | 0 | 1.68 | 0.0002 |
| screening | yes | 3 | 6586 | 0 | 1699 | 0 | 11.42 | 0.0015 |
| assessment | yes | 1 | 5005 | 0 | 1544 | 0 | 6.95 | 0.0013 |
| openalex | yes | 3 | n/a | n/a | n/a | n/a | 2.97 | n/a |

- Budgeted calls: 9, tokens: 17656.
- Estimated LLM cost: $0.0032. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8166 | 1315 | 0 | 0.161 |
| planner_requery | 1 | 3358 | 1507 | 0 | 0.4488 |
| screening | 3 | 15851 | 8285 | 0 | 0.6472 |
| assessment | 1 | 13612 | 6549 | 0 | 0.4811 |
- Estimate check: actual tokens exceeded the estimate in 0 of 6 calls (largest actual/estimate 0.6472).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- In a survey of children aged 2–5, younger age and male sex predicted more daytime sleep, while younger age also predicted earlier, longer, and less problematic nighttime sleep. These are modelled associations, not evidence that these characteristics cause sleep patterns. [https://openalex.org/W7204195799]
- Sleep disturbances and emotional or behavioral difficulties are associated in preschool children: a cohort of children aged 3–4 at enrollment found incident sleep disturbances associated with lower odds of resolved emotional and behavioral difficulties. In a separate cross-sectional sample of children aged 4–6 with ADHD, sleep disturbance scores were strongly correlated with behavioral-problem scores; the latter study cannot establish direction of effect. [https://openalex.org/W4389728809, https://openalex.org/W4396522136]
- Parental beliefs about napping were associated with daytime and nighttime sleep patterns, and mandatory childcare nap policies predicted more daytime sleep in children aged 2–5. The abstract reports prediction in a structural equation model, not causal effects. [https://openalex.org/W7204195799]
- Bedtime routines and sleep-hygiene practices were associated with sleep outcomes. In a global sample of children aged 0–5, more consistent routines were associated with earlier bedtimes, shorter sleep-onset latency, fewer night wakings, and longer sleep duration. Among British 3-year-olds, regular bedtimes, reading at bedtime, and falling asleep in bed were associated with longer nighttime sleep, but not longer 24-hour sleep. [https://openalex.org/W2000642163, https://openalex.org/W2143141903]
- Family and social context may shape sleep practices: Brazilian immigrant mothers described work schedules, extended-family living, multi-family housing, and neighborhood noise as influences on bedtime routines. This qualitative evidence concerns reported influences on routines, rather than measured causal effects on sleep outcomes. [https://openalex.org/W2890073106]
- In Turkish children aged 4–6, weekday sleep timing differed by preschool attendance, and older children had later weekend bedtimes. Girls had higher daytime sleepiness and sleep-onset-delay scores, while no gender differences were reported for bedtime, wake-up time, or sleep duration. [https://openalex.org/W4322772441]

### Evidence gaps

- The retrieved abstracts provide little direct evidence for children aged 1 year: the broad routine study includes ages 0–5 but does not report age-specific findings, while the other studies begin at age 2 or older. Thus, factors affecting sleep specifically at age 1 are not established in this sample. [https://openalex.org/W2000642163, https://openalex.org/W7204195799, https://openalex.org/W4322772441, https://openalex.org/W2143141903]
- The abstracts address selected developmental, behavioral, caregiving, and environmental factors, but do not provide a comprehensive account of health-related factors affecting sleep across ages 1–5. The ADHD study is restricted to children aged 4–6 with ADHD, and the cohort abstract is truncated. [https://openalex.org/W4396522136, https://openalex.org/W4389728809]

### Evidence limitations

- Much of the evidence is observational and relies on parent-reported sleep measures; associations and modelled predictors therefore do not establish causal effects. The qualitative study reports mothers’ accounts rather than measured effects on sleep. [https://openalex.org/W7204195799, https://openalex.org/W2000642163, https://openalex.org/W2143141903, https://openalex.org/W2890073106]
- Several samples cover only part of the target age range or a specific population: the Turkish and ADHD studies include ages 4–6, the British study concerns 3-year-olds, and the qualitative study concerns Brazilian immigrant families in the United States. Generalization across all children aged 1–5 is consequently limited. [https://openalex.org/W4322772441, https://openalex.org/W4396522136, https://openalex.org/W2143141903, https://openalex.org/W2890073106]
- The abstract for the large preschool cohort is truncated, limiting assessment of its full results; the ADHD study is cross-sectional and restricted to children with ADHD, limiting interpretation of direction and broader applicability. [https://openalex.org/W4389728809, https://openalex.org/W4396522136]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future studies should report age-specific findings that include children aged 1 year, since the retrieved evidence either begins at age 2 or does not provide age-stratified results for the youngest children. [https://openalex.org/W7204195799, https://openalex.org/W2000642163]
- Future work could assess a broader range of child health and developmental characteristics across the target age range, rather than relying on evidence from an ADHD-only sample or a truncated cohort abstract. [https://openalex.org/W4396522136, https://openalex.org/W4389728809]
- Studies that measure sleep and relevant family or environmental exposures over time would help clarify whether the reported associations reflect causal influences, particularly for bedtime routines, parental beliefs, and contextual constraints. [https://openalex.org/W7204195799, https://openalex.org/W2000642163, https://openalex.org/W2890073106]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer some aspects of the question: they identify associations involving child age and sex, behavioral difficulties, parental napping beliefs, childcare nap policies, bedtime practices, and reported family or environmental context. They do not establish factors across the full 1–5 age range, particularly for age 1, and provide limited coverage of health-related factors beyond the ADHD-specific sample. The evidence therefore supports only a partial answer to the research question. [https://openalex.org/W7204195799, https://openalex.org/W4389728809, https://openalex.org/W4396522136, https://openalex.org/W2000642163, https://openalex.org/W2143141903, https://openalex.org/W2890073106]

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
- **Bedtime Routines for Young Children: A Dose-Dependent Association with Sleep Outcomes** — Jodi A. A. Mindell, Albert M. Li, Avi Sadeh, Robert K. Kwon, Daniel Y. T. Goh; 2015  
OpenAlex ID: https://openalex.org/W2000642163 | DOI: https://doi.org/10.5665/sleep.4662
- **Exploring Socioeconomic Differences in Bedtime Behaviours and Sleep Duration in English Preschool Children** — Caroline H. D. Jones, Helen Louise Ball; 2014  
OpenAlex ID: https://openalex.org/W2143141903 | DOI: https://doi.org/10.1002/icd.1848
- **Exploring Brazilian Immigrant Mothers’ Beliefs, Attitudes, and Practices Related to Their Preschool-Age Children’s Sleep and Bedtime Routines: A Qualitative Study Conducted in the United States** — Ana Cristina Lindsay, Carlos André Moura Arruda, Márcia Maria Tavares Machado, Gabriela P. De Andrade, Mary L. Greaney; 2018  
OpenAlex ID: https://openalex.org/W2890073106 | DOI: https://doi.org/10.3390/ijerph15091923

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 7 (verified 7, conflict found 0, unresolved 0)
- Claim support is not checked automatically.
- https://openalex.org/W4396522136: verified; note: venue_contains_other
- https://openalex.org/W4389728809: verified
- https://openalex.org/W4322772441: verified
- https://openalex.org/W7204195799: verified
- https://openalex.org/W2000642163: verified
- https://openalex.org/W2143141903: verified
- https://openalex.org/W2890073106: verified
