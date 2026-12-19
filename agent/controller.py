"""Orchestrate preliminary academic literature exploration."""

import copy
import json
import math
from types import SimpleNamespace

from agent.api_usage import (DEFAULT_ASSESSMENT_PUBLICATION_BYTES, DEFAULT_LIMITS,
                             DEFAULT_SCREENING_PUBLICATION_BYTES, FINAL_CALL_MAX_OUTPUT_TOKENS, FINAL_EVIDENCE_CAP,
                             PLANNER_OUTPUT_ALLOWANCE, SCREENING_OUTPUT_ALLOWANCE, APIUsageTracker,
                             BudgetExceededError, IncompleteResponseError, UsageLimits, record_tokens,
                             request_bytes)
from agent.openalex_retrieval import retrieve_publications as search_openalex
from agent.planner import (MAX_SUBQUESTIONS, PlannerRequest, SearchQuery, Subquestion,
                           build_planner_request, plan_research)
from agent.screening_judge import build_screening_request, evaluate_screening_batch
from agent.report_write import write_report
from agent.assessment_judge import (ASSESSMENT_FORMAT_VERSION, assessment_messages,
                                    assessment_publication_entry, evaluate_assessment)
from agent.planner import ResearchPlan
from agent.shared_state import BudgetReserve
from agent.verifier import evidence_snapshot
from agent.progress import counts_text, silent
from time import perf_counter

SELECTION_RULE = "highest relevance score; ties in retrieval order"


def select_for_assessment(publications, cap=FINAL_EVIDENCE_CAP):
    """The screened-relevant publications passed to the assessment, and the record of the choice.

    At most `cap`, chosen by highest relevance score; a stable sort keeps
    retrieval order among equal scores. The chosen ones keep retrieval order,
    as the assessment received them before the cap existed (ADR-003).
    """
    relevant = [p for p in publications if (p.get("relevance_score") or 0) >= 3]
    ranked = sorted(relevant, key=lambda p: -p["relevance_score"])
    chosen = {p["publication_id"] for p in ranked[:cap]}
    passed = [p for p in relevant if p["publication_id"] in chosen]
    record = {"cap": cap, "rule": SELECTION_RULE, "screened_relevant": len(relevant),
              "passed": len(passed), "cap_applied": len(relevant) > cap,
              "not_passed_ids": [p["publication_id"] for p in relevant if p["publication_id"] not in chosen]}
    return passed, record


class ResearchController:
    def __init__(
        self,
        max_iterations=DEFAULT_LIMITS.max_iterations,
        max_api_calls=DEFAULT_LIMITS.max_api_calls,
        max_tokens=DEFAULT_LIMITS.max_tokens,
        max_results_per_query=DEFAULT_LIMITS.max_results_per_query,
        final_max_output_tokens=FINAL_CALL_MAX_OUTPUT_TOKENS,
        progress=None,
    ):
        # One line per step (agent/progress.py); it only reports, never decides.
        self.progress = progress or silent
        self._screening_batches = 0
        self.max_iterations = max_iterations
        self.final_max_output_tokens = final_max_output_tokens
        self.max_api_calls = max_api_calls
        self.max_tokens = max_tokens
        self.max_results_per_query = max_results_per_query
        self.tracker = None

    def _check_budget(self):
        self.tracker.check_budget()

    # --- Assessment reserve (ADR-002) -------------------------------------
    # Projections use the same request builders as the real calls, filled with
    # placeholder publications for evidence not yet retrieved or screened.

    @staticmethod
    def _placeholders(count, size, subquestion_ids, offset=0):
        return [{"publication_id": f"https://openalex.org/W{9_900_000_000 + offset + i}",
                 "title": "", "abstract": "x" * size, "relevance_score": 4, "key_findings": [],
                 "gaps_by_subquestion": {}, "retrieved_for_subquestion_ids": list(subquestion_ids)}
                for i in range(count)]

    @staticmethod
    def _subquestions(state):
        if state["plan"].get("subquestions"):
            return state["plan"]["subquestions"]
        # Before planning: the largest plan the planner may return.
        return [{"id": f"subq{i}", "question": "x" * 200} for i in range(1, MAX_SUBQUESTIONS + 1)]

    def _largest_screening_entry(self, state):
        subquestions = self._subquestions(state)
        sizes = [len(json.dumps({"title": p.get("title"), "abstract": p.get("abstract"),
                                 "subquestions": subquestions}, ensure_ascii=False).encode())
                 for p in state["publications"] + state.get("_new_publications", [])]
        return max(sizes, default=DEFAULT_SCREENING_PUBLICATION_BYTES)

    def _largest_assessment_entry(self, state):
        sizes = [len(json.dumps(assessment_publication_entry(p), ensure_ascii=False).encode())
                 for p in state["publications"] if p.get("relevance_score") is not None]
        return max(sizes, default=DEFAULT_ASSESSMENT_PUBLICATION_BYTES)

    def _screening_estimate(self, state, publications):
        subquestions = self._subquestions(state)
        return sum(
            self.tracker.estimate("screening", request_bytes(*build_screening_request(
                state["research_question"], subquestions, publications[start:start + 4])),
                SCREENING_OUTPUT_ALLOWANCE)
            for start in range(0, len(publications), 4))

    def _assessment_estimate(self, state, publications):
        if not publications:
            return 0
        subquestions = [Subquestion(**sq) for sq in self._subquestions(state)]
        plan = SimpleNamespace(research_question=state["research_question"], subquestions=subquestions)
        counts = {sq.id: 0 for sq in subquestions}
        return self.tracker.estimate("assessment", request_bytes(*assessment_messages(
            plan, publications, counts, "stopped_for_assessment_reserve")), self.final_max_output_tokens)

    def _reserve_need(self, state, new_publications):
        """Calls and tokens still needed after this step: screening, then the assessment."""
        ids = [sq["id"] for sq in self._subquestions(state)]
        unscreened = ([p for p in state["publications"] if p.get("relevance_score") is None]
                      + state.get("_new_publications", []))
        to_screen = unscreened + self._placeholders(
            new_publications, self._largest_screening_entry(state), ids)
        relevant = [p for p in state["publications"] if (p.get("relevance_score") or 0) >= 3]
        # Conservatively assume everything still to be screened turns out relevant.
        to_assess = relevant + self._placeholders(
            len(to_screen), self._largest_assessment_entry(state), ids, offset=len(relevant))
        calls = math.ceil(len(to_screen) / 4) + 1
        tokens = self._screening_estimate(state, to_screen) + self._assessment_estimate(state, to_assess)
        return calls, tokens

    def _reserve_allows(self, state, step, *, step_calls, step_tokens, new_publications):
        calls, tokens = self._reserve_need(state, new_publications)
        need_calls, need_tokens = step_calls + calls, step_tokens + tokens
        remaining_calls, remaining_tokens = self.tracker.remaining_api_calls(), self.tracker.remaining_tokens()
        allowed = need_calls <= remaining_calls and need_tokens <= remaining_tokens
        state["budget_reserve"]["checks"].append({
            "step": step, "iteration": state["execution"]["iteration"], "allowed": allowed,
            "needed_calls": need_calls, "needed_tokens": need_tokens,
            "remaining_calls": remaining_calls, "remaining_tokens": remaining_tokens,
            "ratio": self.tracker.observed_ratio("screening")})
        return allowed, remaining_calls - need_calls

    def _startup_check(self, state, initial_request):
        """Can the budget cover planning, one retrieval with screening, and the assessment?

        If not, the run continues without the reserve, as before, with a warning:
        a reserve smaller than its own minimum cannot help (ADR-002).
        """
        budget = state["budget_reserve"]
        plan_estimate = 0
        if initial_request is not None:
            plan_estimate = self.tracker.estimate(
                "planner_initial", request_bytes(*build_planner_request(initial_request)),
                PLANNER_OUTPUT_ALLOWANCE)
        calls, tokens = self._reserve_need(state, self.max_results_per_query)
        budget["startup_estimate_calls"] = calls + 1 + (initial_request is not None)
        budget["startup_estimate_tokens"] = tokens + plan_estimate
        budget["reserve_enabled"] = (budget["startup_estimate_calls"] <= self.tracker.remaining_api_calls()
                                     and budget["startup_estimate_tokens"] <= self.tracker.remaining_tokens())
        self.progress("Assessment reserve: " + (
            "kept" if budget["reserve_enabled"] else "not kept, the budget is below the start-up minimum")
            + f" (start-up estimate {budget['startup_estimate_calls']} calls, "
              f"{budget['startup_estimate_tokens']} tokens)")
        if not budget["reserve_enabled"]:
            budget["warnings"].append(
                f"The budget ({self.max_api_calls} calls, {self.max_tokens} tokens) is below the estimated "
                f"minimum for planning, one search with screening and the final assessment "
                f"({budget['startup_estimate_calls']} calls, {budget['startup_estimate_tokens']} tokens). "
                "The run continued without an assessment reserve, so the assessment may be skipped.")
        return plan_estimate or None

    @staticmethod
    def _reserve_text(check):
        return (f"needed {check['needed_calls']} calls and {check['needed_tokens']} tokens; "
                f"{check['remaining_calls']} calls and {check['remaining_tokens']} tokens remained")

    def _log_decision(self, state, text):
        self.progress(f"Iteration {state['execution']['iteration']} decision: {text}")

    @staticmethod
    def _query_key(query):
        return " ".join(query.casefold().split())

    
    def coverage_counts(self, state):
        """Count distinct relevant publications retrieved for each subquestion."""
        return {sid: item['relevant_count'] for sid, item in self.retrieval_diagnostics(state).items()}

    def retrieval_diagnostics(self, state):
        """Describe accumulated unique evidence without treating unscreened as irrelevant."""
        diagnostics = {}
        for sq in state['plan'].get('subquestions', []):
            publications = {p['publication_id']: p for p in state['publications']
                            if sq['id'] in p.get('retrieved_for_subquestion_ids', [])}
            retrieved = len(publications)
            screened = sum(p.get('relevance_score') is not None for p in publications.values())
            relevant = sum((p.get('relevance_score') or 0) >= 3 for p in publications.values())
            diagnostics[sq['id']] = {
                'subquestion_id': sq['id'], 'retrieved_count': retrieved,
                'relevant_count': relevant, 'screened_count': screened,
                'relevance_rate': relevant / retrieved if retrieved and screened == retrieved else None,
            }
        return diagnostics

    def run(self, research_question, state, min_citations=0, year_from=None, year_to=None):
        if type(min_citations) is not int or min_citations < 0:
            raise ValueError("min_citations must be a non-negative integer.")
        if year_from is not None and type(year_from) is not int:
            raise ValueError("year_from must be an integer or None.")
        if year_to is not None and type(year_to) is not int:
            raise ValueError("year_to must be an integer or None.")
        if year_from is not None and year_to is not None and year_from > year_to:
            raise ValueError("year_from cannot exceed year_to.")
        if self.max_iterations < 1:
            raise ValueError("max_iterations must be at least 1.")
        self.min_citations, self.year_from, self.year_to = min_citations, year_from, year_to
        start_time = perf_counter()
        state["research_question"] = research_question
        state["execution"]["status"] = "running"
        state["execution"]["max_iterations"] = self.max_iterations
        self.tracker = APIUsageTracker(
            state["execution"],
            UsageLimits(max_api_calls=self.max_api_calls, max_tokens=self.max_tokens),
        )
        budget = state.setdefault("budget_reserve", BudgetReserve().model_dump())
        budget["final_max_output_tokens"] = self.final_max_output_tokens
        try:
            initial_request = PlannerRequest(original_rq=research_question, mode="initial")
            plan_estimate = self._startup_check(state, initial_request if not state["plan"] else None)
            if not state["plan"]:
                plan = plan_research(initial_request, tracker=self.tracker,
                                     estimated_tokens=plan_estimate)
                state["plan"] = plan.model_dump()
                state["plan_history"].append(copy.deepcopy(state["plan"]))
                self.queue_plan_queries(state)
                self.progress(f"Plan: {len(state['plan']['subquestions'])} subquestions, "
                              f"{len(state['pending_search_queries'])} search queries")
                for sq in state["plan"]["subquestions"]:
                    self.progress(f"  {sq['id']}: {sq['question']}")
                for item in state["pending_search_queries"]:
                    self.progress(f"  query for {', '.join(item['subquestion_ids'])}: {item['query']}")
            elif state["plan"].get("research_question") != research_question:
                raise ValueError("Saved plan does not match research question")

            while state["execution"]["iteration"] < self.max_iterations:
                self._check_budget()
                if not state["pending_search_queries"]:
                    state["execution"]["status"] = "no_new_queries"
                    self._log_decision(state, "stop, no new queries")
                    break
                state["execution"]["iteration"] += 1
                self.tracker.iteration = state["execution"]["iteration"]
                self.retrieve_publications(state)
                self.deduplicate_publications(state)
                self.evaluate_screening(state)

                diagnostics = self.retrieval_diagnostics(state)
                counts = {sid: item['relevant_count'] for sid, item in diagnostics.items()}
                targets = [sqid for sqid, count in counts.items() if count < 2]
                self.progress(f"Iteration {state['execution']['iteration']} coverage (relevant/target): "
                              + counts_text(counts, 2))
                if not targets:
                    state["execution"]["status"] = "coverage_met"
                    self._log_decision(state, "stop, every subquestion meets the coverage target")
                    break
                if state.pop("_reserve_stop", False):
                    state["execution"]["status"] = "stopped_for_assessment_reserve"
                    self._log_decision(state, "stop, the assessment reserve stopped searching ("
                                       + self._reserve_text(budget["checks"][-1]) + ")")
                    break
                if state["execution"]["iteration"] >= self.max_iterations:
                    state["execution"]["status"] = "operational_limit_reached"
                    self._log_decision(state, f"stop, iteration limit reached ({self.max_iterations}); "
                                       f"below target: {', '.join(targets)}")
                    break

                # The Planner does not alter subquestions or the original plan.
                history = [
                    SearchQuery(query=item["query"], subquestion_ids=item.get(
                        "subquestion_ids", [item["subquestion_id"]]
                    )) for item in state["search_history"]
                ]
                requery = PlannerRequest(
                    original_rq=research_question,
                    mode="requery",
                    targets=targets,
                    existing_subquestions=state["plan"]["subquestions"],
                    queries_already_run=history,
                    target_diagnostics=[diagnostics[sid] for sid in targets],
                )
                requery_estimate = self.tracker.estimate(
                    "planner_requery", request_bytes(*build_planner_request(requery)), PLANNER_OUTPUT_ALLOWANCE)
                # A requery is only worth its cost if a retrieval with screening
                # can follow it and the assessment still fits afterwards (ADR-002).
                if budget["reserve_enabled"] and not self._reserve_allows(
                        state, "requery", step_calls=2, step_tokens=requery_estimate,
                        new_publications=self.max_results_per_query)[0]:
                    budget["stopped_retrieval"] = True
                    state["execution"]["status"] = "stopped_for_assessment_reserve"
                    self._log_decision(state, "stop, the assessment reserve leaves no room for a requery ("
                                       + self._reserve_text(budget["checks"][-1]) + ")")
                    break
                self._log_decision(state, f"requery {', '.join(targets)}")
                next_queries = plan_research(requery, tracker=self.tracker,
                                             estimated_tokens=requery_estimate)
                self._queue_search_queries(
                    state, [q.model_dump() for q in next_queries.search_queries],
                    allowed_ids=targets,
                )
                self.progress(f"Requery: {len(state['pending_search_queries'])} new queries")
                if not state["pending_search_queries"]:
                    state["execution"]["status"] = "no_new_queries"
                    self._log_decision(state, "stop, the requery gave no new queries")
                    break
            if state["execution"]["status"] == "running":
                state["execution"]["status"] = "operational_limit_reached"
        except BudgetExceededError:
            state["execution"]["status"] = "operational_limit_reached"
            self.progress("Stopped: API call or token limit reached")
        except Exception as error:
            state["execution"]["status"] = "failed"
            self.progress(f"Stopped: failed ({type(error).__name__})")
            raise
        finally:
            # Keep successful retrievals if a later request fails or hits budget
            # before the normal deduplication/screening stage is reached.
            if state.get("_new_publications"):
                self.deduplicate_publications(state)
            state.pop("_new_publications", None)
            state["execution"]["runtime_seconds"] = round(perf_counter() - start_time, 2)
            counts = self.coverage_counts(state)
            state['retrieval_diagnostics'] = self.retrieval_diagnostics(state)
            state["execution"]["unresolved_subquestion_ids"] = [
                sqid for sqid, count in counts.items() if count < 2
            ]
            state["assessment_results"] = {
                "coverage_counts": counts,
                "subquestions_needing_search": state["execution"]["unresolved_subquestion_ids"],
                "justification": "Operational coverage only; semantic evidence assessment pending.",
            }

        # One post-loop semantic assessment. If budget is exhausted, retain
        # deterministic coverage and report the missing synthesis transparently.
        relevant, selection = select_for_assessment(state["publications"])
        state["assessment_selection"] = selection
        self.progress(f"Assessment input: {selection['passed']} of {selection['screened_relevant']} "
                      f"screened-relevant publications (cap of {selection['cap']} "
                      + ("applied" if selection["cap_applied"] else "not reached") + ")")
        # The verifier checks exactly what the assessment was given, and that
        # each citation still resolves to the record supplied here (ADR-004).
        state["assessment_evidence_ids"] = [p["publication_id"] for p in relevant]
        state["synthesis_evidence"] = evidence_snapshot(relevant)
        state['assessment_results'].update(
            assessment_format_version=ASSESSMENT_FORMAT_VERSION, assessment_status='pending')
        calls_before = sum(r["component"] == "assessment" for r in self.tracker.ledger)
        try:
            plan_model = ResearchPlan.model_validate(state["plan"])
            mappings = {sq["id"]: [p["publication_id"] for p in relevant
                                   if sq["id"] in p.get("retrieved_for_subquestion_ids", [])]
                        for sq in state["plan"]["subquestions"]}
            # The counts of what the assessment is given. The report keeps the
            # run's coverage counts, which include publications beyond the cap.
            counts = {sqid: len(ids) for sqid, ids in mappings.items()}
            estimate = None
            if relevant:
                estimate = self.tracker.estimate(
                    "assessment",
                    request_bytes(*assessment_messages(plan_model, relevant, counts,
                                                       state["execution"]["status"])),
                    self.final_max_output_tokens)
                budget["assessment_estimate_tokens"] = estimate
                # The reserve was sized for this call. If earlier (uncapped) calls
                # overran their estimates, skip honestly rather than exceed the
                # budget (ADR-002, alternative D rejected).
                if budget["reserve_enabled"] and (
                        estimate > self.tracker.remaining_tokens() or self.tracker.remaining_api_calls() < 1):
                    raise BudgetExceededError("reserve_overrun")
            synthesis = evaluate_assessment(
                plan=plan_model,
                publications=relevant,
                publication_mappings=mappings,
                coverage_counts=counts,
                execution_status=state["execution"]["status"],
                tracker=self.tracker,
                max_output_tokens=self.final_max_output_tokens,
                estimated_tokens=estimate,
            )
            if synthesis is not None:
                state["assessment_results"].update(synthesis.model_dump(), assessment_status='completed',
                                                   evidence_sufficiency_source='model')
            else:
                # Not a model judgement: with no evidence the level is set by rule (ADR-006).
                state['assessment_results'].update(
                    assessment_status='no_evidence', evidence_sufficiency='insufficient',
                    evidence_sufficiency_source='rule',
                    justification='No screened-relevant publications were available for synthesis.')
        except BudgetExceededError as error:
            state['assessment_results']['assessment_status'] = 'skipped_budget'
            if str(error) == "reserve_overrun":
                state["assessment_results"]["justification"] = (
                    f"Post-loop assessment skipped: earlier calls used more than estimated, so the "
                    f"remaining budget ({self.tracker.remaining_tokens()} tokens, "
                    f"{self.tracker.remaining_api_calls()} calls) was below the assessment estimate "
                    f"({budget['assessment_estimate_tokens']} tokens). It was not run over budget; "
                    "coverage counts remain available.")
            else:
                state["assessment_results"]["justification"] = (
                    "Post-loop assessment skipped: API budget exhausted; coverage counts remain available."
                    + (" The budget was below the start-up minimum, so no reserve was kept."
                       if budget["reserve_enabled"] is False else ""))
        except IncompleteResponseError as error:
            # A handled failure: the report is still written with the reason, and
            # no partial assessment is used (ADR-002).
            state['assessment_results'].update(
                assessment_status='failed', failure_type=type(error).__name__, failure_reason=error.reason,
                justification=f'The assessment response was incomplete or invalid ({error.reason}); '
                              'no partial result was used.')
        except Exception as error:
            state['assessment_results'].update(
                assessment_status='failed', failure_type=type(error).__name__,
                justification='Post-loop assessment failed; no completed synthesis is available.')
            state['execution']['status'] = 'failed'
            raise
        finally:
            attempts = [r for r in self.tracker.ledger if r["component"] == "assessment"]
            if len(attempts) > calls_before:
                budget["assessment_actual_tokens"] = record_tokens(attempts[-1])
                budget["assessment_usage_estimated"] = attempts[-1]["usage_estimated"]
        outcome = state["assessment_results"]
        self.progress(f"Assessment: {outcome.get('assessment_status')}"
                      + (f"; sufficiency {outcome['evidence_sufficiency']} ({outcome.get('evidence_sufficiency_source')})"
                         if outcome.get("evidence_sufficiency") else ""))
        # The caller writes the run folder (agent/main.py); the controller used to
        # write here, ignoring --reports-dir (ADR-004).
        state["draft_report"] = write_report(state)
        return state

    def _queue_search_queries(self, state, queries, allowed_ids=None):
        """Queue unique searches while retaining all intended subquestion IDs."""
        allowed = set(allowed_ids) if allowed_ids is not None else None
        valid = {sq["id"] for sq in state["plan"]["subquestions"]}
        history = {self._query_key(r["query"]) for r in state["search_history"]}
        pending = {
            self._query_key(item["query"]): item
            for item in state["pending_search_queries"]
        }
        for entry in queries:
            ids = list(dict.fromkeys(entry["subquestion_ids"]))
            if allowed is not None:
                ids = [sqid for sqid in ids if sqid in allowed]
            if not ids:
                continue
            if set(ids) - valid:
                raise ValueError("Query references unknown subquestions")
            query = entry["query"].strip()
            key = self._query_key(query)
            if not key or key in history:
                continue
            if key in pending:
                current = pending[key]
                current_ids = current.get("subquestion_ids") or [current["subquestion_id"]]
                current["subquestion_ids"] = list(dict.fromkeys(current_ids + ids))
            else:
                item = {
                    "query": query,
                    "subquestion_ids": ids,
                    # Retain legacy field until shared_state.py is updated.
                    "subquestion_id": ids[0],
                }
                state["pending_search_queries"].append(item)
                pending[key] = item

    def queue_plan_queries(self, state):
        self._queue_search_queries(state, state["plan"]["search_queries"])

    def retrieve_publications(self, state):
        """Retrieve the current query queue before research-level assessment."""
        state["_new_publications"] = []

        # Finish all currently planned queries before assessing evidence.
        # Budget checks still apply to every retrieval call.
        max_queries_per_iteration = len(state["pending_search_queries"])

        for _ in range(max_queries_per_iteration):
            if not state["pending_search_queries"]:
                break

            self._check_budget()
            max_retries = 2
            if state["budget_reserve"]["reserve_enabled"]:
                # Start a query only if screening its results and the larger
                # assessment afterwards still fit (ADR-002). Retries may use
                # spare calls only, never the reserve.
                allowed, spare_calls = self._reserve_allows(
                    state, "retrieval", step_calls=1, step_tokens=0,
                    new_publications=self.max_results_per_query)
                if not allowed:
                    state["budget_reserve"]["stopped_retrieval"] = True
                    state["_reserve_stop"] = True
                    self.progress(f"Iteration {state['execution']['iteration']}: the assessment reserve stopped "
                                  f"searching before \"{state['pending_search_queries'][0]['query']}\" ("
                                  + self._reserve_text(state["budget_reserve"]["checks"][-1]) + ")")
                    break
                max_retries = min(2, spare_calls)

            item = state["pending_search_queries"][0]

            publications = search_openalex(
                query=item["query"],
                max_results=self.max_results_per_query,
                min_citations=self.min_citations,
                year_from=self.year_from,
                year_to=self.year_to,
                tracker=self.tracker,
                max_retries=max_retries,
            )

            state["pending_search_queries"].pop(0)

            state["search_history"].append({
                "query": item["query"],
                "subquestion_id": item["subquestion_id"],
                "subquestion_ids": item.get("subquestion_ids", [item["subquestion_id"]]),
                "iteration": state["execution"]["iteration"],
                "results_count": len(publications),
            })
            self.progress(f"Iteration {state['execution']['iteration']} search for "
                          f"{', '.join(state['search_history'][-1]['subquestion_ids'])}: "
                          f"\"{item['query']}\": {len(publications)} results")

            for publication in publications:
                authors = publication.get("authors", [])

                if isinstance(authors, str):
                    authors = [
                        author.strip()
                        for author in authors.split(";")
                        if author.strip()
                    ]

                state["_new_publications"].append({
                    "publication_id": publication["publication_id"],
                    "title": publication.get("title", ""),
                    "abstract": publication.get("abstract", ""),
                    "authors": authors,
                    "publication_year": publication.get("publication_year"),
                    "doi": publication.get("doi") or None,
                    "venue": publication.get("venue") or None,
                    "work_type": publication.get("work_type"),
                    "cited_by_count": publication.get("cited_by_count"),
                    "relevance_score": None,
                    "relevance_justification": None,
                    "key_findings": [],
                    "gaps_by_subquestion": {},
                    "retrieved_for_subquestion_ids": list(dict.fromkeys(
                        item.get("subquestion_ids") or [item["subquestion_id"]]
                    )),
                })

    def deduplicate_publications(self, state):
        """Merge retrieval associations across queries and prior iterations."""
        by_id = {}
        by_doi = {}

        def doi_key(publication):
            doi = publication.get("doi")
            if not doi:
                return None
            return doi.strip().casefold().removeprefix("https://doi.org/").removeprefix("http://doi.org/").removeprefix("doi:")

        def index(publication):
            if publication.get("publication_id"):
                by_id[publication["publication_id"]] = publication
            if doi_key(publication):
                by_doi[doi_key(publication)] = publication

        for publication in state["publications"]:
            index(publication)

        for publication in state.get("_new_publications", []):
            publication_id = publication.get("publication_id")
            existing = (by_id.get(publication_id) if publication_id else None)
            if existing is None:
                existing = by_doi.get(doi_key(publication)) if doi_key(publication) else None
            if existing is None:
                state["publications"].append(publication)
                index(publication)
                continue

            old_ids = existing.get("retrieved_for_subquestion_ids", [])
            new_ids = list(dict.fromkeys(
                old_ids + publication.get("retrieved_for_subquestion_ids", [])
            ))
            if new_ids != old_ids:
                existing["retrieved_for_subquestion_ids"] = new_ids
            # Preserve the canonical ID already used by publication_mappings.
            if publication_id:
                by_id[publication_id] = existing
            if doi_key(publication):
                by_doi[doi_key(publication)] = existing
        state["_new_publications"] = []

    def evaluate_screening(self, state):
        """Screen only publications that have not yet been evaluated."""
        batch_size = 4

        pending = [
            p for p in state["publications"]
            if p.get("relevance_score") is None
        ]

        for start in range(0, len(pending), batch_size):
            batch = pending[start:start + batch_size]

            result = evaluate_screening_batch(
                research_question=state["research_question"],
                subquestions=state["plan"]["subquestions"],
                publications=batch,
                tracker=self.tracker,
                estimated_tokens=self._screening_estimate(state, batch),
            )

            publications_by_id = {
                p["publication_id"]: p for p in batch
            }

            for item in result.results:
                publication = publications_by_id[item.publication_id]

                publication["relevance_score"] = item.relevance_score
                publication["relevance_justification"] = item.relevance_justification
                publication["key_findings"] = item.key_findings
                publication["gaps_by_subquestion"] = item.gaps_by_subquestion

            self._screening_batches += 1
            relevant = [p for p in batch if (p.get("relevance_score") or 0) >= 3]
            per_subquestion = {sq["id"]: sum(sq["id"] in p.get("retrieved_for_subquestion_ids", []) for p in relevant)
                               for sq in state["plan"]["subquestions"]}
            self.progress(f"Screening batch {self._screening_batches}: {len(batch)} publications, "
                          f"{len(relevant)} relevant ({counts_text(per_subquestion)})")
