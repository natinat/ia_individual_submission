"""Orchestrate preliminary academic literature exploration."""

import copy

from api_usage import APIUsageTracker, BudgetExceededError, UsageLimits
from coverage import calculate_coverage
from openalex_retrieval import retrieve_publications as search_openalex
from planner import ResearchPlan, create_research_plan, revise_research_plan
from relevance_judge import evaluate_relevance as score_relevance
from subquestion_mapping_judge import map_publication_to_subquestions
from sufficiency_judge import evaluate_sufficiency
from report_write import write_report
from datetime import datetime
from pathlib import Path
from time import perf_counter
from time import perf_counter


def run(self, research_question, state):
    start_time = perf_counter()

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

    def run(self, research_question, state):
        start_time = perf_counter()
        state["research_question"] = research_question
        state["execution"]["status"] = "running"
        self.tracker = APIUsageTracker(
            state["execution"],
            UsageLimits(
                max_api_calls=self.max_api_calls,
                max_tokens=self.max_tokens,
            ),
        )

        try:
            if not state["plan"]:
                plan = create_research_plan(
                    research_question, tracker=self.tracker
                )
                state["plan"] = plan.model_dump()
                state["plan_history"].append(copy.deepcopy(state["plan"]))
                self.queue_plan_queries(state)

            while state["execution"]["iteration"] < self.max_iterations:
                self._check_budget()
                if not state["pending_search_queries"]:
                    state["execution"]["status"] = "no_new_queries"
                    break

                state["execution"]["iteration"] += 1
                self.retrieve_publications(state)
                self.deduplicate_publications(state)
                self.evaluate_relevance(state)
                self.map_subquestions(state)

                subquestion_ids = [
                    sq["id"] for sq in state["plan"]["subquestions"]
                ]
                state["coverage_percentage"] = calculate_coverage(
                    subquestion_ids, state["publication_mappings"]
                )

                actions = {}
                for sq in state["plan"]["subquestions"]:
                    self._check_budget()
                    supporting_ids = set(
                        state["publication_mappings"].get(sq["id"], [])
                    )
                    supporting_publications = [
                        p for p in state["publications"]
                        if p["publication_id"] in supporting_ids
                    ]
                    result = evaluate_sufficiency(
                        research_question=research_question,
                        subquestion=sq["question"],
                        coverage_percentage=state["coverage_percentage"],
                        publications=supporting_publications,
                        retrieval_history=str(state["search_history"]),
                        tracker=self.tracker,
                    )
                    state["sufficiency_results"][sq["id"]] = result.model_dump()
                    actions[sq["id"]] = result

                if actions and all(
                    result.recommended_action == "stop"
                    for result in actions.values()
                ):
                    state["execution"]["status"] = "evidence_sufficient"
                    break

                if any(
                    result.recommended_action == "revise_plan"
                    for result in actions.values()
                ):
                    self.handle_plan_revision(state, actions)
                else:
                    self.handle_search_refinement(state, actions)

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
            # Transient retrieval data is not part of ResearchState.
            state.pop("_new_publications", None)
             # Record total research execution time
            state["execution"]["runtime_seconds"] = round(
                perf_counter() - start_time, 2
            )

       # Generate the academic report
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = Path("reports") / f"literature_report_{timestamp}.txt"

        state["draft_report"] = write_report(
            state,
            output_path=output_path
        )

        return state

    def queue_plan_queries(self, state):
        seen = {
            self._query_key(record["query"])
            for record in state["search_history"]
        }
        seen.update(
            self._query_key(item["query"])
            for item in state["pending_search_queries"]
        )
        for sq in state["plan"]["subquestions"]:
            for query in sq["search_queries"]:
                key = self._query_key(query)
                if key and key not in seen:
                    state["pending_search_queries"].append({
                        "query": query.strip(),
                        "subquestion_id": sq["id"],
                    })
                    seen.add(key)

    def retrieve_publications(self, state):
        """Retrieve one pending query per iteration, leaving others queued."""
        state["_new_publications"] = []
        if not state["pending_search_queries"]:
            return

        self._check_budget()
        item = state["pending_search_queries"][0]

        # Count the attempted OpenAlex request, even if it fails.
        self.tracker.record_openalex_call()
        publications = search_openalex(
            query=item["query"],
            max_results=self.max_results_per_query,
        )
        state["pending_search_queries"].pop(0)
        state["search_history"].append({
            "query": item["query"],
            "subquestion_id": item["subquestion_id"],
            "iteration": state["execution"]["iteration"],
            "results_count": len(publications),
        })

        for publication in publications:
            authors = publication.get("authors", [])
            if isinstance(authors, str):
                authors = [
                    author.strip() for author in authors.split(";")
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

    def evaluate_relevance(self, state):
        for publication in state["publications"]:
            if publication["relevance_score"] is not None:
                continue
            result = score_relevance(
                research_question=state["research_question"],
                title=publication["title"],
                abstract=publication["abstract"],
                tracker=self.tracker,
            )
            publication["relevance_score"] = result.score
            publication["relevance_justification"] = result.justification

    def map_subquestions(self, state):
        subquestions = state["plan"]["subquestions"]
        mappings = state["publication_mappings"]
        for sq in subquestions:
            mappings.setdefault(sq["id"], [])

        assessed = set(state["mapping_assessed_ids"])
        for publication in state["publications"]:
            if publication["relevance_score"] is None:
                continue
            if publication["relevance_score"] < 3:
                continue
            publication_id = publication["publication_id"]
            if publication_id in assessed:
                continue
            result = map_publication_to_subquestions(
                research_question=state["research_question"],
                subquestions=subquestions,
                publication=publication,
                tracker=self.tracker,
            )
            for subquestion_id in result.mapped_subquestion_ids:
                if publication_id not in mappings[subquestion_id]:
                    mappings[subquestion_id].append(publication_id)
            assessed.add(publication_id)
            # Persist progress even if the next call exceeds the budget.
            state["mapping_assessed_ids"] = sorted(assessed)

    def handle_search_refinement(self, state, actions):
        seen = {
            self._query_key(record["query"])
            for record in state["search_history"]
        }
        seen.update(
            self._query_key(item["query"])
            for item in state["pending_search_queries"]
        )
        for subquestion_id, result in actions.items():
            if result.recommended_action != "refine_search":
                continue
            for query in result.suggested_search_queries:
                key = self._query_key(query)
                if key and key not in seen:
                    state["pending_search_queries"].append({
                        "query": query.strip(),
                        "subquestion_id": subquestion_id,
                    })
                    seen.add(key)

    def handle_plan_revision(self, state, actions):
        reasons = []
        for subquestion_id, result in actions.items():
            if result.recommended_action == "revise_plan":
                reasons.append(
                    f"Subquestion {subquestion_id}: {result.action_reasoning}\n"
                    f"Suggested revision: {result.suggested_subquestion_revision}"
                )
        evidence = [
            p for p in state["publications"]
            if p["relevance_score"] is not None and p["relevance_score"] >= 3
        ]
        revision = revise_research_plan(
            current_plan=ResearchPlan.model_validate(state["plan"]),
            evidence=evidence,
            revision_reason="\n\n".join(reasons),
            tracker=self.tracker,
        )
        if revision.action == "no_change":
            # Search only where a judge actually requested refinement.
            self.handle_search_refinement(state, actions)
            return

        existing = state["plan"]["subquestions"]
        existing_ids = {sq["id"] for sq in existing}
        target_ids = set(revision.target_subquestion_ids)
        proposed = [sq.model_dump() for sq in revision.proposed_subquestions]
        if not target_ids.issubset(existing_ids):
            raise ValueError("Plan revision refers to unknown subquestion IDs")
        if not proposed:
            raise ValueError("Plan revision has no proposed subquestions")

        if revision.action == "add":
            if target_ids:
                raise ValueError("Add action cannot target existing subquestions")
            updated = existing + proposed
        elif revision.action in ("replace", "split"):
            if not target_ids:
                raise ValueError("Replace/split requires target subquestion IDs")
            updated = [sq for sq in existing if sq["id"] not in target_ids] + proposed
        else:
            raise ValueError(f"Unexpected plan action: {revision.action}")

        updated_ids = [sq["id"] for sq in updated]
        if len(updated_ids) != len(set(updated_ids)):
            raise ValueError("Plan revision produced duplicate subquestion IDs")

        state["plan"]["subquestions"] = updated
        state["plan_history"].append(copy.deepcopy(state["plan"]))
        state["publication_mappings"] = {}
        state["mapping_assessed_ids"] = []
        state["sufficiency_results"] = {}
        state["coverage_percentage"] = 0.0
        state["pending_search_queries"] = [
            item for item in state["pending_search_queries"]
            if item["subquestion_id"] in set(updated_ids)
        ]
        self.queue_plan_queries(state)
        # Do not remap here: mapping will run in the next iteration.
        # If no new queries exist, the controller reports no_new_queries.
