"""Variant 2 — structured. Same prompt as naive, but the response is
constrained to the `Lesson` schema and validated. Exactly one retry on
failure, with the validation error appended to the prompt (FR6).
"""

from __future__ import annotations

from pydantic import ValidationError

from prompt_lab.client import chat
from prompt_lab.models import Lesson
from prompt_lab.results import VariantResult

PROMPT = """Write a {level}-level language lesson about "{topic}".
Respond with JSON matching this structure: a title, a vocab list (each with
word, translation, example), a dialogue (list of speaker/text turns), and a
quiz (list of question/options/answer)."""


def run_structured(topic: str, level: str) -> VariantResult:
    schema = Lesson.model_json_schema()
    messages = [{"role": "user", "content": PROMPT.format(topic=topic, level=level)}]

    resp = chat(messages, format=schema)
    total_in, total_out, total_latency = resp.input_tokens, resp.output_tokens, resp.latency_s
    raw = resp.text
    retried = False

    schema_valid = _validates(raw)

    if not schema_valid:
        retried = True
        error = _validation_error(raw)
        retry_messages = messages + [
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": f"That response failed schema validation:\n{error}\n"
                "Fix it and respond with valid JSON only, matching the same structure.",
            },
        ]
        resp2 = chat(retry_messages, format=schema)
        total_in += resp2.input_tokens
        total_out += resp2.output_tokens
        total_latency += resp2.latency_s
        raw = resp2.text
        schema_valid = _validates(raw)

    return VariantResult(
        variant="structured",
        topic=topic,
        level=level,
        input_tokens=total_in,
        output_tokens=total_out,
        latency_s=total_latency,
        schema_valid=schema_valid,
        retried=retried,
        raw_output=raw,
    )


def _validates(raw: str) -> bool:
    try:
        Lesson.model_validate_json(raw)
        return True
    except ValidationError:
        return False


def _validation_error(raw: str) -> str:
    try:
        Lesson.model_validate_json(raw)
        return ""
    except ValidationError as e:
        return str(e)
