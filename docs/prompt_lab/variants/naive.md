# `prompt_lab/variants/naive.py` — Variant 1

> Diagram: [flows.md — Variant 1](../../flows.md#variant-1--naive)

## Purpose

The baseline every other variant is measured against. One free-text
prompt, no schema, no retry, no chaining.

## What it does

1. Formats one prompt asking for a title, vocab list, dialogue, and quiz —
   "format it however you think is clearest."
2. Makes exactly one `client.chat()` call with no `format` argument.
3. Returns a `VariantResult` with `schema_valid=None` (a schema was never
   attempted, so validity isn't a meaningful question here) and
   `raw_output` set to whatever text came back.

## Why it exists

This variant is deliberately the "worst" option — its point is to make the
downstream parsing problem visible. Its output might have a title, might
not; might order sections consistently, might not. Nothing after this
variant can reliably do `lesson.vocab` — you'd have to string-parse
free text, which is the whole thing the other two variants exist to avoid.

## Related requirements

FR1 (accept topic + CEFR level, generate via each variant). This is the
simplest possible implementation of that requirement — it's what the
structured and chained variants are contrasted against in `report.py`'s
comparison table.
