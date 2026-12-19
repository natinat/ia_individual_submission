# ADR-005: Replace the deprecated gpt-4o-mini with gpt-6-luna

## Status

Accepted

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
small. The model page does not say whether `temperature` is accepted.

## Decision

All LLM calls use `gpt-6-luna`, with reasoning effort `medium`, temperature 0,
and a final-call output allowance of 6,000 tokens.

- **One model setting.** `DEFAULT_MODEL` in `agent/api_usage.py` is the only
  place the model is named. Every module and the baseline's defaults read it,
  as the default limits do since R-009.
- **Reasoning effort `medium`, sent explicitly** with every call, as
  `REASONING_EFFORT`: `reasoning={"effort": "medium"}` on the Responses API
  and `reasoning_effort="medium"` on Chat Completions (the input parser).
  `medium` is the model's default. Sending it means the setting is recorded
  and cannot change silently if the API's default changes.
- **Temperature 0 is kept** on every call. Whether the model accepts it is not
  documented; the live trial run before the experiment will show it. If the
  API rejects it, the call fails and is recorded in the usage ledger, and a
  follow-up change removes the parameter. This can be revisited later if needed.
- **Final-call output allowance 6,000 tokens** (`FINAL_CALL_MAX_OUTPUT_TOKENS`,
  `--max-output-tokens`), raised from 4,000, for both systems' final call. The
  reserve (ADR-002) sizes itself from this value, so the start-up minimum
  rises from 38,674 to 40,674 tokens. The offline simulation still completes
  all 3 iterations under the 100,000-token default.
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
- **`gpt-6-luna` with reasoning effort `none`.** This would be closest to the
  earlier non-reasoning model and would use fewer output tokens. *Not chosen:*
  the repository owner chose `medium`, the model's default.
- **Remove `temperature` now.** *Not chosen:* the documentation does not say
  that the parameter is rejected, so it is kept and tested in the live trial
  instead.

## Consequences

**Positive**

- The experiment runs on a current model, set in one place for both systems.
- The model and reasoning effort are explicit in every request and visible in
  the usage ledger, the report footer and `synthesis_request.json`.
- List prices are lower than `gpt-4o-mini`'s ($0.15 input and $0.60 output per
  million tokens).

**Negative**

- **Unverified parameters.** Temperature 0, and structured output through
  Chat Completions at reasoning effort `medium`, are not documented for this
  model. The live trial must confirm both before the experiment.
- **Reasoning tokens use output.** Calls may use more tokens than the
  allowances assume, and the planner and screening calls are uncapped. The
  estimate check in the live trial shows whether the allowances hold. The
  offline simulation does not model reasoning tokens.
- **Results are not comparable with the group phase.** Earlier runs and the
  group-phase evaluation data used `gpt-4o-mini`, so they cannot be compared
  directly with runs on `gpt-6-luna`.
- **A larger output cap means a larger reserve,** so under a tight budget the
  adaptive agent stops searching slightly earlier.

## Validation

- `tests/test_end_to_end.py::test_every_llm_request_uses_the_shared_model_settings`:
  every request uses `gpt-6-luna`, temperature 0 and reasoning effort
  `medium`, and the final call has a 6,000-token cap.
- `tests/test_usage_ledger.py::test_cost_uses_cached_rate_and_records_price_source`:
  costs use the new prices and record their source.
- The offline budget simulation, rerun with the 6,000-token allowance:
  `evidence/tests/2026-12-19_cf23561_budget-simulation.txt` (start-up check
  40,674 of 100,000 tokens; the default scenario completes 3 iterations).
- Pending: the live trial run, which needs the repository owner's approval
  because it costs money.

## References

OpenAI (no date a) *GPT-4o mini*. Available at:
https://developers.openai.com/api/docs/models/gpt-4o-mini (Accessed: 18 December
2026).

OpenAI (no date b) *GPT-6 Luna*. Available at:
https://developers.openai.com/api/docs/models/gpt-6-luna (Accessed: 19 December
2026).
