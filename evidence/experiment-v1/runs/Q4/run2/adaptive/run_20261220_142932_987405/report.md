# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

What factors influence employees' compliance with cybersecurity policies in organisations?

## 2. Research Plan

- **subq1:** What individual-level factors influence employees' compliance with cybersecurity policies in organisations?
- **subq2:** What organisational and policy-related factors influence employees' compliance with cybersecurity policies in organisations?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 2 publication(s) — Meets minimum
- **subq2:** 3 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 11313 tokens; 4439 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1087 | 1084 | 197 | 0 | 1.74 | 0.0001 |
| screening | yes | 2 | 3998 | 3992 | 941 | 0 | 5.27 | 0.0005 |
| assessment | yes | 1 | 3627 | 1244 | 812 | 0 | 4.20 | 0.0007 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.27 | n/a |

- Budgeted calls: 6, tokens: 10662.
- Estimated LLM cost: $0.0013. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8189 | 1284 | 0 | 0.1568 |
| screening | 2 | 10010 | 4939 | 0 | 0.5437 |
| assessment | 1 | 11313 | 4439 | 0 | 0.3924 |
- Estimate check: actual tokens exceeded the estimate in 0 of 4 calls (largest actual/estimate 0.5437).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Across the supplied reviews and empirical studies, reported influences on information-security-policy compliance or compliance intention include individual attitudes, awareness, perceived response efficacy, fear, role values, and perceived benefits and costs. In one seven-country study of 348 employees, fear and role values significantly influenced intention to comply, while habit did not; these are associations with intention, not proof of effects on observed compliance. [https://openalex.org/W4361293176, https://openalex.org/W2345064326]
- Organisational and policy-related factors identified in the supplied reviews include top-management support, organisational culture, leadership, education and training, trust, rewards, and enforcement or sanctions. The reviews synthesise prior research and identify these as relevant factors, but the abstracts do not establish that each has a causal effect. [https://openalex.org/W4408186131, https://openalex.org/W4205417788, https://openalex.org/W2345064326]
- A systematic review of 87 studies reports that general deterrence, planned-behaviour, and protection-motivation theories are frequently used to study policy compliance, and that research considers both direct and indirect relationships among influencing factors. [https://openalex.org/W4205417788]

### Evidence gaps

- The retrieved abstracts provide limited direct evidence about how organisational and policy-related factors compare in their influence on employees’ compliance; the reviews list or synthesise factors but do not give a common comparative estimate, and the empirical study chiefly reports individual-level predictors of intention and reactance. [https://openalex.org/W4408186131, https://openalex.org/W4205417788, https://openalex.org/W4361293176]
- The employee cybersecurity awareness framework identifies correlates and explains variance in cybersecurity awareness, but its abstract does not directly test policy compliance. It therefore cannot independently establish that its framework factors influence the requested outcome. [https://openalex.org/W4413074897]

### Evidence limitations

- The empirical global-setting study measures intention and reactance toward compliance rather than reporting observed compliance behavior; its findings should not be treated as causal effects on actual compliance. [https://openalex.org/W4361293176]
- The antecedents study abstract is truncated, limiting what can be verified about its methods, results, and the full set of reported relationships. [https://openalex.org/W2345064326]
- The awareness-framework studies report variance explained in awareness and vulnerability-related constructs, not policy compliance, so those results are not interchangeable with evidence about compliance. [https://openalex.org/W4413074897]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future studies could measure observed policy compliance alongside compliance intention and assess individual, organisational, and policy-related predictors in the same design, addressing the outcome and comparison limits visible in the supplied abstracts. [https://openalex.org/W4361293176, https://openalex.org/W4408186131, https://openalex.org/W4205417788]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer part of the question by identifying individual-level factors associated with compliance intention and by naming organisational and policy-related factors examined in reviews. They do not provide sufficiently direct, comparable evidence on the influence of organisational and policy-related factors on employees’ compliance as an outcome; one framework concerns awareness and vulnerability rather than compliance. Thus, at least one important aspect of the question remains without adequate supporting evidence in this retrieved sample. [https://openalex.org/W4361293176, https://openalex.org/W4408186131, https://openalex.org/W4205417788, https://openalex.org/W4413074897]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Factors influencing employee compliance with information security policies: a systematic literature review of behavioral and technological aspects in cybersecurity** — Alfonso de Vicente, Luis Díaz-Marcos, Oscar AGUADO-TEVAR, María García de Blanes Sebastián; 2025  
OpenAlex ID: https://openalex.org/W4408186131 | DOI: https://doi.org/10.1186/s43093-025-00452-7
- **The Employee Cybersecurity Awareness Framework** — Laura M. Bishop, Phoebe M. Asquith, Phillip L. Morgan; 2025  
OpenAlex ID: https://openalex.org/W4413074897 | DOI: https://doi.org/10.1155/hbe2/1025045
- **Information security policies compliance in a global setting: An employee's perspective** — Mansour Naser Alraja, Usman Butt, Maysam F. Abbod; 2023  
OpenAlex ID: https://openalex.org/W4361293176 | DOI: https://doi.org/10.1016/j.cose.2023.103208
- **Exploring the Influence of Direct and Indirect Factors on Information Security Policy Compliance: A Systematic Literature Review** — Mada Alassaf, Ali Alkhalifah; 2021  
OpenAlex ID: https://openalex.org/W4205417788 | DOI: https://doi.org/10.1109/access.2021.3132574
- **The antecedents of information security policy compliance** — Burcu Bulgurcu; 2008  
OpenAlex ID: https://openalex.org/W2345064326 | DOI: https://doi.org/10.14288/1.0066478

### Bibliography

Screened-relevant publications that no statement cites.

None: every one is cited above.

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 5 (verified 3, conflict found 1, unresolved 1)
- Claim support is not checked automatically.
- https://openalex.org/W4408186131: conflict_found
- https://openalex.org/W4413074897: verified
- https://openalex.org/W4361293176: verified
- https://openalex.org/W4205417788: verified
- https://openalex.org/W2345064326: unresolved (not_found)
