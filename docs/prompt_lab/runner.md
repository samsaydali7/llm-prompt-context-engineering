# `prompt_lab/runner.py`

## Purpose

Runs the three variants over a fixed set of topic/level combinations and
appends one JSON line per run to `results/results.jsonl` (FR4, FR5).

## What it does

- Defines `TOPICS`: 10 `(topic, level)` pairs spanning A1–B2, per
  REQUIREMENTS.md FR5's "≥10 topic/level combinations."
- Defines `VARIANTS`: a `{name: function}` map to `run_naive`,
  `run_structured`, `run_chained`.
- `run_all(topics, variants, results_path)` is two plain, nested `for`
  loops — topics on the outside, variants on the inside — that call each
  variant function, print a one-line progress message, and append the
  resulting `VariantResult` (via `dataclasses.asdict` + a `timestamp`) as
  one JSON line to `results.jsonl`.

## Why it's a plain nested `for` loop and not `asyncio`/threads

This is the actual enforcement point for the project's RAM constraint (see
[client.md](client.md)). Topics and variants run strictly one after
another — never concurrently — so only one Ollama call is ever in flight
and only one local model stays resident in RAM. The file's own docstring
says this explicitly so it doesn't get "optimized" into something
concurrent later.

## Output format

Append-only JSONL (`results/results.jsonl`) — one call to `--all` doesn't
overwrite a previous run's rows, they accumulate. `report.py` reads this
same file back in.

## Related requirements

FR4 (record variant, topic, level, tokens, latency, schema-validity per
run), FR5 ("aggregated across ≥10 topic/level combinations" — `TOPICS`
supplies exactly that), and the non-functional requirement that a full run
(10 topics × 3 variants) complete in under 5 minutes.
