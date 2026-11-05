from shared_state import ResearchState
from controller import ResearchController
from pathlib import Path

research_question = (
    "How can intelligent agents improve academic literature exploration?"
)

state = ResearchState(
    research_question=research_question
).model_dump()

#controller = ResearchController()
controller = ResearchController(
    max_iterations=1,
    max_api_calls=12,
    max_tokens=8000,
    max_results_per_query=2,
)

result = controller.run(
    research_question=research_question,
    state=state,
)

# Validate the final state
validated_state = ResearchState.model_validate(result)

Path("output.json").write_text(
    validated_state.model_dump_json(indent=2),
    encoding="utf-8"
)

print(validated_state.model_dump_json(indent=2))