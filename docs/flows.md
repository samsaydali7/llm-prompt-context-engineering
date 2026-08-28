# Flow diagrams: generating one lesson, per variant

Each diagram traces exactly what happens for **one topic/level pair**
(e.g. `topic="ordering food", level="A2"`) from CLI invocation to a logged
row in `results.jsonl`. See [prompt_lab/variants/naive.md](prompt_lab/variants/naive.md),
[prompt_lab/variants/structured.md](prompt_lab/variants/structured.md), and
[prompt_lab/variants/chained.md](prompt_lab/variants/chained.md) for the
prose explanation of each step; this page is the visual companion.

All three flows share one constraint that isn't drawn explicitly in every
box below: every `chat(...)` call is blocking and runs strictly after the
previous one finishes — never concurrently — so only one local model stays
resident in RAM (see [prompt_lab/client.md](prompt_lab/client.md)).

## Variant 1 — naive

One call, no schema, no branching.

```mermaid
sequenceDiagram
    participant CLI as prompt-lab CLI
    participant Naive as variants/naive.py
    participant Client as client.py
    participant Ollama as Ollama (local model)

    CLI->>Naive: run_naive(topic, level)
    Naive->>Naive: format free-text prompt
    Naive->>Client: chat(messages)  # no format arg
    Client->>Ollama: chat request, unconstrained decoding
    Ollama-->>Client: raw text (shape not guaranteed)
    Client-->>Naive: LLMResponse(text, tokens, latency)
    Naive->>Naive: VariantResult(schema_valid=None)
    Naive-->>CLI: VariantResult
    CLI->>CLI: append row to results.jsonl
```

Nothing here validates or retries — that absence is the whole point of this
variant. `schema_valid=None` because a schema was never attempted, not
because one failed.

## Variant 2 — structured

One call, schema-constrained, with a single conditional retry (FR6).

```mermaid
flowchart TD
    A["CLI: prompt-lab run --variant structured"] --> B["run_structured(topic, level)"]
    B --> C["chat(prompt, format=Lesson.model_json_schema())"]
    C --> D["Ollama — schema-constrained decode"]
    D --> E{"Lesson.model_validate_json(raw)"}
    E -->|"valid"| F["schema_valid = True<br/>retried = False"]
    E -->|"ValidationError"| G["retried = True"]
    G --> H["chat(prompt + failed response + validation error,<br/>format=Lesson.model_json_schema())"]
    H --> I["Ollama — schema-constrained decode, 2nd attempt"]
    I --> J{"Lesson.model_validate_json(raw2)"}
    J -->|"valid"| K["schema_valid = True"]
    J -->|"ValidationError"| L["schema_valid = False<br/>(FR6: no further retries)"]
    F --> M["VariantResult<br/>tokens/latency summed across 1–2 calls"]
    K --> M
    L --> M
    M --> N["append row to results.jsonl"]
```

The retry branch (`G` → `H` → `I` → `J`) only fires when the first response
fails validation. In the 12-run experiment logged in the [README](../README.md#results--real-run-12-samplesvariant-10-topics--2-repeats-llama323b),
it never fired — every first attempt validated.

## Variant 3 — chained

Four sequential calls, each schema-constrained, each one's parsed output
feeding the next call's prompt.

```mermaid
flowchart TD
    Start(["run_chained(topic, level)"]) --> Step1

    subgraph Step1["① Outline"]
        O1["chat(outline prompt, format=Outline schema)"] --> O2["parse → Outline<br/>{title, vocab[5], dialogue_scenario}"]
    end

    Step1 --> Step2

    subgraph Step2["② Dialogue"]
        D1["chat(dialogue prompt —<br/>uses outline.vocab + outline.dialogue_scenario,<br/>format=DialogueDraft schema)"] --> D2["parse → DialogueDraft<br/>{dialogue[]}"]
    end

    Step2 --> Step3

    subgraph Step3["③ Quiz"]
        Q1["chat(quiz prompt —<br/>uses outline.vocab ONLY, not the dialogue,<br/>format=QuizDraft schema)"] --> Q2["parse → QuizDraft<br/>{quiz[]}"]
    end

    Step3 --> Step4

    subgraph Step4["④ Self-check"]
        C1["chat(self-check prompt —<br/>uses outline.vocab + the quiz JSON,<br/>format=SelfCheck schema)"] --> C2["parse → SelfCheck<br/>{drift_detected, notes}"]
    end

    Step4 --> Assemble["Lesson(<br/>title=outline.title,<br/>vocab=outline.vocab,<br/>dialogue=dialogue.dialogue,<br/>quiz=quiz.quiz)"]

    Assemble --> Log["VariantResult<br/>schema_valid=True, notes=selfcheck.notes<br/>tokens/latency summed across all 4 calls"]

    Log --> End["append row to results.jsonl"]
```

Two things worth noticing that the diagram makes visible:

- **Step 3 (quiz) only reads from step 1's outline, not from step 2's
  dialogue** — the arrows show it depends on the vocab list, nothing else.
  It still runs *after* step 2 in the code, but that ordering is enforced
  by the project's "one call at a time" rule, not by an actual data
  dependency between those two steps.
- **There's no arrow validating step 4's own output against reality.** The
  self-check step produces a `SelfCheck{drift_detected, notes}` object that
  is itself just schema-valid JSON — nothing downstream checks whether its
  *content* (the claim that the quiz didn't drift) is actually true. See
  the README's [Takeaway](../README.md#takeaway) for a real example where
  that claim was wrong.

**Failure path (not drawn above):** if any step's `parse` fails validation,
`run_chained` short-circuits immediately — it does not attempt the
remaining steps or retry. It logs `schema_valid=False` and a `notes` string
naming which step broke, along with whatever tokens/latency were spent up
to that point. See [prompt_lab/variants/chained.md](prompt_lab/variants/chained.md#failure-handling).
