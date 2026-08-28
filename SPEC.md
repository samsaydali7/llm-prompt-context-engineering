# prompt-lab — SPEC

## 1. Overview

A side-by-side experiment harness that generates the **same** language-learning lesson three different ways — naive single-shot prompting, schema-constrained structured output, and a decomposed multi-step chain — then measures the difference in quality, token cost, and reliability. The point isn't the lesson generator; it's proving, with numbers, *why* prompt structure and decomposition matter.

## 2. Theory Primer

### 2.1 Three levels of prompting maturity

```mermaid
flowchart TB
    subgraph L1["Level 1 — Monolithic Prompt"]
        A1["One prompt:\n'Write a beginner Spanish\nlesson about ordering food'"] --> A2["Free-text blob\n(unpredictable shape,\nhard to parse/reuse)"]
    end

    subgraph L2["Level 2 — Structured Output"]
        B1["Same prompt +\nJSON Schema constraint"] --> B2["Guaranteed shape:\n{title, vocab[], dialogue[],\nquiz[]}"]
    end

    subgraph L3["Level 3 — Decomposed Chain"]
        C1["Step 1: Outline generator\n(topics, difficulty, CEFR level)"] --> C2["Step 2: Section writer\n(one call per section,\nsmaller context)"]
        C2 --> C3["Step 3: Quiz generator\n(grounded in Step 2 output)"]
        C3 --> C4["Step 4: Self-check pass\n(does quiz match vocab used?)"]
    end
```

The core lesson: **as you move right, you trade raw simplicity for reliability, composability, and testability** — at the cost of more calls (latency, tokens). This project makes that tradeoff visible instead of theoretical.

### 2.2 What "structured output" actually constrains

Structured output isn't about asking nicely for JSON — it's about giving the model (or the decoding process) a schema it is mechanically restricted to follow, so downstream code never has to defensively parse free text.

```mermaid
sequenceDiagram
    participant App
    participant LLM
    App->>LLM: prompt + JSON Schema (Pydantic model)
    LLM-->>App: raw text response
    App->>App: validate against schema
    alt valid
        App->>App: parse into typed object, continue
    else invalid
        App->>App: log failure, retry with error appended to prompt
    end
```

### 2.3 Why decomposition helps

A single giant prompt asks the model to plan, write, and self-check in one pass, sharing one context window and one attention budget across unrelated sub-tasks. Splitting into a chain gives each step a narrow, focused context — this is the same reason humans outline before drafting, and draft before editing.

## 3. Architecture

```mermaid
flowchart LR
    CLI["CLI: prompt-lab run\n--topic 'ordering food'\n--level A2"] --> RUNNER["Runner"]
    RUNNER --> V1["Variant 1: naive"]
    RUNNER --> V2["Variant 2: structured"]
    RUNNER --> V3["Variant 3: chained"]
    V1 --> LOG[("results.jsonl\n(prompt, output, tokens,\nlatency, schema_valid)")]
    V2 --> LOG
    V3 --> LOG
    LOG --> REPORT["report.py\n→ comparison table + charts"]
```

## 4. Components

- **`variants/naive.py`** — single `messages.create` call, free-text prompt, no schema.
- **`variants/structured.py`** — same prompt + a Pydantic model passed as a JSON Schema tool/response format; validates and retries once on failure.
- **`variants/chained.py`** — 4 sequential calls (outline → section-writer loop → quiz → self-check), each call's output feeding the next prompt's context.
- **`runner.py`** — runs all three variants over a fixed set of ~10 topics/levels, records latency, input/output tokens, and pass/fail schema validation to `results.jsonl`.
- **`report.py`** — aggregates `results.jsonl` into a markdown/HTML table: success rate, avg tokens, avg latency, and a manual "quality score" column you fill in after reading outputs (this is intentionally manual here — automated LLM-judge grading is a deliberately separate exercise, out of scope for this project; see the stretch goals for a self-contained way to add it).

## 5. Example Data Flow

Input: `topic="ordering food", level="A2"`

1. **Naive**: one prompt → one blob of text. You must eyeball whether it has vocab, dialogue, and a quiz, and in what order.
2. **Structured**: same prompt + schema → a `Lesson` object guaranteed to have `.vocab`, `.dialogue`, `.quiz` — the app can now render it without string-parsing.
3. **Chained**: outline decides 5 vocab words and a dialogue scenario → section writer expands each → quiz generator is *given* the vocab list and told "only quiz on these words" → self-check flags if it drifted.

## 6. Tech Stack

- **Model**: 100% local, all three variants, via [Ollama](https://ollama.com) (`ollama pull qwen2.5:7b-instruct`), called through Ollama's OpenAI-compatible endpoint. No API key, no cloud dependency — this project runs with no Anthropic account.
- **Concurrency: strictly sequential, by design.** All LLM calls — within a variant and across variants — run one at a time, never in parallel. This is a hard requirement here, not just an optimization: Ollama keeps the served model resident in RAM, and running two calls concurrently (or two variants at once) can mean two model loads competing for memory on a single machine. The chain (variant 3) is naturally sequential anyway since each call needs the previous call's output; the runner must enforce the same one-at-a-time rule for variants 1 and 2 so nothing overlaps.
- **Cloud escalation (stretch goal only, not the default path)**: if you later get an Anthropic API key and want to see where the local model's ceiling is, variant 2's retry-on-failure path or variant 3's self-check step are reasonable places to swap in the `anthropic` SDK for one call and compare. Not needed to complete this project.
- Python 3.11, `pydantic` for schemas
- `click` or `argparse` for the CLI
- `pandas` (optional) for the comparison report
- No server needed — this is a CLI/notebook tool

## 7. Docker & Host Runtime

Ollama stays on the host (already installed there); everything this project owns — the CLI, its Python environment, and the results log — runs in a container.

```mermaid
flowchart TB
    subgraph HOST["Host machine"]
        OLLAMA["Ollama\n(installed on host, :11434)"]
    end
    subgraph DOCKER["Docker: prompt-lab container"]
        APP["runner.py / CLI\n(all 3 variants)"]
    end
    APP -->|"OLLAMA_HOST=http://host.docker.internal:11434\n(one call at a time)"| OLLAMA
    APP -.stretch goal, not default.-> CLAUDE["Claude API\n(only if you add a key later)"]
```

```yaml
# docker-compose.yml
services:
  prompt-lab:
    build: .
    environment:
      - OLLAMA_HOST=http://host.docker.internal:11434
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY:-}
    extra_hosts:
      - "host.docker.internal:host-gateway"   # Linux only; automatic on Docker Desktop (Mac/Windows)
    volumes:
      - ./results:/app/results
    command: python runner.py run --all
```

`host.docker.internal` is how the container reaches the host-installed Ollama; the `extra_hosts` line is only needed on Linux (Docker Desktop resolves it automatically). Nothing about this project requires the host's Python at all — `docker compose run prompt-lab` is a complete, reproducible run.

## 8. Stretch Goals

- Add a 4th variant: same chain, but with prompt caching on the shared system prompt — measure the cost delta.
- Add temperature/seed sweeps to show variance within a single variant.
- Add your own lightweight LLM-judge pass (one extra self-contained scoring call per output) to replace the manual quality-score column — a small addition within this project, not a dependency on another one.
