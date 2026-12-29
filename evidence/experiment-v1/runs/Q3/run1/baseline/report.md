# Preliminary Literature Exploration Report

> Unverified preliminary summary of metadata and abstracts; human review required.

## 1. Research Question

How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 2. Research Plan

- Query: How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 3. Research Findings and Evidence Gaps

- For routine childhood and infant vaccination, the supplied reviews report pandemic-era declines, delays, or interruptions in coverage. A global review found declines among infants and pregnant women, with reported coverage changes as large as −79%; a separate global pediatric review also describes declines and delays. These findings are not UK-specific. [W4307009126, W4390197244]
- For UK influenza vaccination, a July 2020 survey found increased stated intention among previously eligible people who had not been vaccinated before: 56.7% intended to receive the 2020–21 vaccine. Intention was also reported by 68.6% of newly eligible respondents. This measures intention, not completed uptake, and the study does not establish a change across all age groups. [W3133266220]
- For the UK adolescent MenACWY programme, a modelling study estimated that pandemic social-distancing effects outweighed potential reductions in vaccine uptake in its scenarios, producing an overall decline in meningococcal carriage. This is a modelled disease outcome, not a direct measurement of vaccination uptake. [W4378953029]
- Evidence gap: The supplied abstracts do not provide direct UK measurements of changes in completed routine-vaccine uptake across age groups. In particular, they do not quantify pandemic-related changes in uptake for UK infants and children, adults, or older adults; the UK influenza study reports intentions, while the MenACWY study models disease and carriage outcomes. [W3133266220, W4378953029, W4307009126, W4390197244]

## 4. Evidence Coverage

- Status: completed
- Selected publications: 9
- Scored coverage and relevance: pending review against predefined original-question requirements.
- Evidence labels: metadata and abstract evidence; support unverified.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| openalex | yes | 1 | n/a | n/a | n/a | n/a | 1.24 | n/a |
| baseline_synthesis | yes | 1 | 4619 | 0 | 943 | 0 | 4.69 | 0.0009 |

- Budgeted calls: 2, tokens: 5562.
- Estimated LLM cost: $0.0009. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| baseline_synthesis | 1 | 28746 | 5562 | 0 | 0.1935 |
- Estimate check: actual tokens exceeded the estimate in 0 of 1 calls (largest actual/estimate 0.1935).


- Adaptive subquestion counts: not applicable to fixed queries.

## 5. Research Assessment

Citation checks establish identifier membership only. Claim support, evidence gaps and limitations require independent review.
- Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- Justification: The supplied abstracts support an answer for some aspects: global reviews report pandemic-era disruption to routine infant and pediatric vaccination, and a UK survey reports increased influenza-vaccination intention among some previously unvaccinated or newly eligible respondents. They do not provide direct UK uptake measurements across age groups, including completed uptake for children and adults. The evidence therefore answers only part of the question. [W4307009126, W4390197244, W3133266220, W4378953029]
- The evidence is not comparable across publications: it combines a UK survey of influenza-vaccine intentions, global reviews of routine maternal and pediatric vaccination, and a UK model of meningococcal outcomes. It therefore cannot establish a single direction or magnitude of change in UK routine-vaccine uptake across age groups. [W3133266220, W4307009126, W4390197244, W4378953029]
- The UK influenza findings concern self-reported intention in a questionnaire, not observed vaccination, and the abstract describes respondents rather than a representative comparison of uptake before and during the pandemic. [W3133266220]
- The global maternal and infant review reports international results, so its findings cannot be assumed to describe UK-specific changes. [W4307009126]
- The MenACWY findings are model outputs about carriage and disease under scenarios; the abstract does not report observed age-specific changes in UK vaccination uptake. [W4378953029]
- Recommendations: Future work should report observed, age-stratified UK uptake of routine vaccines before and during the pandemic, distinguishing completed vaccination from intention and identifying vaccine-specific changes; the supplied UK survey measures intention and the UK MenACWY study models outcomes rather than directly measuring uptake. [W3133266220, W4378953029]
- Recommendations: Future analyses should make UK-specific age-group findings explicit, since the supplied reviews describe global maternal, infant, and pediatric patterns rather than UK estimates. [W4307009126, W4390197244]
- Citation check: pass

## 6. Supporting Publications

### References

- [W3133266220] Patrik Bächtiger; Alexander Adamson; Ji‐Jian Chow; Rupa Sisodia; Jennifer Kathleen Quint; Nicholas Simon Peters (2021). The Impact of the COVID-19 Pandemic on the Uptake of Influenza Vaccine: UK-Wide Observational Study. https://openalex.org/W3133266220 DOI: 10.2196/26734
- [W4307009126] Amira Yunusa; Christie Cabral; Emma Anderson (2022). The impact of the Covid-19 pandemic on the uptake of routine maternal and infant vaccines globally: A systematic review. https://openalex.org/W4307009126 DOI: 10.1371/journal.pgph.0000628
- [W4390197244] Jennifer Locke; Aleksandra Marinkovic; Kareem A. Hamdy; Vyshnavy Balendra; Adekunle O. Sanyaolu (2023). Routine pediatric vaccinations during the COVID-19 pandemic: A review of the global impact. https://openalex.org/W4390197244 DOI: 10.5501/wjv.v12.i5.256
- [W4378953029] Liza Hadley; Andromachi Karachaliou; Hannah Christensen; Mary Elizabeth Ramsay; Caroline L. Trotter (2023). Modelling the impact of COVID-19 and routine MenACWY vaccination on meningococcal carriage and disease in the UK. https://openalex.org/W4378953029 DOI: 10.1017/s0950268823000870

### Bibliography

Selected publications that no statement cites.

- [W3202351242] Atiya Kamal; Ava Hodson; Julia M. Pearce (2021). A Rapid Systematic Review of Factors Influencing COVID-19 Vaccination Uptake in Minority Ethnic Groups in the UK. https://openalex.org/W3202351242 DOI: 10.3390/vaccines9101121
- [W3107807236] Susan Mary Sherman; Louise E. Smith; Julius Sim; Richard Amlôt; Megan Cutts; Hannah K. Dasch; Gideon James Rubin; Nick Sevdalis (2020). COVID-19 vaccination intention in the UK: results from the COVID-19 vaccination acceptability study (CoVAccS), a nationally representative cross-sectional survey. https://openalex.org/W3107807236 DOI: 10.1080/21645515.2020.1846397
- [W4210792408] Xiao Chen; Hanwei Huang; Jiandong Ju; Ruoyan Sun; Jialiang Zhang (2022). Impact of vaccination on the COVID-19 pandemic in U.S. states. https://openalex.org/W4210792408 DOI: 10.1038/s41598-022-05498-z
- [W4310602720] Naira Melkonyan; Arman Badalyan; Hasmik Hovhannisyan; Karine Poghosyan (2022). Impact of the COVID-19 pandemic on routine immunization services in Yerevan and vaccinations against COVID-19 in Armenia. https://openalex.org/W4310602720 DOI: 10.3855/jidc.17028
- [W4311575271] Cornelia Betsch; Philipp Schmid; Pierre Verger; Stephan Lewandowsky; Anna Soveri; Ralph Hertwig; Angelo Fasce; Dawn Liu Holford; Paul De Raeve; Arnaud Gagneur; Pia H. Vuolanto; Tiago Correia; Lara Tavoschi; Silvia Declich; Maurizio Marceca; Athena Linos; Pania Karnaki; Linda C. Karlsson; Amanda Garrison (2022). A call for immediate action to increase COVID-19 vaccination uptake to prepare for the third pandemic winter. https://openalex.org/W4311575271 DOI: 10.1038/s41467-022-34995-y

## Verification

- **Verification status:** `completed`
- **Integrity passed:** True
- **Rendering failures:** 0
- **Citation integrity:** pass
- **References:** 9 (verified 9, conflict found 0, unresolved 0)
- Claim support is not checked automatically.
- W3133266220: verified
- W3202351242: verified
- W3107807236: verified
- W4210792408: verified
- W4310602720: verified
- W4307009126: verified
- W4311575271: verified
- W4390197244: verified
- W4378953029: verified; note: author_list_differs
