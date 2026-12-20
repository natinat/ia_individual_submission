# Preliminary Literature Exploration Report

> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.

## 1. Research Question

What factors influence employees' compliance with cybersecurity policies in organisations?

## 2. Research Plan

- **subq1:** What individual-level factors influence employees’ compliance with cybersecurity policies in organisations?
- **subq2:** What organisational and policy-related factors influence employees’ compliance with cybersecurity policies in organisations?

## 3. Evidence Coverage and Execution

- **Execution status:** `coverage_met`
- **Operational coverage threshold:** 2 distinct relevant publications retrieved per subquestion.
- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.
- **subq1:** 3 publication(s) — Meets minimum
- **subq2:** 3 publication(s) — Meets minimum
- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.
- **Assessment reserve:** before each search, the agent checked that screening its results and the final assessment would still fit in the remaining budget.
- **Final assessment budget:** estimated 11781 tokens; 5048 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1087 | 1084 | 196 | 0 | 1.86 | 0.0001 |
| screening | yes | 2 | 3873 | 0 | 1024 | 0 | 5.81 | 0.0009 |
| assessment | yes | 1 | 3900 | 0 | 1148 | 0 | 4.98 | 0.0010 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.27 | n/a |

- Budgeted calls: 6, tokens: 11228.
- Estimated LLM cost: $0.0020. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8189 | 1283 | 0 | 0.1567 |
| screening | 2 | 9747 | 4897 | 0 | 0.5443 |
| assessment | 1 | 11781 | 5048 | 0 | 0.4285 |
- Estimate check: actual tokens exceeded the estimate in 0 of 4 calls (largest actual/estimate 0.5443).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Individual-level factors are associated with employees’ compliance intentions and cybersecurity risk, but the evidence distinguishes intention or vulnerability from observed policy-compliant behaviour. In a seven-country higher-education sample, fear and role values significantly influenced intention to comply, while habit did not; a separate framework study identified awareness, self-efficacy, attitudes, threat appraisal, and cybersecurity experience or involvement as factors related to employee cybersecurity risk. [https://openalex.org/W4361293176, https://openalex.org/W4413074897]
- Organisational factors have direct evidence of association with compliance: in Malaysia’s critical sectors, cooperation mediated the relationships of top-management commitment and structured security processes with cybersecurity compliance. A systematic review also identifies top-management support and organisational culture as pivotal, while reporting perceived effectiveness of security measures as influential. [https://openalex.org/W2900478832, https://openalex.org/W4408186131]
- The supplied evidence suggests that compliance is shaped by both individual and organisational conditions, but does not establish that any single factor causes compliance. The review describes personal responsibility, rewards, and enforcement as strategies identified as effective; the empirical organisational study supports a mediating role for cooperation, and the cross-national study concerns intention rather than observed compliance. [https://openalex.org/W4408186131, https://openalex.org/W2900478832, https://openalex.org/W4361293176]

### Evidence gaps

- The abstracts provide limited direct evidence connecting specific individual-level factors to actual policy-compliant behaviour: the cross-national study measures intention and reactance, and the awareness framework measures cybersecurity risk factors rather than compliance itself. [https://openalex.org/W4361293176, https://openalex.org/W4413074897]
- Specific policy provisions and enforcement mechanisms are not evaluated in the organisational compliance study abstract; the review mentions enforcement among strategies but does not provide a specific estimate of its relationship with compliance. [https://openalex.org/W2900478832, https://openalex.org/W4408186131]

### Evidence limitations

- The cross-national intention study’s stated empirical focus is higher education, and its outcome is intended rather than observed compliance, limiting conclusions about actual behaviour and other organisational settings. [https://openalex.org/W4361293176]
- The organisational compliance findings come from Malaysia’s critical sectors, so their generalisability to other countries and organisational contexts is not established by the abstract. [https://openalex.org/W2900478832]
- The systematic review abstract reports broad conclusions but does not provide effect sizes or details sufficient to compare the relative strength of the listed factors. [https://openalex.org/W4408186131]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future studies could measure observed policy compliance alongside individual factors such as awareness, self-efficacy, attitudes, fear, and role values, since the supplied studies respectively address risk factors or intention rather than consistently measuring actual compliant behaviour. [https://openalex.org/W4413074897, https://openalex.org/W4361293176]
- Future work could examine specific policy provisions and enforcement mechanisms in relation to compliance, because the organisational study focuses on management commitment, structured processes, investment, and cooperation, while the review’s abstract mentions enforcement without reporting a specific relationship estimate. [https://openalex.org/W2900478832, https://openalex.org/W4408186131]
- Replication across organisational sectors and countries would help assess transferability, given the supplied empirical compliance findings are from Malaysia’s critical sectors and the intention study focuses on higher education. [https://openalex.org/W2900478832, https://openalex.org/W4361293176]

### Evidence sufficiency

Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- The supplied abstracts answer parts of the question: they identify individual factors associated with compliance intention or cybersecurity risk, and organisational factors associated with compliance. They do not provide adequate direct evidence across the sample linking individual-level factors to actual policy-compliant behaviour, and specific policy provisions or enforcement effects are not established. Therefore, the sample supports only a partial answer to the research question. [https://openalex.org/W4361293176, https://openalex.org/W4413074897, https://openalex.org/W2900478832, https://openalex.org/W4408186131]

> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.

## 5. Supporting Publications

### References

- **Factors influencing employee compliance with information security policies: a systematic literature review of behavioral and technological aspects in cybersecurity** — Alfonso de Vicente, Luis Díaz-Marcos, Oscar AGUADO-TEVAR, María García de Blanes Sebastián; 2025  
OpenAlex ID: https://openalex.org/W4408186131 | DOI: https://doi.org/10.1186/s43093-025-00452-7
- **The Employee Cybersecurity Awareness Framework** — Laura M. Bishop, Phoebe M. Asquith, Phillip L. Morgan; 2025  
OpenAlex ID: https://openalex.org/W4413074897 | DOI: https://doi.org/10.1155/hbe2/1025045
- **Bridging the gap between organisational practices and cyber security compliance: Can cooperation promote compliance in organisations?** — Maslina Daud, Rajah Rasiah, Mary Beth George, David A L Asirvatham, Govindamal Thangiah; 2018  
OpenAlex ID: https://openalex.org/W2900478832
- **Information security policies compliance in a global setting: An employee's perspective** — Mansour Naser Alraja, Usman Butt, Maysam F. Abbod; 2023  
OpenAlex ID: https://openalex.org/W4361293176 | DOI: https://doi.org/10.1016/j.cose.2023.103208

### Bibliography

Screened-relevant publications that no statement cites.

- **Employee Awareness and Attitudes Towards Cybersecurity Technologies** — Jayanthi Pankajakshan, Ruchi Maheshwari Bangur; 2024  
OpenAlex ID: https://openalex.org/W4402208243 | DOI: https://doi.org/10.29070/1ym5q439
- **Towards an action-based taxonomy of employee cybersecurity behaviour in organisations (TECBO)** — Benjamin Ambuehl, Nico Ebert, Tim Geppert, Thierry Schaltegger, Melanie Knieps, Verena Zimmermann; 2026  
OpenAlex ID: https://openalex.org/W7160316411 | DOI: https://doi.org/10.1016/j.chbr.2026.101090

> References and claim-to-source alignment have not been independently verified.

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 6 (verified 4, conflict found 1, unresolved 1)
- Claim support is not checked automatically.
- https://openalex.org/W4408186131: conflict_found
- https://openalex.org/W4413074897: verified
- https://openalex.org/W4402208243: verified; note: author_list_differs
- https://openalex.org/W2900478832: unresolved (no_doi)
- https://openalex.org/W7160316411: verified
- https://openalex.org/W4361293176: verified
