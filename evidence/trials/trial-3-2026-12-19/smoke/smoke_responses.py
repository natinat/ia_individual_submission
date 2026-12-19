"""Trial smoke call 1: one Responses API call made exactly as the judges make it.

Same SDK method (client.responses.parse), model, temperature and reasoning
setting as agent/planner.py, agent/screening_judge.py and
agent/assessment_judge.py, through the shared call_llm, so the usage ledger
records it the same way. A tiny strict structured-output schema. No output
cap, as for the planner and screening calls.

Run from the repository root: PYTHONPATH=. .venv/bin/python <this file>
"""
import json
from pathlib import Path
import time

from dotenv import load_dotenv
from openai import OpenAI
import openai
from pydantic import BaseModel, ConfigDict

from agent.api_usage import DEFAULT_MODEL, REASONING, APIUsageTracker, UsageLimits, call_llm

# Run from the repository root, so this is the repository's .env.
load_dotenv(Path.cwd() / ".env")


class SmokeAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str
    is_even: bool


messages = [{"role": "system", "content": "Answer in the required JSON format."},
            {"role": "user", "content": "Is 4 an even number? Put the word 'four' in answer."}]
execution = {"api_calls": 0, "tokens_used": 0}
tracker = APIUsageTracker(execution, UsageLimits())
result = {"call": "responses.parse", "model": DEFAULT_MODEL, "temperature": 0, "reasoning": REASONING,
          "openai_sdk": openai.__version__, "schema": SmokeAnswer.model_json_schema()}
started = time.perf_counter()
try:
    # The tracker accepts only known component names, so the smoke call is
    # recorded as "screening", an uncapped Responses call like this one.
    response = call_llm(tracker, "screening", OpenAI(max_retries=0, timeout=120).responses.parse,
                        model=DEFAULT_MODEL, input=messages, text_format=SmokeAnswer,
                        temperature=0, reasoning=REASONING)
    result.update(accepted=True, response_status=getattr(response, "status", None),
                  incomplete_details=str(getattr(response, "incomplete_details", None)),
                  parsed=response.output_parsed.model_dump() if response.output_parsed else None)
except Exception as error:  # Record the full error; parameters are not changed here (ADR-005).
    result.update(accepted=False, error_type=type(error).__name__, error_message=str(error),
                  http_status=getattr(error, "status_code", None))
result["wall_seconds"] = round(time.perf_counter() - started, 3)
result["ledger"] = tracker.ledger
print(json.dumps(result, indent=2, default=str))
