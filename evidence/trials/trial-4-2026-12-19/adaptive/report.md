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
- **subq2:** 3 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 12925 tokens; 6345 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1090 | 1087 | 220 | 0 | 2.96 | 0.0001 |
| planner_requery | yes | 1 | 1296 | 1056 | 221 | 0 | 1.64 | 0.0001 |
| screening | yes | 3 | 6843 | 0 | 1675 | 0 | 9.07 | 0.0015 |
| assessment | yes | 1 | 4664 | 0 | 1681 | 0 | 7.05 | 0.0013 |
| openalex | yes | 3 | n/a | n/a | n/a | n/a | 3.26 | n/a |

- Budgeted calls: 9, tokens: 17690.
- Estimated LLM cost: $0.0031. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8166 | 1310 | 0 | 0.1604 |
| planner_requery | 1 | 3353 | 1517 | 0 | 0.4524 |
| screening | 3 | 16121 | 8518 | 0 | 0.6549 |
| assessment | 1 | 12925 | 6345 | 0 | 0.4909 |
- Estimate check: actual tokens exceeded the estimate in 0 of 6 calls (largest actual/estimate 0.6549).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- In toddlers and preschoolers, family and pre-bedtime context is associated with sleep patterns. In a study of 30-month-olds, inconsistent bedtime routines, poorer sleep environments, and emotional-security induction correlated with sleep measures, most robustly sleep timing and night-to-night variability; these factors also mediated the association between socioeconomic status and child sleep. A small clinic study of children aged 3–5 additionally found earlier bedtime associated with longer sleep duration. These observational findings do not establish causation. [https://openalex.org/W3118093016, https://openalex.org/W7122717110]
- Caregiving practices and social or physical environments are described as relevant to bedtime routines: Brazilian immigrant mothers reported irregular or late bedtimes, inconsistent routines, and electronics in bed, in contexts including parents’ work schedules, extended-family living, multi-family housing, and neighborhood noise. The qualitative findings identify perceived influences, not causal effects. [https://openalex.org/W2890073106]
- Some child characteristics and circumstances are associated with sleep measures in the supplied sample. Among typically developing Turkish children aged 4–6, older age was associated with later weekend bedtime, preschool attendance with earlier weekday bedtime and wake-up, and girls with higher daytime sleepiness and sleep-onset-delay scores. Among children aged 4–6 with ADHD, sleep disturbances were strongly correlated with behavioral-problem scores; this does not show that behavioral problems cause sleep disturbance or vice versa. [https://openalex.org/W4322772441, https://openalex.org/W4396522136]
- A population-based cohort of children enrolled at ages 3–4 examined sleep disturbances in relation to emotional and behavioral difficulties over two years. The available abstract reports lower odds of resolved difficulties in the incident-sleep-disturbance group (OR 0.50, 95% CI 0.41–0.62), but is truncated, limiting interpretation of the full results. [https://openalex.org/W4389728809]

### Evidence gaps

- Within this retrieved sample, evidence does not cover children aged 1–2, and evidence for ages 3–5 is uneven: the child-characteristic studies largely concern ages 3–6 or children with ADHD, while the family-context studies cover toddlers or preschoolers. Thus, the sample does not establish how the identified factors apply across the full 1–5 age range. [https://openalex.org/W4396522136, https://openalex.org/W4389728809, https://openalex.org/W4322772441, https://openalex.org/W3118093016, https://openalex.org/W2890073106, https://openalex.org/W7122717110]
- The supplied abstracts provide limited evidence about health and developmental characteristics beyond ADHD and emotional or behavioral difficulties; they do not give a broad account of which child-level health or developmental factors relate to sleep across children aged 1–5. [https://openalex.org/W4396522136, https://openalex.org/W4389728809]

### Evidence limitations

- Most reported associations come from cross-sectional or observational analyses, so they cannot establish that the associated child, family, or environmental factors cause changes in sleep. The Brazilian immigrant mothers study is qualitative and reports participants’ accounts rather than estimated causal effects. [https://openalex.org/W4396522136, https://openalex.org/W4322772441, https://openalex.org/W3118093016, https://openalex.org/W2890073106, https://openalex.org/W7122717110]
- Generalizability is constrained by specific populations and settings: one study concerns children with ADHD at a developmental clinic, another typically developing Turkish children, another Brazilian immigrant mothers in the United States, and another children attending a Valencia outpatient clinic. The cohort is based in Shanghai preschools. [https://openalex.org/W4396522136, https://openalex.org/W4322772441, https://openalex.org/W2890073106, https://openalex.org/W7122717110, https://openalex.org/W4389728809]
- The abstract for the Shanghai cohort is truncated, so the supplied text does not permit assessment of its complete findings. Several other studies rely on parent reports or questionnaires, while the toddler study uses actigraphy; differences in measures and outcomes limit direct comparison across studies. [https://openalex.org/W4389728809, https://openalex.org/W4322772441, https://openalex.org/W4396522136, https://openalex.org/W2890073106, https://openalex.org/W7122717110, https://openalex.org/W3118093016]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future studies could include children across the full 1–5 age range, especially ages 1–2, and assess child health and developmental characteristics alongside family and environmental factors, addressing the age and child-factor coverage gaps in this sample. [https://openalex.org/W4396522136, https://openalex.org/W4389728809, https://openalex.org/W4322772441, https://openalex.org/W3118093016, https://openalex.org/W2890073106, https://openalex.org/W7122717110]
- Longitudinal or intervention designs could help clarify whether modifiable routines, sleep environments, and bedtime practices precede changes in sleep, since the supplied studies primarily report associations or qualitative accounts rather than causal effects. [https://openalex.org/W3118093016, https://openalex.org/W2890073106, https://openalex.org/W7122717110, https://openalex.org/W4322772441, https://openalex.org/W4396522136]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts support an answer about some child-level associations (age, preschool attendance, gender, ADHD-related sleep and behavioral measures) and family, caregiving, and environmental correlates (routines, bedtime, sleep environment, parental involvement, and social context). They do not support a qualified answer across the full 1–5 age range, particularly for ages 1–2, and provide only limited coverage of child health and developmental factors beyond ADHD and emotional or behavioral difficulties. Therefore, evidence sufficiency is partial. [https://openalex.org/W4396522136, https://openalex.org/W4389728809, https://openalex.org/W4322772441, https://openalex.org/W3118093016, https://openalex.org/W2890073106, https://openalex.org/W7122717110]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Sleep Habits and Behavioral Problems in Preschool-aged Children with ADHD** — Prakasit Wannapaschaiyong, Amornrat Penphattarakul, Pat Rojmahamongkol, Sureelak Sutchritpongsa; 2024  
OpenAlex ID: https://openalex.org/W4396522136 | DOI: https://doi.org/10.33192/smj.v76i3.267462
- **Sleep Disturbances and Emotional and Behavioral Difficulties Among Preschool-Aged Children** — Yujiao Deng, Zichen Zhang, Yiding Gui, Wen Li, Tingyu Rong, Yanrui Jiang, Qi Zhu, Jin Hua Zhao, Yunting Zhang, Guanghai Wang, Fan Jiang; 2023  
OpenAlex ID: https://openalex.org/W4389728809 | DOI: https://doi.org/10.1001/jamanetworkopen.2023.47623
- **Sleep Habits of Turkish Preschool Children** — Kazım Alat; 2023  
OpenAlex ID: https://openalex.org/W4322772441 | DOI: https://doi.org/10.18662/rrem/15.1/701
- **The Family Context of Toddler Sleep: Routines, Sleep Environment, and Emotional Security Induction in the Hour before Bedtime** — Caroline P. Hoyniak, John E. Bates, Maureen E. McQuillan, Lauren Albert, Angela D. Staples, Victoria J. Molfese, Kathleen Moritz Rudasill, Kirby D. Deater-Deckard; 2020  
OpenAlex ID: https://openalex.org/W3118093016 | DOI: https://doi.org/10.1080/15402002.2020.1865356
- **Exploring Brazilian Immigrant Mothers’ Beliefs, Attitudes, and Practices Related to Their Preschool-Age Children’s Sleep and Bedtime Routines: A Qualitative Study Conducted in the United States** — Ana Cristina Lindsay, Carlos André Moura Arruda, Márcia Maria Tavares Machado, Gabriela P. De Andrade, Mary L. Greaney; 2018  
OpenAlex ID: https://openalex.org/W2890073106 | DOI: https://doi.org/10.3390/ijerph15091923
- **Sleep duration, bedtime routines, and autonomy in preschool children attending a paediatric outpatient clinic in Valencia, Spain: An exploratory cross-sectional study** — Luis Robledo Díaz, Eva Carvajal Roca, Rosa Fornes Vivas, Alicia Desantes Nieto; 2026  
OpenAlex ID: https://openalex.org/W7122717110 | DOI: https://doi.org/10.4314/ejpch.v21i1.3

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 6 (verified 5, conflict found 0, unresolved 1)
- Claim support is not checked automatically.
- https://openalex.org/W4396522136: unresolved (ambiguous_field)
- https://openalex.org/W4389728809: verified
- https://openalex.org/W4322772441: verified
- https://openalex.org/W3118093016: verified
- https://openalex.org/W2890073106: verified
- https://openalex.org/W7122717110: verified
