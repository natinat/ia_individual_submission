# ADR-002: Reserve budget for the final assessment

## Status

Accepted

Note (2026-12-19): the model change this ADR calls "ADR-003 (model change,
planned)" is recorded in ADR-005, because ADR-003 is the comparison of the two
systems. ADR-005 also raises the output allowance from 4,000 to 6,000 tokens.
The decision recorded here is unchanged.

Note (2026-12-29): the unbudgeted input-parser call is an accepted limitation,
recorded under Consequences; remediation entry R-011 is withdrawn. The decision
is unchanged.

## Date

2026-12-18

## Context

The adaptive controller runs planning, OpenAlex retrieval, screening (batches
of 4) and requery planning against one shared budget of API calls and tokens
(`APIUsageTracker`, `agent/api_usage.py`). Nothing is held back for the single
post-loop assessment (`agent/assessment_judge.py`), which turns the screened
evidence into findings, gaps and a sufficiency verdict. When retrieval and
screening use up the budget, the assessment raises `BudgetExceededError` and is
recorded as `assessment_status = skipped_budget`. The report then contains
coverage counts but no assessment (R-001). Tutor feedback asked us to "reserve
enough budget for a useful final report when retrieval stops early".

Several things make this hard:

- `check_budget()` only tests `used >= limit` before each call, so the limits
  are soft: one large call can overrun them.
- The assessment request contains the plan, the coverage counts and the title,
  abstract, findings and gaps of every relevant publication. Its cost grows
  with the evidence collected.
- No adaptive call sets `max_output_tokens`, so output size is unbounded.
- Usage is recorded only as run totals, so neither the cost of each component
  nor the accuracy of an estimate can be measured (R-012).
- The default limits disagree between entry points (R-009). An offline
  simulation (`evaluation/simulate_budget.py`; output in
  `evidence/tests/2026-12-18_0eff614_budget-simulation.txt`) measured real request
  sizes. It fitted 0.189 tokens per byte to the 2-iteration run in the design
  report's Appendix G. Under the raw byte bound, the start-up minimum alone is
  38,674 tokens, so a 50,000-token default would allow little more than one
  search.

The fixed-search baseline already reserves for its final synthesis call. It
keeps one API call back and makes a byte-based estimate before the call
(`agent/baseline.py`, `synthesize_state`). However, it shrinks the output limit
to whatever remains, down to 16 tokens, and it does not check for incomplete
responses.

## Decision

Treat the final call (the adaptive assessment, or the baseline synthesis) as
the result each run must always be able to produce. Stop searching before a
step that would leave too little budget for it.

1. **Per-call usage ledger (R-012).** Every API attempt is recorded, for
   OpenAI and OpenAlex, retries included. Each record has:
   - the component, iteration, model and attempt number;
   - the status and the latency;
   - input, output, reasoning and cached-input tokens, which are null when the
     SDK does not report them;
   - the request bytes and the estimate made for that call.

   The totals `api_calls`, `tokens_used` and the API latency are derived from
   the ledger. The input parser's call is recorded but marked as not budgeted
   (see Consequences). One shared price setting per model gives the cost estimate.
2. **Calibrated estimator, one for all calls.** Estimates are made in three
   ways:
   - **Before any LLM call has been observed:** the raw byte bound, which is
     guaranteed. That is the serialised request, plus the response schema,
     plus a 1,024-byte framing margin, counted as tokens. It is guaranteed
     because a byte-level BPE token always encodes at least one byte.
   - **After calls have been observed:** request bytes × ratio ×
     `ESTIMATE_SAFETY_FACTOR` (1.5). The ratio is the largest observed
     `input_tokens / request_bytes` for the same kind of content. Planner
     calls use the planner ratio. Screening, assessment and baseline synthesis
     use the screening ratio, because all three send titles and abstracts.
     Before a call of that kind has been observed, the largest ratio of any
     kind is used. The ratios are read from the ledger.
   - **Output:** always budgeted at its full allowance.
     - The final call: `FINAL_CALL_MAX_OUTPUT_TOKENS` = 4,000, which is also
       sent as `max_output_tokens`. This one setting is shared by the
       assessment and the baseline synthesis.
     - Planner and screening calls: named allowances, with no cap.

   Every estimate is saved next to the actual usage, so the experiment can
   measure accuracy and how often the actual usage exceeded the estimate.
3. **One request builder for the final call.** One function builds the
   assessment input and response format. Both the estimator and the real call
   use it, so the two cannot drift apart.
4. **Dynamic reserve before each retrieval query.** A query starts only if
   the remaining calls and tokens cover all of the following:
   - one retrieval attempt;
   - screening every publication still unscreened in this iteration, plus up
     to `max_results_per_query` new ones, at `ceil(n/4)` calls;
   - the assessment, grown by those publications.

   The size of each new publication is the largest assessment entry seen so
   far, or a 4,000-byte default before any is seen. OpenAlex retries may only
   use calls that are spare, never the reserve.
5. **Dynamic reserve before each requery planning call.** The requery runs
   only if the requery call, one retrieval with its screening, and the
   assessment all fit.
6. **No partial results.** The final call distinguishes three kinds of
   outcome:
   - **Handled failure** (`IncompleteResponseError`): the response `status` is
     not `completed`, it has no parsed output, or the SDK cannot parse it
     (pydantic `ValidationError` on truncated or malformed output). It is
     recorded as `failed` with the reason, no partial result is used, and the
     run continues to write its report. An offline probe showed that openai
     3.72 returns `output_parsed` for an `incomplete` response whose truncated
     text happens to be valid JSON, so the status is checked explicitly.
   - **Budget** (`BudgetExceededError`): the call is not made, and the
     assessment is recorded as `skipped_budget` with the reason.
   - **Every other exception** (API and network errors, timeouts, invalid
     inputs): it is recorded as `failed` and then raised, as before, so a
     service fault is never reported as a completed run.

   If the call raises before usage is reported, the ledger records the
   estimate as the usage and marks it as estimated.
7. **Honest stopping.** The new execution status
   `stopped_for_assessment_reserve` is separate from
   `operational_limit_reached`. The state records each reserve check, the
   final-call estimate, the actual usage, and whether the reserve stopped
   retrieval. The report explains each of these in plain language.
8. **Start-up check.** Before planning, the controller estimates planning,
   one retrieval with screening, and the assessment, using the raw byte bound.
   If the budget cannot cover them, it records a warning in the state and the
   report, then runs without the reserve, as before. Such a run will usually
   end with `skipped_budget`, which is now explained rather than silent.
9. **Baseline (behaviour change).** The baseline uses the same estimator, the
   same 4,000-token output allowance and the same incomplete-response check.
   It no longer shrinks the output limit to fit what remains. If the full
   allowance does not fit, synthesis is skipped with a clear status. Both
   systems therefore treat their final call the same way. The baseline makes
   no LLM call before synthesis, so its estimate always uses the raw byte bound.
10. **Defaults (R-009).** One source of default limits, used by every entry
    point: 3 iterations, 40 API calls, 100,000 tokens and 3 results per query.
    The baseline uses the same calls and tokens. The 100,000-token default
    follows from the simulation
    (`evidence/tests/2026-12-18_0eff614_budget-simulation.txt`): under it, all
    3 iterations complete with ratios of 0.19 to 0.40 tokens per byte.

## Alternatives considered

- **A: No reserve (current behaviour).** *Rejected because* the run can
  spend everything on retrieval and screening and then report no assessment.
  That is the failure in R-001.
- **B: Fixed reserve** (for example, hold back 1 call and N tokens).
  *Rejected because* the assessment cost grows with the evidence. A fixed N is
  either too small for rich runs, which brings back R-001, or too large for
  sparse ones, which stops searches needlessly.
- **C: Dynamic reserve with calibrated estimation (chosen).** It recomputes
  the cost of the final call from the evidence actually held, before each step
  that could spend the reserve. Two ways of estimating were rejected:
  - *Raw byte bound only.* Rejected because it over-estimates real usage by
    about 5 times: about 0.19 tokens per byte, implied by the 2-iteration run
    in the design report's Appendix G. The start-up minimum alone is about 38k
    tokens, and under a tight budget the agent would stop searching long
    before the real cost required. It is kept only for the first estimate,
    before any call has been observed.
  - *Tokenizer (`tiktoken`).* Rejected because it adds a dependency that
    downloads its encoding files on first use, which conflicts with the
    offline test suite. It is also tied to one model's tokenizer, so a model
    change (ADR-003) would need a new mapping. It still would not count the
    provider's rendering of the schema or the message framing.
- **D: Allow the final call to exceed the budget.** *Rejected because* the
  limits would no longer be limits. The comparison with the baseline relies on
  both systems respecting the same budget.

## Consequences

**Positive**

- Under any budget that passes the start-up check, a run that collects
  relevant evidence always gets its final assessment. The search loop becomes
  a contract-style anytime process: it is given a budget in advance and holds
  a usable result when it stops (Zilberstein, 1996).
- Stopping for the reserve is visible as its own status, separate from
  hitting a limit.
- Both systems estimate, cap and validate their final call in the same way.
- **The usage ledger is the measurement base** for the planned experiment
  (cost, latency and usage per component; how accurate and safe the estimates
  are) and for ADR-003, which can compare models per component. The usage
  summary includes an estimate check per component: calls with an estimate,
  estimated and actual tokens, how many calls exceeded their estimate, and the
  largest actual-to-estimate ratio. Each run prints a one-line verdict.
  **The live trial run before the experiment** uses this check. If any call
  exceeded its estimate, the safety factor is revisited before the experiment
  runs. The same trial run confirms that live calls work under openai 3.x,
  including the baseline synthesis (R-008).

**Negative**

- **Calibrated estimates are not guaranteed bounds.** Only the first, raw
  byte estimate is. A call whose ratio is higher than any observed one by more
  than the 1.5 safety factor can exceed its estimate. This is mitigated three
  ways:
  - the final call's output is capped by `max_output_tokens`, so only its
    input can be under-estimated;
  - output is always budgeted at the full allowance;
  - every estimate and the actual usage are recorded, so the experiment
    reports how often the estimate was exceeded.
- **Fewer searches under tight budgets.** The estimate is deliberately
  pessimistic. Previous runs under group work showed lower token consumption.
  Under the defaults this does not bind: in an offline simulation, all
  3 iterations complete with ratios of 0.19 to 0.40 tokens per byte.
- **Estimates depend on the model.** The ratios are re-learned in each run,
  but the 4,000-token output allowance suits a non-reasoning model such as
  `gpt-4o-mini`. ADR-003 (model change, planned) must revisit the output
  allowance, because reasoning tokens count as output, and must add the new
  model's prices.
- **`gpt-4o-mini` is deprecated.** OpenAI's model page lists it as deprecated
  (OpenAI, no date). This is why ADR-003, the model change, comes before
  the experiment. Results from a deprecated model may not be reproducible once
  it is withdrawn. The ledger, the per-component estimate check and the shared
  price setting are designed so that the new model can be measured the same
  way.
- **Soft limits remain.** `check_budget()` still tests only `used >= limit`.
  Planner and screening calls have output allowances but no cap. If one of
  them overruns, the final call finds the reserve smaller than planned and is
  skipped honestly (`skipped_budget`). It is not run over budget.
- **Baseline behaviour changes.** A synthesis that previously ran with a
  shrunken output limit is now skipped with a clear status. Baseline results
  from before this change are not directly comparable under tight budgets.
- The limits are application safeguards, not provider or account spending
  caps.
- **Not covered:** the input parser's LLM call runs before the controller's
  limits apply, so it is not budgeted. This is accepted: the call is recorded
  in the usage ledger and shown on a separate line in both reports, so a run's
  total cost stays complete, and comparison and experiment runs use
  `--structured-input`, so they make no parser call. Budgeting it is possible
  future work.

## Validation

Evidence (`evidence/tests/`):
- **Tight-budget scenario** (80,000 tokens), using the same offline scenario
  before and after:
  - before (`2026-12-17_a90531c_budget-scenario-before.txt`): the run ended
    `operational_limit_reached` with the assessment `skipped_budget`, after
    9 iterations, 11 queries and 83,504 tokens (over the limit);
  - after (`2026-12-18_77996b1_budget-scenario-after.txt`): the run ended
    `stopped_for_assessment_reserve` with the assessment `completed`, after
    4 iterations, 6 queries and 53,028 tokens.
- **Generous budgets** (no regression): four offline scenarios have the same
  status, assessment status, searches, publications, API calls and LLM call
  sequence before (`2026-12-18_a90531c_generous-budget-before.txt`) and after
  (`2026-12-18_77996b1_generous-budget-after.txt`).
- **SDK probe** for incomplete responses:
  `2026-12-17_a90531c_sdk-incomplete-probe.txt`.
- **Default limits:** `2026-12-18_0eff614_budget-simulation.txt`.
- **Full suite:** `2026-12-18_77996b1_pytest.txt` and `.xml`.

Tests:
- `tests/test_budget_reserve_scenario.py::test_tight_budget_reserves_assessment`.
- `tests/test_budget_reserve.py`:
  - estimates and ledger: `test_estimates_are_conservative_against_mocked_usage`,
    `test_estimate_grows_with_the_evidence`;
  - reserve checks before searching:
    `test_retrieval_does_not_start_when_its_screening_is_unaffordable`,
    `test_retrieval_starts_when_the_budget_just_fits`,
    `test_retries_use_only_spare_calls`;
  - outcomes and reporting: `test_generous_budget_gives_the_same_outcome_as_before`,
    `test_budget_below_any_reserve_runs_as_before_with_a_warning`,
    `test_budget_below_any_reserve_reports_skipped_budget_honestly`,
    `test_reserve_stop_renders_in_the_report`;
  - the final call: `test_assessment_receives_max_output_tokens`,
    `test_incomplete_assessment_response_is_recorded_as_failed`,
    `test_truncated_assessment_response_is_recorded_as_failed_with_estimated_usage`,
    `test_other_assessment_errors_still_propagate`;
  - baseline: `test_baseline_sends_the_full_shared_output_allowance`,
    `test_baseline_skips_synthesis_rather_than_shrinking_the_output_limit`,
    `test_baseline_incomplete_synthesis_is_a_failure_with_reason`,
    `test_baseline_truncated_synthesis_is_a_failure_with_reason`;
  - shared settings: `test_every_entry_point_shares_the_final_output_allowance`.
- `tests/test_usage_ledger.py`: every component recorded, totals derived from
  the ledger, latency, null missing fields, OpenAlex retries, cost with the
  cached rate, and `test_estimate_check_compares_estimates_with_reported_usage`.
- `tests/test_default_limits.py`: one set of default limits for every entry
  point.
- `tests/test_end_to_end.py::test_invalid_assessment_response_is_a_handled_failure`
  and `tests/test_controller_integration.py::test_controller_records_assessment_failure`
  (other exceptions are recorded and raised).

## References

OpenAI (no date) *GPT-4o mini*. Available at:
https://developers.openai.com/api/docs/models/gpt-4o-mini (Accessed: 18 December
2026).

Zilberstein, S. (1996) 'Using anytime algorithms in intelligent systems', *AI
Magazine*, 17(3), pp. 73–83. Available at:
https://doi.org/10.1609/aimag.v17i3.1232.

## Amendment history

| Date | What changed | Why | PR |
|------|--------------|-----|----|
| 2026-12-29 | The unbudgeted input-parser call is recorded under Consequences as an accepted limitation, no longer as an open remediation (R-011, withdrawn). The decision and the code are unchanged. | An accepted limitation is recorded in the ADR, not in the remediation log. | [PR #19](https://github.com/natinat/ia_individual_submission/pull/19) |

🤖 The above documentation was generated with Claude Code with the repository owner's input, review and edits