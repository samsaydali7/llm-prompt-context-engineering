# Component docs

Docs are laid out under `docs/` in the same folder structure as the code
they document — `docs/prompt_lab/...` mirrors the `prompt_lab/` package,
`docs/report.md` mirrors the root-level `report.py`:

| Doc | Component | What it's responsible for |
|---|---|---|
| [prompt_lab/models.md](prompt_lab/models.md) | `prompt_lab/models.py` | The `Lesson` Pydantic schema + chain-step schemas |
| [prompt_lab/client.md](prompt_lab/client.md) | `prompt_lab/client.py` | The one place that talks to Ollama; sequential-call contract |
| [prompt_lab/results.md](prompt_lab/results.md) | `prompt_lab/results.py` | The `VariantResult` row shape everything logs |
| [prompt_lab/variants/naive.md](prompt_lab/variants/naive.md) | `prompt_lab/variants/naive.py` | Variant 1 — one free-text prompt |
| [prompt_lab/variants/structured.md](prompt_lab/variants/structured.md) | `prompt_lab/variants/structured.py` | Variant 2 — schema-constrained + one retry |
| [prompt_lab/variants/chained.md](prompt_lab/variants/chained.md) | `prompt_lab/variants/chained.py` | Variant 3 — 4 sequential schema-constrained calls |
| [prompt_lab/runner.md](prompt_lab/runner.md) | `prompt_lab/runner.py` | Runs all topics x variants, sequentially, logs to `results.jsonl` |
| [prompt_lab/cli.md](prompt_lab/cli.md) | `prompt_lab/cli.py` | The `prompt-lab` command-line entrypoint |
| [report.md](report.md) | `report.py` | Reads `results.jsonl`, prints the comparison table |

`flows.md` (the variant diagrams) is the one exception — it covers all
three variants at once, so it stays at the `docs/` root rather than living
under `prompt_lab/variants/`.

For a visual, step-by-step trace of what actually happens generating one
lesson under each variant, see [flows.md](flows.md).

For the *why* behind this design (the three-levels-of-prompting theory, the
architecture diagrams), see [../SPEC.md](../SPEC.md). For what's required
vs. out of scope, see [../REQUIREMENTS.md](../REQUIREMENTS.md).
