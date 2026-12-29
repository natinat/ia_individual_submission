# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

What factors are associated with burnout among hospital nurses?

## 2. Research Plan

- **subq1:** Which individual and work-related factors are associated with burnout among nurses working in hospitals?
- **subq2:** How do hospital and unit-level organizational factors relate to burnout among nurses working in hospitals?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 3 publication(s) — Meets minimum
- **subq2:** 2 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 11358 tokens; 4653 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1085 | 0 | 183 | 0 | 3.76 | 0.0002 |
| screening | yes | 2 | 4132 | 0 | 974 | 0 | 5.69 | 0.0009 |
| assessment | yes | 1 | 3556 | 0 | 1097 | 0 | 7.29 | 0.0009 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 2.16 | n/a |

- Budgeted calls: 6, tokens: 11027.
- Estimated LLM cost: $0.0020. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8162 | 1268 | 0 | 0.1554 |
| screening | 2 | 9909 | 5106 | 0 | 0.5916 |
| assessment | 1 | 11358 | 4653 | 0 | 0.4097 |
- Estimate check: actual tokens exceeded the estimate in 0 of 4 calls (largest actual/estimate 0.5916).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Across hospital-nurse samples, organizational and work-context factors were associated with burnout. Reported factors included organizational stress and work overload, staffing and resource adequacy, nurse-manager leadership and support, nursing foundations of quality care, doctor/nurse conflict, frequent night duties, high job demands, low control, and low social support. [https://openalex.org/W1970203148, https://openalex.org/W1996123498, https://openalex.org/W2800973135, https://openalex.org/W2887431845]
- Individual and work-related associations were also reported: personality traits were weak prospective predictors, with agreeableness negatively predicting reduced professional efficacy; other reported correlates included sleep and financial dissatisfaction, nursing role, sedentariness, children, religion, and tenure at the institution. These findings vary by burnout dimension and, in one study, work shift. [https://openalex.org/W1970203148, https://openalex.org/W2887431845]
- In a cross-sectional study of nurses from four South African hospitals, staff issues were associated with burnout, but the abstract does not specify which staff issues or their direction or relative strength. Workplace security risks were reported as affecting job satisfaction and health, not explicitly burnout. [https://openalex.org/W1974303463]
- A Nigerian general-hospital study reported associations between doctor/nurse conflict, inadequate nursing personnel, and frequent night duties and burnout dimensions; high nursing hierarchy and poor wages were associated with reduced personal accomplishment. These are reported predictors from observational analysis, not evidence that the factors cause burnout. [https://openalex.org/W1996123498]

### Evidence gaps

- The retrieved abstracts do not provide a consistent, detailed account of which individual-level factors are associated with burnout across hospital-nurse populations; the individual correlates reported are limited and differ across studies and burnout dimensions. [https://openalex.org/W1970203148, https://openalex.org/W2887431845]
- Evidence on hospital- and unit-level organizational factors is concentrated in a single perioperative unit study; the other abstracts report broader work-context factors but do not establish how specific unit-level practices or leadership relate to burnout across settings. [https://openalex.org/W2800973135, https://openalex.org/W2887431845, https://openalex.org/W1970203148]

### Evidence limitations

- Most findings are cross-sectional or observational associations and therefore do not establish causal effects. The prospective study offers temporal evidence, but its sample was 118 hospital nurses and personality traits were weak predictors. [https://openalex.org/W1974303463, https://openalex.org/W1996123498, https://openalex.org/W2800973135, https://openalex.org/W2887431845, https://openalex.org/W1970203148]
- The samples and settings are narrow or varied: studies include one Nigerian general hospital, one Barcelona perioperative unit, a philanthropic hospital, and four South African hospitals. Findings may not generalize uniformly across hospital types, units, or nurse populations. [https://openalex.org/W1974303463, https://openalex.org/W1996123498, https://openalex.org/W2800973135, https://openalex.org/W2887431845]
- Burnout was measured or reported across different dimensions and instruments or analytic approaches, and some abstracts report dimension-specific associations rather than a single overall outcome, limiting direct comparison across studies. [https://openalex.org/W1996123498, https://openalex.org/W1970203148, https://openalex.org/W2800973135, https://openalex.org/W2887431845]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future studies could assess individual characteristics and work-context factors together using clearly specified burnout dimensions, since the retrieved studies report differing individual correlates and dimension-specific associations. [https://openalex.org/W1970203148, https://openalex.org/W2887431845, https://openalex.org/W1996123498]
- Future work could examine leadership, staffing, resources, and quality-of-care foundations across multiple hospital units and settings, because the detailed evidence for these organizational factors comes from one perioperative unit study. [https://openalex.org/W2800973135]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer part of the question: they identify several work-related and organizational correlates, and some individual characteristics associated with burnout among hospital nursing staff. They do not provide a sufficiently consistent account of individual-level factors across populations, and evidence for specific hospital- or unit-level organizational factors is concentrated in one perioperative unit study. Thus, at least these aspects remain incompletely addressed in this sample. [https://openalex.org/W1970203148, https://openalex.org/W1996123498, https://openalex.org/W2800973135, https://openalex.org/W2887431845, https://openalex.org/W1974303463]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Work Related Stress, Burnout, Job Satisfaction and General Health of Nurses** — Natasha Khamisa, Brian F. Oldenburg, Karl Peltzer, Dragan Ilić; 2015  
OpenAlex ID: https://openalex.org/W1974303463 | DOI: https://doi.org/10.3390/ijerph120100652
- **Burnout among Nurses in a Nigerian General Hospital: Prevalence and Associated Factors** — Victor Olufolahan Lasebikan, Modupe Olusola Oyetunde; 2012  
OpenAlex ID: https://openalex.org/W1996123498 | DOI: https://doi.org/10.5402/2012/402157
- **Personality, organizational stress, and attitudes toward work as prospective predictors of professional burnout in hospital nurses** — Jasna Hudek‐Knežević, Barbara Kalebić Maglica, Nada Krapić; 2011  
OpenAlex ID: https://openalex.org/W1970203148 | DOI: https://doi.org/10.3325/cmj.2011.52.538
- **Organizational Factors and Burnout of Perioperative Nurses** — Amalia Sillero Sillero, Adelaida Zabalegui; 2018  
OpenAlex ID: https://openalex.org/W2800973135 | DOI: https://doi.org/10.2174/1745017901814010132
- **Burnout Syndrome and shift work among the nursing staff** — Viviane Vidotti, Renata Perfeito Ribeiro, Maria José Quina Galdino, Júlia Trevisan Martins; 2018  
OpenAlex ID: https://openalex.org/W2887431845 | DOI: https://doi.org/10.1590/1518-8345.2550.3022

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
- https://openalex.org/W1974303463: verified
- https://openalex.org/W1996123498: verified
- https://openalex.org/W1970203148: verified
- https://openalex.org/W2800973135: verified
- https://openalex.org/W2887431845: verified
