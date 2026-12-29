# ADR-005: Replace the deprecated gpt-4o-mini with gpt-6-luna

## Status

Accepted

Note (2026-12-19): the first live smoke call showed that the model rejects
`temperature` at reasoning effort `medium` (R-016), so the reasoning effort is
`none`. Temperature 0 and the rest of the decision are unchanged.

## Date

2026-12-19

## Context

Every LLM call in both systems used `gpt-4o-mini`: the input parser, the
planner, screening, the adaptive assessment and the baseline synthesis.
OpenAI's model page lists it as deprecated. And so, gpt-6-luna was selected. The Luna model will be later evaluated against others. For now, it is defined as the baseline model.


`gpt-6-luna` is a reasoning model. Its reasoning effort can be `none`, `low`,
`medium` (the default), `high`, `xhigh` or `max` (OpenAI, no date b). ADR-002
noted that reasoning tokens count as output, so the 4,000-token output
allowance for the final call, sized for a non-reasoning model, may be too
small. The model page does not say whether `temperature` is accepted. A live
smoke call on the Responses API with `temperature=0` and reasoning effort
`medium` was refused: "Unsupported parameter: 'temperature' is not supported
with this model." (HTTP 400). With reasoning effort `none`, the same call, and
the same call on Chat Completions, were accepted.

## Decision

All LLM calls use `gpt-6-luna`, with reasoning effort `none`, temperature 0,
and a final-call output allowance of 6,000 tokens.

- **One model setting.** `DEFAULT_MODEL` in `agent/api_usage.py` is the only
  place the model is named. Every module and the baseline's defaults read it,
  as the default limits do since R-009.
- **Reasoning effort `none`, sent explicitly** with every call, as
  `REASONING_EFFORT`: `reasoning={"effort": "none"}` on the Responses API
  and `reasoning_effort="none"` on Chat Completions (the input parser).
  `none` is the effort at which the model accepts temperature 0. Sending it
  means the setting is recorded and cannot change silently if the API's
  default (`medium`) changes.
- **Temperature 0 is kept** on every call, for repeatable runs. The model
  accepts it at reasoning effort `none` and rejects it at `medium`.
- **Final-call output allowance 6,000 tokens** (`FINAL_CALL_MAX_OUTPUT_TOKENS`,
  `--max-output-tokens`), raised from 4,000, for both systems' final call. The
  reserve (ADR-002) sizes itself from this value, so the start-up minimum
  rises from 38,674 to 40,674 tokens. The offline simulation still completes
  all 3 iterations under the 100,000-token default.
  The allowance stays at 6,000 after live trial 1, whose largest final-call output was 1,778 tokens (one run, 6 relevant publications, no reasoning).
  Assessment output grows with the evidence: a too-small allowance truncates the final call, which fails the run, while a too-large one only reserves budget that is not billed.
  The allowance is revisited in the parameter experiment, and not changed before or during the comparison.
- **Prices.** The price table has a `gpt-6-luna` row with the Standard rates
  for prompts up to 272K input tokens: input $0.10, cached input $0.01 and
  output $0.50 per million tokens (OpenAI, no date b), checked on 19 December
  2026. `gpt-4o-mini` is removed.
- **Unchanged.** The planner and screening output allowances (1,500 and 2,000
  tokens) are estimates only; those calls are not capped. Whether they hold
  for a reasoning model is measured by the per-component estimate check in the
  live trial (ADR-002).

## Alternatives considered

- **Stay on `gpt-4o-mini` until it is withdrawn.** *Rejected because* the
  experiment would then run on a model that is already deprecated, and its
  results might not be reproducible.
- **`gpt-6-luna` with reasoning effort `medium`, the model's default.**
  *Rejected because* the model rejects `temperature` at this effort, so
  keeping it would mean dropping temperature 0 and with it the setting meant
  to make runs repeatable.
- **Remove `temperature` and keep `medium`.** *Rejected because* runs would
  then be sampled at the model's default temperature, which this experiment
  should not depend on. Effort `none` keeps both systems at temperature 0
  and is also closest to the earlier non-reasoning model. Reasoning effort medium was rejected in the live smoke test, because the model does not accept temperature at that setting (HTTP 400). Effort none with temperature 0 is adopted as the baseline configuration: it is accepted by both APIs and gives the most repeatable outputs available. Configurations with reasoning (e.g. medium without temperature) and other models will be evaluated in a separate parameter and model experiment against this baseline.

## Consequences

**Positive**

- The experiment runs on a current model, set in one place for both systems.
- The model and reasoning effort are explicit in every request and visible in
  the usage ledger, the report footer and `synthesis_request.json`.
- List prices are lower than `gpt-4o-mini`'s ($0.15 input and $0.60 output per
  million tokens).

**Negative**

- **No reasoning.** At effort `none` the model does no reasoning (the smoke
  calls reported 0 reasoning tokens), so it may judge less carefully than at
  `medium`. The evaluation of the judges on this model shows whether that
  matters.
- **The 6,000-token allowance may be larger than needed.** It was sized for
  reasoning tokens, which effort `none` does not produce. Live trial 1
  measured at most 1,778 tokens; the allowance is kept for the reasons under
  Decision.
- **Uncapped calls.** The planner and screening calls have no output cap. The
  estimate check in the live trial shows whether their allowances hold.
- **Results are not comparable with the group phase.** Earlier runs and the
  group-phase evaluation data used `gpt-4o-mini`, so they cannot be compared
  directly with runs on `gpt-6-luna`.
- **A larger output cap means a larger reserve,** so under a tight budget the
  adaptive agent stops searching slightly earlier.

## Validation

- `tests/test_end_to_end.py::test_every_llm_request_uses_the_shared_model_settings`:
  every request uses `gpt-6-luna`, temperature 0 and reasoning effort
  `none`, and the final call has a 6,000-token cap.
- `tests/test_usage_ledger.py::test_cost_uses_cached_rate_and_records_price_source`:
  costs use the new prices and record their source.
- The offline budget simulation, rerun with the 6,000-token allowance:
  `evidence/tests/2026-12-19_cf23561_budget-simulation.txt` (start-up check
  40,674 of 100,000 tokens; the default scenario completes 3 iterations).
- Live smoke calls (`evidence/trials/2026-12-19_4285176_smoke/`, scripts and outputs):
  - Responses API, temperature 0, effort `medium`: refused, HTTP 400,
    "Unsupported parameter: 'temperature' is not supported with this model."
    (`smoke-responses-medium.txt`)
  - Responses API, temperature 0, effort `none`: accepted, `completed`, valid
    structured output; 77 input, 24 output, 0 reasoning tokens
    (`smoke-responses-none.txt`)
  - Chat Completions, as the input parser calls it, temperature 0, effort
    `none`: accepted, valid structured output; 80 input, 23 output, 0
    reasoning tokens (`smoke-chat-none.txt`)
- Live trial run 1 on `ccd78dc` (`evidence/trials/2026-12-19_ccd78dc_trial-1.md`):
  - Every LLM call in both workflows was accepted at temperature 0 and effort `none`, with valid structured output on the first attempt and 0 reasoning tokens
  - The largest final-call output was 1,778 tokens (adaptive assessment), 29.6% of the 6,000-token allowance; the baseline synthesis used 1,254
  - No uncapped call (planner, screening) produced more than 874 output tokens
  - Actual tokens exceeded the estimate in 0 of 7 estimated calls (actual/estimate 0.160 to 0.659)
  - Estimated cost at list prices: adaptive $0.0034, baseline $0.0010

## References

OpenAI (no date a) *GPT-4o mini*. Available at:
https://developers.openai.com/api/docs/models/gpt-4o-mini (Accessed: 18 December
2026).

OpenAI (no date b) *GPT-6 Luna*. Available at:
https://developers.openai.com/api/docs/models/gpt-6-luna (Accessed: 19 December
2026).

## Amendment history

| Date | What changed | Why | PR |
|------|--------------|-----|----|
| 2026-12-19 | Reasoning effort `none` instead of the default `medium`; temperature 0 and the rest of the decision unchanged. | The first live smoke call showed that the model rejects `temperature` at effort `medium` (R-016). | [PR #9](https://github.com/natinat/ia_individual_submission/pull/9) |
| 2026-12-19 | Live trial 1 results added to Validation; the final-call output allowance stays at 6,000 tokens until the parameter experiment (Decision and Consequences). | Live trial 1 measured the largest final-call output (1,778 tokens) and validated the model change (R-015). | [PR #10](https://github.com/natinat/ia_individual_submission/pull/10) |


🤖 The above documentation was generated with Claude Code with the repository owner's input, review and edits