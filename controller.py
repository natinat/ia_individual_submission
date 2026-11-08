"""Orchestrate preliminary academic literature exploration."""

import copy

from api_usage import APIUsageTracker, BudgetExceededError, UsageLimits
from coverage import calculate_coverage
from openalex_retrieval import retrieve_publications as search_openalex
from planner import ResearchPlan, create_research_plan, revise_research_plan
from screening_judge import evaluate_screening_batch
from assessment_judge import evaluate_assessment
from report_write import write_report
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

    
    def run(
        self,
        research_question,
        state,
        min_citations=0,
        year_from=None,
        year_to=None,
    ):
        # Validate optional publication filters
        if type(min_citations) is not int or min_citations < 0:
            raise ValueError("min_citations must be a non-negative integer.")

        if year_from is not None and type(year_from) is not int:
            raise ValueError("year_from must be an integer or None.")

        if year_to is not None and type(year_to) is not int:
            raise ValueError("year_to must be an integer or None.")

        if (
            year_from is not None
            and year_to is not None
            and year_from > year_to
        ):
            raise ValueError("year_from cannot exceed year_to.")

        # Store filters for use during retrieval
        self.min_citations = min_citations
        self.year_from = year_from
        self.year_to = year_to

        # Initialise execution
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
                self.evaluate_screening(state)

                subquestion_ids = [
                    sq["id"] for sq in state["plan"]["subquestions"]
                ]
                state["coverage_percentage"] = calculate_coverage(
                    subquestion_ids, state["publication_mappings"]
                )

                
                assessment = evaluate_assessment(
                    plan=ResearchPlan.model_validate(state["plan"]),
                    publications=[
                        p for p in state["publications"]
                        if (p.get("relevance_score") or 0) >= 3
                    ],
                    publication_mappings=state["publication_mappings"],
                    search_history=state["search_history"],
                    tracker=self.tracker,
                )

                state["assessment_results"] = assessment.model_dump()

                # The assessment combines deterministic coverage with LLM suggestions.
                # Plan expansion and search refinement can both be required.
                if assessment.decision == "stop":
                    state["execution"]["status"] = "coverage_satisfied"
                    break

                if assessment.decision == "revise_plan":
                    self.handle_plan_revision(state, assessment)

                self.handle_search_refinement(state, assessment)

                # Recalculate coverage after potential changes
                state["coverage_percentage"] = calculate_coverage(
                    subquestions=[
                        sq["id"] for sq in state["plan"]["subquestions"]
                    ],
                    publication_mappings=state["publication_mappings"],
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
        """Retrieve up to two pending queries per iteration."""
        state["_new_publications"] = []

        max_queries_per_iteration = 2

        for _ in range(max_queries_per_iteration):
            if not state["pending_search_queries"]:
                break

            self._check_budget()

            item = state["pending_search_queries"][0]

            # Count the attempted OpenAlex request, even if it fails.
            self.tracker.record_openalex_call()

            publications = search_openalex(
                query=item["query"],
                max_results=self.max_results_per_query,
                min_citations=self.min_citations,
                year_from=self.year_from,
                year_to=self.year_to,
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

    def handle_search_refinement(self, state, assessment):
        """Queue suggested searches only for subquestions below coverage threshold."""
        seen = {
            self._query_key(record["query"])
            for record in state["search_history"]
        }
        seen.update(
            self._query_key(item["query"])
            for item in state["pending_search_queries"]
        )
        valid_ids = {sq["id"] for sq in state["plan"]["subquestions"]}
        needed = set(assessment.subquestions_needing_search)

        # Drop outstanding searches for subquestions already meeting coverage.
        state["pending_search_queries"] = [
            item for item in state["pending_search_queries"]
            if item["subquestion_id"] in needed
            or item["subquestion_id"] not in assessment.coverage_counts
        ]
        for refinement in assessment.suggested_search_queries:
            if refinement.subquestion_id not in needed:
                raise ValueError("Refinement requested for a covered subquestion")
            if refinement.subquestion_id not in valid_ids:
                raise ValueError("Refinement requested for an unknown subquestion")
            for query in refinement.suggested_search_queries:
                key = self._query_key(query)
                if key and key not in seen:
                    state["pending_search_queries"].append({
                        "query": query.strip(),
                        "subquestion_id": refinement.subquestion_id,
                    })
                    seen.add(key)

    def handle_plan_revision(self, state, assessment):
        """Add new questions without clearing earlier mappings or rescreening all papers."""
        proposals = assessment.proposed_subquestions
        if not proposals:
            return

        existing = state["plan"]["subquestions"]
        existing_ids = {sq["id"] for sq in existing}
        evidence = [
            p for p in state["publications"]
            if (p.get("relevance_score") or 0) >= 3
        ]
        reasons = [assessment.justification] + [
            f"{p.question}: {p.justification}" for p in proposals
        ]
        # The planner supplies valid IDs and initial search queries.
        revision = revise_research_plan(
            current_plan=ResearchPlan.model_validate(state["plan"]),
            evidence=evidence,
            revision_reason="\\n\\n".join(reasons),
            tracker=self.tracker,
        )
        if revision.action == "no_change":
            return
        if revision.action != "add" or revision.target_subquestion_ids:
            raise ValueError(
                "Only additive plan revisions are supported; existing questions "
                "and their evidence must be preserved."
            )

        additions = [sq.model_dump() for sq in revision.proposed_subquestions]
        if not additions:
            raise ValueError("Add revision contains no subquestions")
        new_ids = [sq["id"] for sq in additions]
        if len(new_ids) != len(set(new_ids)) or set(new_ids) & existing_ids:
            raise ValueError("Plan revision produced duplicate subquestion IDs")

        state["plan"]["subquestions"].extend(additions)
        state["plan_history"].append(copy.deepcopy(state["plan"]))
        for sqid in new_ids:
            state["publication_mappings"][sqid] = []

        # Map retained screened-in papers against ONLY the new questions.
        # Preserve original scores, findings and all existing mappings.
        new_subquestions = additions
        for start in range(0, len(evidence), 4):
            batch = evidence[start:start + 4]
            result = evaluate_screening_batch(
                research_question=state["research_question"],
                subquestions=new_subquestions,
                publications=batch,
                tracker=self.tracker,
            )
            for item in result.results:
                if item.relevance_score < 3:
                    continue  # Original relevance decisions remain authoritative.
                for sqid in item.mapped_subquestion_ids:
                    if sqid not in new_ids:
                        raise ValueError("Unexpected subquestion mapping")
                    if item.publication_id not in state["publication_mappings"][sqid]:
                        state["publication_mappings"][sqid].append(item.publication_id)

        self.queue_queries_for_subquestions(state, new_ids)

    def queue_queries_for_subquestions(self, state, subquestion_ids):
        """Queue initial queries for newly added questions only."""
        wanted = set(subquestion_ids)
        seen = {
            self._query_key(record["query"])
            for record in state["search_history"]
        }
        seen.update(
            self._query_key(item["query"])
            for item in state["pending_search_queries"]
        )
        for sq in state["plan"]["subquestions"]:
            if sq["id"] not in wanted:
                continue
            for query in sq["search_queries"]:
                key = self._query_key(query)
                if key and key not in seen:
                    state["pending_search_queries"].append({
                        "query": query.strip(),
                        "subquestion_id": sq["id"],
                    })
                    seen.add(key)
