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
- **Final assessment budget:** estimated 11302 tokens; 4774 tokens used.
- Limits are application safeguards, not provider or account spending caps.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| planner_initial | yes | 1 | 1087 | 1032 | 205 | 0 | 1.77 | 0.0001 |
| screening | yes | 2 | 3998 | 0 | 939 | 0 | 5.35 | 0.0009 |
| assessment | yes | 1 | 3622 | 0 | 1152 | 0 | 5.22 | 0.0009 |
| openalex | yes | 2 | n/a | n/a | n/a | n/a | 1.54 | n/a |

- Budgeted calls: 6, tokens: 11003.
- Estimated LLM cost: $0.0019. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| planner_initial | 1 | 8189 | 1292 | 0 | 0.1578 |
| screening | 2 | 10010 | 4937 | 0 | 0.5486 |
| assessment | 1 | 11302 | 4774 | 0 | 0.4224 |
- Estimate check: actual tokens exceeded the estimate in 0 of 4 calls (largest actual/estimate 0.5486).

## 4. Cross-Publication Evidence Assessment

Assessment status: `completed`

### Research findings

- Individual beliefs and appraisals are associated with compliance intentions: one multi-country study reports significant effects of fear and role values on intention to comply, while habit was not significant; it also reports effects involving threat, fear, and reactance. These are reported relationships, not evidence that the factors cause actual compliance. [https://openalex.org/W4361293176]
- Attitudes and awareness are identified as relevant individual factors. A study using the Theory of Planned Behavior reports that attitude predicts intention to comply and that information-security awareness positively influences attitude. A separate review highlights personal responsibility and individual attitudes among factors relevant to compliance. [https://openalex.org/W2345064326, https://openalex.org/W4408186131]
- Organisational and policy-related factors reported as relevant include top-management support, organisational culture, leadership, education and training, trust, rewards, enforcement or sanctions, and perceived effectiveness of security measures. The reviews describe these as influential or commonly examined, but do not establish that each has a causal effect. [https://openalex.org/W4408186131, https://openalex.org/W4205417788, https://openalex.org/W2345064326]
- The antecedents study reports that perceived benefits and costs, including intrinsic benefits or costs, resource safety or vulnerability, rewards, and sanctions, shape compliance-related perceptions and intentions. Its abstract also reports that awareness affects perceived reinforcing factors and perceived cost of compliance. [https://openalex.org/W2345064326]

### Evidence gaps

- The supplied abstracts provide more evidence about compliance intentions, attitudes, and factors reviewed as relevant than about observed employee compliance behavior. The global study explicitly models intention and reactance, and the antecedents abstract emphasizes intention; the retrieved sample therefore does not establish how strongly the reported factors translate into actual policy-following behavior. [https://openalex.org/W4361293176, https://openalex.org/W2345064326]
- The employee cybersecurity awareness framework measures vulnerability and risk factors and reports variance explained by awareness, but its abstract does not directly test policy compliance. It therefore cannot independently establish that its framework factors influence the outcome asked about. [https://openalex.org/W4413074897]

### Evidence limitations

- The empirical global-setting study includes 348 employees from seven nations and reports mixed results across constructs, including a non-significant effect of habit on compliance intention. Its findings concern the measured sample and intention/reactance outcomes, limiting generalisation to all employees and actual compliance. [https://openalex.org/W4361293176]
- The abstracts do not provide enough methodological detail to assess the underlying empirical designs, measures, or effect sizes for the reported compliance relationships; the review abstracts also summarize broad bodies of work without supplying factor-specific estimates here. [https://openalex.org/W4408186131, https://openalex.org/W4205417788, https://openalex.org/W2345064326]

### Contradictions

None identified in the supplied evidence.

### Future research recommendations

- Future studies could test whether the individual and organisational factors identified in these abstracts predict observed policy-compliance behavior, rather than relying primarily on intentions, attitudes, or risk measures. [https://openalex.org/W4361293176, https://openalex.org/W2345064326, https://openalex.org/W4413074897]
- Future work could evaluate the relative and combined contributions of organisational conditions—such as leadership, culture, training, and enforcement—with individual beliefs and awareness, since the supplied reviews identify these factors but the abstracts do not provide comparable factor-specific effect estimates. [https://openalex.org/W4408186131, https://openalex.org/W4205417788]

### Evidence sufficiency

Evidence sufficiency (model assessment): Sufficient (the retrieved studies are enough for a qualified answer to the whole question).
- The supplied abstracts support a qualified answer to the research question as a whole: they address individual-level beliefs, attitudes, awareness, and perceived costs and benefits, as well as organisational and policy-related factors such as leadership, culture, training, rewards, and sanctions. The answer is qualified because several findings concern intentions or reviewed associations rather than demonstrated causal effects on actual compliance, and one framework paper addresses risk measurement rather than compliance directly. [https://openalex.org/W4361293176, https://openalex.org/W2345064326, https://openalex.org/W4408186131, https://openalex.org/W4205417788, https://openalex.org/W4413074897]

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
