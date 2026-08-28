"""Variant 1 — naive. One free-text prompt, no schema, no retry.

This is the baseline every other variant is measured against. Its output is
whatever shape the model feels like giving you.
"""

from __future__ import annotations

from prompt_lab.client import chat
from prompt_lab.results import VariantResult

PROMPT = """Write a {level}-level language lesson about "{topic}".
Include a title, a vocabulary list, a short dialogue, and a quiz.
Format it however you think is clearest."""


def run_naive(topic: str, level: str) -> VariantResult:
    prompt = PROMPT.format(topic=topic, level=level)
    resp = chat([{"role": "user", "content": prompt}])

    return VariantResult(
        variant="naive",
        topic=topic,
        level=level,
        input_tokens=resp.input_tokens,
        output_tokens=resp.output_tokens,
        latency_s=resp.latency_s,
        schema_valid=None,  # naive never attempts a schema
        raw_output=resp.text,
    )
