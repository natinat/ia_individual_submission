"""Trial smoke call 2: one Chat Completions call made exactly as the input parser makes it.

Same SDK method (client.beta.chat.completions.parse), model, temperature and
reasoning_effort as agent/input_parser.py, with a tiny strict structured-output
schema, recorded in the usage ledger the same way (tracker.record).

Run from the repository root: PYTHONPATH=. .venv/bin/python <this file>
"""
import json
from pathlib import Path
import time

from dotenv import load_dotenv
from openai import OpenAI
import openai
from pydantic import BaseModel, ConfigDict

from agent.api_usage import DEFAULT_MODEL, REASONING_EFFORT, APIUsageTracker, UsageLimits, request_bytes

# Run from the repository root, so this is the repository's .env.
load_dotenv(Path.cwd() / ".env")


class SmokeAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str
    is_even: bool


messages = [{"role": "system", "content": "Answer in the required JSON format."},
            {"role": "user", "content": "Is 4 an even number? Put the word 'four' in answer."}]
# Recorded as "input_parser", the component this call stands in for.
execution = {"api_calls": 0, "tokens_used": 0}
tracker = APIUsageTracker(execution, UsageLimits())
result = {"call": "beta.chat.completions.parse", "model": DEFAULT_MODEL, "temperature": 0,
          "reasoning_effort": REASONING_EFFORT, "openai_sdk": openai.__version__,
          "schema": SmokeAnswer.model_json_schema()}
# The SDK reads the key from the environment, which is where the input
# parser's client takes it from too.
client = OpenAI(max_retries=0, timeout=120)
started = time.perf_counter()
try:
    response = client.beta.chat.completions.parse(model=DEFAULT_MODEL, messages=messages,
                                                  response_format=SmokeAnswer, temperature=0,
                                                  reasoning_effort=REASONING_EFFORT)
    latency = time.perf_counter() - started
    tracker.record("input_parser", model=DEFAULT_MODEL, latency_seconds=latency,
                   usage=getattr(response, "usage", None),
                   request_bytes=request_bytes(messages, SmokeAnswer), budgeted=False)
    message = response.choices[0].message
    result.update(accepted=True, finish_reason=response.choices[0].finish_reason,
                  refusal=message.refusal,
                  parsed=message.parsed.model_dump() if message.parsed else None)
except Exception as error:  # Record the full error; parameters are not changed here (ADR-005).
    tracker.record("input_parser", model=DEFAULT_MODEL, status=type(error).__name__,
                   latency_seconds=time.perf_counter() - started,
                   request_bytes=request_bytes(messages, SmokeAnswer), budgeted=False)
    result.update(accepted=False, error_type=type(error).__name__, error_message=str(error),
                  http_status=getattr(error, "status_code", None))
result["wall_seconds"] = round(time.perf_counter() - started, 3)
result["ledger"] = tracker.ledger
print(json.dumps(result, indent=2, default=str))
