"""Thin wrapper around a local Ollama model.

Everything in this project is local-only and strictly sequential: only one
`chat()` call is ever in flight at a time, across all variants and all
topics. That's not an optimization, it's a hard requirement — Ollama keeps
the served model resident in RAM, and overlapping calls (or running two
variants concurrently) risks two model loads competing for memory on one
machine. Don't wrap calls to this module in asyncio.gather, a thread pool,
or a process pool.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

import ollama
from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
DEFAULT_MODEL = os.environ.get("PROMPT_LAB_MODEL", "llama3.2:3b")

_client = ollama.Client(host=OLLAMA_HOST)


@dataclass
class LLMResponse:
    text: str
    input_tokens: int
    output_tokens: int
    latency_s: float


def chat(
    messages: list[dict[str, str]],
    *,
    model: str = DEFAULT_MODEL,
    format: dict[str, Any] | None = None,
) -> LLMResponse:
    """One blocking call to the local model. Call these one at a time.

    `format`, when given, should be `<PydanticModel>.model_json_schema()` —
    Ollama then mechanically constrains decoding to match that shape.
    """
    start = time.monotonic()
    resp = _client.chat(model=model, messages=messages, format=format)
    latency_s = time.monotonic() - start

    return LLMResponse(
        text=resp["message"]["content"],
        input_tokens=resp.get("prompt_eval_count", 0),
        output_tokens=resp.get("eval_count", 0),
        latency_s=latency_s,
    )
