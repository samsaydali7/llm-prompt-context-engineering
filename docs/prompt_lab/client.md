# `prompt_lab/client.py`

## Purpose

The single point of contact with the local LLM. Every variant calls this
module instead of talking to Ollama directly, so the sequential/RAM
constraint and the token/latency measurement only need to be implemented
once.

## What it does

- Reads `OLLAMA_HOST` (default `http://localhost:11434`) and
  `PROMPT_LAB_MODEL` (default `llama3.2:3b`) from the environment / `.env`.
- Exposes one function, `chat(messages, *, model=..., format=None)`, which
  wraps `ollama.Client.chat(...)`.
- Times the call with `time.monotonic()` and reads token counts straight
  from Ollama's response (`prompt_eval_count` → input tokens,
  `eval_count` → output tokens).
- Returns everything a variant needs to log, bundled into one
  `LLMResponse` dataclass: `text`, `input_tokens`, `output_tokens`,
  `latency_s`.

## The `format` argument

When a variant passes `format=<PydanticModel>.model_json_schema()`, Ollama
mechanically constrains decoding so the output matches that JSON Schema.
This is what variant 2 (structured) and variant 3 (chained) rely on — it's
not "ask nicely for JSON," it's a decode-time constraint. Variant 1 (naive)
never passes `format`, which is exactly why its output is unpredictable.

## The sequential/RAM contract

This is the one file with a hard rule attached to it: **never call `chat()`
concurrently.** Ollama keeps the served model resident in RAM, and
overlapping calls — or running two variants at once — risks two model loads
competing for memory on one machine. `runner.py`'s plain nested `for` loop
is what actually enforces this at the call-site level; this module's job is
to stay simple enough (one blocking call in, one result out) that nothing
downstream is tempted to wrap it in `asyncio.gather` or a thread pool.

## Related requirements

FR4 (log input/output tokens and latency for every run) is implemented
almost entirely here — every variant just forwards the numbers this module
already measured.
