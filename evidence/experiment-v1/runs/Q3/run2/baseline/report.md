# Preliminary Literature Exploration Report

> Unverified preliminary summary of metadata and abstracts; human review required.

## 1. Research Question

How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 2. Research Plan

- Query: How did the COVID-19 pandemic affect uptake of routine vaccinations across age groups in the UK?

## 3. Research Findings and Evidence Gaps

- For routine childhood and infant vaccinations, the supplied reviews report pandemic-era declines, delays, or interruptions in coverage. A global review found declines among infants and pregnant women, with reported coverage reductions of up to 79%; a separate global pediatric review also describes declines and interruptions. These findings indicate disruption, but do not establish the size of the effect specifically in the UK. [W4307009126, W4390197244]
- For UK influenza vaccination, a July 2020 survey found increased stated intention among previously eligible people who had not been vaccinated before: 56.7% intended to receive the 2020–21 vaccine. Intention was also reported by 68.6% of newly eligible respondents. The study characterizes this as increased acceptance, but measured intention rather than completed vaccination. [W3133266220]
- The supplied UK evidence does not show a uniform direction of change across vaccine types: the influenza study reports increased intention, while the reviews describe disruption to routine infant and childhood vaccination. These results concern different vaccines and outcomes, so they do not establish a direct contradiction in measured uptake. [W3133266220, W4307009126, W4390197244]
- A UK MenACWY model estimated that pandemic social-distancing effects outweighed potential reductions in vaccine uptake in its scenarios, producing lower meningococcal carriage and disease. This is a modeled epidemiological outcome, not a direct measurement of vaccination uptake. [W4378953029]
- Evidence gap: The supplied abstracts do not provide UK-specific measured changes in routine vaccination uptake across age groups as a whole. In particular, they do not quantify actual uptake changes for UK children or adolescents; the UK influenza study reports intention, and the MenACWY study models disease and carriage rather than measuring uptake. [W3133266220, W4378953029, W4307009126, W4390197244]
- Evidence gap: The supplied abstracts do not establish actual pandemic-related uptake changes for UK adults beyond the influenza-vaccination intentions reported in one survey. [W3133266220]

## 4. Evidence Coverage

- Status: completed
- Selected publications: 9
- Scored coverage and relevance: pending review against predefined original-question requirements.
- Evidence labels: metadata and abstract evidence; support unverified.

### API usage by component

| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |
|---|---|---|---|---|---|---|---|---|
| openalex | yes | 1 | n/a | n/a | n/a | n/a | 0.95 | n/a |
| baseline_synthesis | yes | 1 | 4619 | 4616 | 952 | 0 | 4.79 | 0.0005 |

- Budgeted calls: 2, tokens: 5571.
- Estimated LLM cost: $0.0005. Prices: gpt-6-luna: https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-19). Estimated from list prices (see source and check date); not a billing figure. OpenAlex and Crossref requests are not priced here.
- Missing usage figures are shown as n/a, not zero.

| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |
|---|---|---|---|---|---|
| baseline_synthesis | 1 | 28746 | 5571 | 0 | 0.1938 |
- Estimate check: actual tokens exceeded the estimate in 0 of 1 calls (largest actual/estimate 0.1938).


- Adaptive subquestion counts: not applicable to fixed queries.

## 5. Research Assessment

Citation checks establish identifier membership only. Claim support, evidence gaps and limitations require independent review.
- Evidence sufficiency (model assessment): Partial (the retrieved studies answer some parts of the question, but important parts have no evidence).
- Justification: The supplied abstracts support an answer for some aspects: they report increased intention for UK influenza vaccination among previously unvaccinated and newly eligible respondents, and broader reviews describe pandemic-era disruption to infant and childhood routine vaccination. However, they do not provide UK-specific measured uptake changes across age groups, including actual uptake changes for UK children and adolescents or adults beyond influenza intentions. The evidence therefore supports only a partial answer to the research question. [W3133266220, W4307009126, W4390197244, W4378953029]
- The influenza findings come from a web-based questionnaire of NHS electronic-record registrants in July 2020 and concern intended vaccination for the 2020–21 season, not observed vaccination completion; the abstract also notes that actual uptake may be lower. [W3133266220]
- The global reviews include evidence from multiple countries and cannot, from the supplied abstracts, isolate the UK-specific magnitude or age-group pattern of routine vaccination changes. [W4307009126, W4390197244]
- The MenACWY findings are model outputs about carriage and disease under scenarios, not direct estimates of how much routine vaccination uptake changed. [W4378953029]
- Recommendations: Future work should report observed vaccination completion, rather than intention alone, and distinguish routine vaccine types and age groups in UK-specific comparisons, addressing the measurement and coverage gaps evident in the supplied abstracts. [W3133266220, W4307009126, W4390197244, W4378953029]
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
