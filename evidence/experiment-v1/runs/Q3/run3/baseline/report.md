# Preliminary Literature Exploration Report

> Unverified preliminary summary of metadata and abstracts; human review required.

## 1. Research Question

How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 2. Research Plan

- Query: How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 3. Research Findings and Evidence Gaps

- For routine childhood and infant vaccinations, the supplied reviews report pandemic-era declines, delays, or interruptions in coverage. A global review found declines among infants and pregnant women, with reported coverage reductions as large as 79%; a separate global pediatric review also describes declines and delays. These findings are not UK-specific. [W4307009126, W4390197244]
- For UK influenza vaccination, a July 2020 survey found increased stated intention among previously eligible but unvaccinated respondents and substantial intention among newly eligible respondents for the 2020–21 season. Intention was associated with older age, but the study measured intention rather than completed vaccination uptake. [W3133266220]
- The supplied UK evidence on COVID-19 vaccine uptake concerns minority ethnic groups rather than routine non-COVID vaccinations: a rapid review reported lower COVID-19 vaccine uptake and greater hesitancy among minority ethnic groups than White British groups. This does not establish how routine vaccination uptake changed across UK age groups. [W3202351242]
- Evidence gap: The supplied abstracts do not provide UK-specific measured changes in routine vaccination uptake across age groups as a whole. In particular, they do not report age-stratified uptake changes for routine childhood, adolescent, and adult vaccines; the UK influenza study reports intention for one season, not completed uptake. [W3133266220, W4307009126, W4390197244, W4378953029]
- Evidence gap: The supplied UK MenACWY study models possible effects of reduced uptake but does not quantify observed age-specific changes in vaccination uptake; its reported overall disease and carriage projections also reflect social-mixing effects. [W4378953029]

## 4. Evidence Coverage

- Status: completed
- Selected publications: 9
- Scored coverage and relevance: pending review against predefined original-question requirements.
- Evidence labels: metadata and abstract evidence; support unverified.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| openalex | yes | 1 | n/a | n/a | n/a | n/a | 1.01 | n/a |
| baseline_synthesis | yes | 1 | 4619 | 4616 | 834 | 0 | 4.72 | 0.0005 |

- Budgeted calls: 2, tokens: 5453.
- Estimated LLM cost: $0.0005. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| baseline_synthesis | 1 | 28746 | 5453 | 0 | 0.1897 |
- Estimate check: actual tokens exceeded the estimate in 0 of 1 calls (largest actual/estimate 0.1897).


- Adaptive subquestion counts: not applicable to fixed queries.

## 5. Research Assessment

Citation checks establish identifier membership only. Claim support, evidence gaps and limitations require independent review.
- Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- Justification: The supplied abstracts support an answer to some aspects: global reviews describe pandemic-era disruption to routine infant and pediatric vaccination, and a UK survey reports increased intention for influenza vaccination among some groups. They do not provide UK-specific observed uptake changes across age groups or a comprehensive account across routine vaccine types, so the evidence is partial for the research question. [W3133266220, W4307009126, W4390197244]
- The UK influenza findings come from a web questionnaire of electronic health-record registrants and concern intended vaccination in 2020–21, so they should not be treated as population-wide observed uptake or as evidence for all routine vaccines and ages. [W3133266220]
- The reviews describing routine infant, maternal, or pediatric vaccination disruptions are global syntheses, not UK-specific estimates; their findings cannot establish the size or age distribution of changes in UK uptake. [W4307009126, W4390197244]
- The MenACWY findings are model projections about disease and carriage under scenarios, not direct measurements of pandemic-related uptake changes. [W4378953029]
- Recommendations: Future work should report UK-specific observed uptake, rather than intention alone, by age group and routine vaccine type, including whether missed doses were later recovered; these are not supplied in the abstracts. [W3133266220, W4307009126, W4390197244, W4378953029]
- Citation check: pass

## 6. Supporting Publications

### References

- [W3133266220] Patrik Bächtiger; Alexander Adamson; Ji‐Jian Chow; Rupa Sisodia; Jennifer Kathleen Quint; Nicholas Simon Peters (2021). The Impact of the COVID-19 Pandemic on the Uptake of Influenza Vaccine: UK-Wide Observational Study. https://openalex.org/W3133266220 DOI: 10.2196/26734
- [W3202351242] Atiya Kamal; Ava Hodson; Julia M. Pearce (2021). A Rapid Systematic Review of Factors Influencing COVID-19 Vaccination Uptake in Minority Ethnic Groups in the UK. https://openalex.org/W3202351242 DOI: 10.3390/vaccines9101121
- [W4307009126] Amira Yunusa; Christie Cabral; Emma Anderson (2022). The impact of the Covid-19 pandemic on the uptake of routine maternal and infant vaccines globally: A systematic review. https://openalex.org/W4307009126 DOI: 10.1371/journal.pgph.0000628
- [W4390197244] Jennifer Locke; Aleksandra Marinkovic; Kareem A. Hamdy; Vyshnavy Balendra; Adekunle O. Sanyaolu (2023). Routine pediatric vaccinations during the COVID-19 pandemic: A review of the global impact. https://openalex.org/W4390197244 DOI: 10.5501/wjv.v12.i5.256
- [W4378953029] Liza Hadley; Andromachi Karachaliou; Hannah Christensen; Mary Elizabeth Ramsay; Caroline L. Trotter (2023). Modelling the impact of COVID-19 and routine MenACWY vaccination on meningococcal carriage and disease in the UK. https://openalex.org/W4378953029 DOI: 10.1017/s0950268823000870

### Bibliography

Selected publications that no statement cites.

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
