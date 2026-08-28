# `prompt_lab/variants/structured.py` — Variant 2

> Diagram: [flows.md — Variant 2](../../flows.md#variant-2--structured)

## Purpose

Same prompt as naive, but the response is mechanically constrained to the
`Lesson` schema, validated, and retried once if validation fails.

## What it does

1. Sends the same kind of prompt as naive, but passes
   `Lesson.model_json_schema()` as `format` — Ollama is now decode-time
   restricted to emit matching JSON.
2. Validates the response with `Lesson.model_validate_json(...)`.
3. **If validation fails (FR6):** makes exactly one retry call. The retry
   prompt is the original conversation plus the model's failed response
   plus the actual `pydantic.ValidationError` text, with an instruction to
   fix it. This is deliberately not "just try again" — the model sees
   specifically what it got wrong.
4. Sums tokens and latency across both calls (if a retry happened) and
   returns one `VariantResult`, with `retried=True` if the first attempt
   failed regardless of whether the retry then succeeded.

## Why the retry is exactly one, not a loop

Per REQUIREMENTS.md FR6: "Structured-output failures must trigger exactly
one retry... and the outcome of the retry must also be logged." This is
intentional — the point of the experiment is to measure how often one
schema-aware retry is enough, not to paper over failures with unbounded
retries.

## Related requirements

FR2 (validate every response against the `Lesson` model), FR6 (exactly one
retry with the validation error appended to the prompt, outcome logged).
