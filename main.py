from shared_state import ResearchState
from controller import ResearchController
from pathlib import Path
from input_parser import parse_research_input

print("""
Welcome to the Academic Research Agent!

Please share your research question.

You can also optionally specify:
- Minimum citation count
- Publication year range

By default, the agent includes publications with 0 citations or more,
with no restrictions on publication year.
""")

user_request = input("> ").strip()

if not user_request:
    raise ValueError("Please provide a research question.")

research_question = user_request

parsed_input = parse_research_input(user_request)

research_question = parsed_input.research_question
min_citations = parsed_input.min_citations
year_from = parsed_input.year_from
year_to = parsed_input.year_to

print("\nInterpreted research request:")
print(parsed_input.model_dump_json(indent=2))

state = ResearchState(
    research_question=research_question
).model_dump()

#controller = ResearchController()
controller = ResearchController(
    max_iterations=3,
    max_api_calls=30,
    max_tokens=60000,
    max_results_per_query=3,
)

result = controller.run(
    research_question=research_question,
    state=state,
    min_citations=parsed_input.min_citations,
    year_from=parsed_input.year_from,
    year_to=parsed_input.year_to,
)

# Validate the final state
validated_state = ResearchState.model_validate(result)

Path("output.json").write_text(
    validated_state.model_dump_json(indent=2),
    encoding="utf-8"
)

Path("output.txt").write_text(
    validated_state.model_dump_json(indent=2),
    encoding="utf-8"
)

print("output.json:", Path("output.json").resolve())
print("output.txt:", Path("output.txt").resolve())
print(validated_state.model_dump_json(indent=2))
