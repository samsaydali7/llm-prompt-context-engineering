# `report.py`

## Purpose

Reads `results/results.jsonl` and prints a comparison table across all 3
variants — the artifact FR5 asks for.

## What it does

1. `load_results(path)` — reads the JSONL file into a list of dicts, one
   per logged run.
2. `summarize(rows)` — groups rows by `variant`, then for each variant
   computes:
   - `runs` — row count
   - `avg_input_tokens`, `avg_output_tokens` — simple means
   - `avg_latency_s` — simple mean
   - `schema_validity_pct` — `valid / applicable * 100`, where
     `applicable` excludes naive's `schema_valid=None` rows rather than
     counting them as failures (naive never attempts a schema — see
     [prompt_lab/results.md](prompt_lab/results.md))
   - `retries` — count of rows where `retried` is true (only ever nonzero
     for the structured variant)
3. `print_table(table)` — a dependency-free, hand-rolled fixed-width table
   printer (no `pandas` required, though `pip install -e .[report]` adds
   it as an optional extra if you'd rather post-process with a DataFrame).

## Usage

```bash
python report.py                       # reads results/results.jsonl
python report.py path/to/other.jsonl   # or point it at a different file
```

Exits with a clear message (not a traceback) if the results file doesn't
exist yet or is empty.

## What the numbers are expected to show

Per REQUIREMENTS.md's Definition of Done: naive has the lowest (trivially
absent) schema-validity; structured has near-100% validity after its one
retry; chained has the highest token cost (it makes 4 calls, each with its
own prompt overhead) but is expected to have the most consistent
quiz-vocab alignment, which this report doesn't score automatically — that
part is manual, by design (see REQUIREMENTS.md's Out of Scope section).

## Related requirements

FR5 in full: "A `report.py` script reads `results.jsonl` and prints/exports
a comparison table across all 3 variants (aggregated across ≥10 topic/level
combinations)."
