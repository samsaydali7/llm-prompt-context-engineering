# `prompt_lab/cli.py`

## Purpose

The command-line entrypoint (`prompt-lab`) that turns `runner.run_all(...)`
into something you can actually invoke from a terminal, per REQUIREMENTS.md's
"runs fully from the CLI, no persistent server or database."

## Commands

`prompt-lab run` is the only command, with these options:

| Option | Meaning |
|---|---|
| `--all` | Run all 10 topics × all 3 variants (the full experiment) |
| `--topic TEXT` + `--level TEXT` | Run one topic/level pair instead of the full set |
| `--variant {naive,structured,chained}` | Restrict to one variant instead of all three |

`--all` and `--topic`/`--level` are mutually exclusive in practice — you
must pass one or the other, or the CLI raises a `click.UsageError`.

## How it's wired to the rest of the project

`cli.py` doesn't contain any LLM or logging logic itself — it just builds
the `topics` list and `variants` dict `runner.run_all(...)` expects, based
on the flags, and calls it. All the actual work (sequencing, timing,
validation, logging) lives in `runner.py` and the `variants/` modules; this
file is intentionally thin.

## Related requirements

The non-functional requirement "runs fully from the CLI with no persistent
server or database," and REQUIREMENTS.md's Definition of Done item:
"Running `prompt-lab run --all` produces `results.jsonl` with ≥30 rows."
