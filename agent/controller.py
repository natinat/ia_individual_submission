"""Orchestrate preliminary academic literature exploration."""

import copy

from agent.api_usage import APIUsageTracker, BudgetExceededError, UsageLimits
from agent.openalex_retrieval import retrieve_publications as search_openalex
from agent.planner import PlannerRequest, SearchQuery, plan_research
from agent.screening_judge import evaluate_screening_batch, select_publications_per_subquestion
from agent.report_write import write_report
from agent.assessment_judge import evaluate_assessment
from agent.planner import ResearchPlan
from datetime import datetime
from pathlib import Path
from time import perf_counter



class ResearchController:
    def __init__(
        self,
        max_iterations=2,
        max_api_calls=20,
        max_tokens=15000,
        max_results_per_query=3,
    ):
        self.max_iterations = max_iterations
        self.max_api_calls = max_api_calls
        self.max_tokens = max_tokens
        self.max_results_per_query = max_results_per_query
        self.tracker = None

    def _check_budget(self):
        self.tracker.check_budget()

    @staticmethod
    def _query_key(query):
        return " ".join(query.casefold().split())

    
    def coverage_counts(self, state):
        """Count distinct, screened-relevant publications mapped to each fixed SQ."""
        eligible = {
            p["publication_id"] for p in state["publications"]
            if (p.get("relevance_score") or 0) >= 3
        }
        return {
            sq["id"]: len(set(state["publication_mappings"].get(sq["id"], [])) & eligible)
            for sq in state["plan"].get("subquestions", [])
        }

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
        self.tracker = APIUsageTracker(
            state["execution"],
            UsageLimits(max_api_calls=self.max_api_calls, max_tokens=self.max_tokens),
        )
        try:
            if not state["plan"]:
                plan = plan_research(
                    PlannerRequest(original_rq=research_question, mode="initial"),
                    tracker=self.tracker,
                )
                state["plan"] = plan.model_dump()
                state["plan_history"].append(copy.deepcopy(state["plan"]))
                self.queue_plan_queries(state)
            elif state["plan"].get("research_question") != research_question:
                raise ValueError("Saved plan does not match research question")

            while state["execution"]["iteration"] < self.max_iterations:
                self._check_budget()
                if not state["pending_search_queries"]:
                    state["execution"]["status"] = "no_new_queries"
                    break
                state["execution"]["iteration"] += 1
                self.retrieve_publications(state)
                self.deduplicate_publications(state)
                self.evaluate_screening(state)

                counts = self.coverage_counts(state)
                targets = [sqid for sqid, count in counts.items() if count < 2]
                if not targets:
                    state["execution"]["status"] = "coverage_met"
                    break
                if state["execution"]["iteration"] >= self.max_iterations:
                    state["execution"]["status"] = "operational_limit_reached"
                    break

                # The Planner does not alter subquestions or the original plan.
                history = [
                    SearchQuery(query=item["query"], subquestion_ids=item.get(
                        "subquestion_ids", [item["subquestion_id"]]
                    )) for item in state["search_history"]
                ]
                next_queries = plan_research(
                    PlannerRequest(
                        original_rq=research_question,
                        mode="requery",
                        targets=targets,
                        existing_subquestions=state["plan"]["subquestions"],
                        queries_already_run=history,
                    ),
                    tracker=self.tracker,
                )
                self._queue_search_queries(
                    state, [q.model_dump() for q in next_queries.search_queries],
                    allowed_ids=targets,
                )
                if not state["pending_search_queries"]:
                    state["execution"]["status"] = "no_new_queries"
                    break
            if state["execution"]["status"] == "running":
                state["execution"]["status"] = "operational_limit_reached"
        except BudgetExceededError:
            state["execution"]["status"] = "operational_limit_reached"
        except Exception:
            state["execution"]["status"] = "failed"
            raise
        finally:
            state.pop("_new_publications", None)
            state["execution"]["runtime_seconds"] = round(perf_counter() - start_time, 2)
            counts = self.coverage_counts(state)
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
        relevant = [p for p in state["publications"] if (p.get("relevance_score") or 0) >= 3]
        try:
            synthesis = evaluate_assessment(
                plan=ResearchPlan.model_validate(state["plan"]),
                publications=relevant,
                publication_mappings=state["publication_mappings"],
                coverage_counts=state["assessment_results"]["coverage_counts"],
                execution_status=state["execution"]["status"],
                tracker=self.tracker,
            )
            state["assessment_results"].update(synthesis.model_dump())
        except BudgetExceededError:
            state["assessment_results"]["justification"] = (
                "Post-loop assessment skipped: API budget exhausted; coverage counts remain available."
            )
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = Path(__file__).resolve().parents[1] / "reports" / f"literature_report_{timestamp}.txt"
        state["draft_report"] = write_report(state, output_path=output_path)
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

            item = state["pending_search_queries"][0]

            publications = search_openalex(
                query=item["query"],
                max_results=self.max_results_per_query,
                min_citations=self.min_citations,
                year_from=self.year_from,
                year_to=self.year_to,
                tracker=self.tracker,
            )

            state["pending_search_queries"].pop(0)

            state["search_history"].append({
                "query": item["query"],
                "subquestion_id": item["subquestion_id"],
                "subquestion_ids": item.get("subquestion_ids", [item["subquestion_id"]]),
                "iteration": state["execution"]["iteration"],
                "results_count": len(publications),
            })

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
                    "work_type": publication.get("work_type"),
                    "cited_by_count": publication.get("cited_by_count"),
                    "relevance_score": None,
                    "relevance_justification": None,
                    "key_findings": [],
                    "limitations": [],
                })

    def deduplicate_publications(self, state):
        existing_ids = {
            p["publication_id"] for p in state["publications"]
            if p.get("publication_id")
        }
        existing_dois = {
            p["doi"].strip().casefold()
            for p in state["publications"] if p.get("doi")
        }
        unique = []
        for publication in state.get("_new_publications", []):
            publication_id = publication.get("publication_id")
            doi = publication.get("doi")
            doi_key = doi.strip().casefold() if doi else None
            if publication_id and publication_id in existing_ids:
                continue
            if doi_key and doi_key in existing_dois:
                continue
            unique.append(publication)
            if publication_id:
                existing_ids.add(publication_id)
            if doi_key:
                existing_dois.add(doi_key)
        state["publications"].extend(unique)
        state["_new_publications"] = []

    def evaluate_screening(self, state):
        """Screen new publications and maintain mappings for the current plan."""
        batch_size = 4
        subquestions = state["plan"]["subquestions"]
        mappings = state["publication_mappings"]

        for sq in subquestions:
            mappings.setdefault(sq["id"], [])

        assessed = set(state["mapping_assessed_ids"])

        pending = [
            p for p in state["publications"]
            if p["relevance_score"] is None
            or p["publication_id"] not in assessed
        ]

        for start in range(0, len(pending), batch_size):
            batch = pending[start:start + batch_size]

            result = evaluate_screening_batch(
                research_question=state["research_question"],
                subquestions=subquestions,
                publications=batch,
                tracker=self.tracker,
            )

            publications_by_id = {
                p["publication_id"]: p for p in batch
            }

            for item in result.results:
                publication = publications_by_id[item.publication_id]

                publication["relevance_score"] = item.relevance_score
                publication["relevance_justification"] = item.relevance_justification
                publication["key_findings"] = item.key_findings
                publication["limitations"] = item.limitations

                publication_id = item.publication_id

                if item.relevance_score >= 3:
                    for subquestion_id in item.mapped_subquestion_ids:
                        if subquestion_id not in mappings:
                            raise ValueError(f"Unknown mapped subquestion: {subquestion_id}")
                        if publication_id not in mappings[subquestion_id]:
                            mappings[subquestion_id].append(publication_id)

                assessed.add(publication_id)

            # Persist completed batches before another API call.
            state["mapping_assessed_ids"] = sorted(assessed)

        state["publication_mappings"] = select_publications_per_subquestion(
            publications=state["publications"],
            publication_mappings=state["publication_mappings"],
            max_per_subquestion=4,
        )

