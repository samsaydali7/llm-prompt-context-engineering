# `prompt_lab/models.py`

## Purpose

The single source of truth for lesson output shape (REQUIREMENTS.md FR2).
Every schema-aware variant — structured and chained — is built entirely on
top of these Pydantic models; nothing downstream hand-parses text.

## The output shape: `Lesson`

```python
class Lesson(BaseModel):
    title: str
    vocab: list[VocabItem]      # word, translation, example
    dialogue: list[Line]        # speaker, text
    quiz: list[QuizItem]        # question, options, answer
```

This is the shape variant 2 (structured) validates its single response
against, and the shape variant 3 (chained) assembles at the end from its
already-validated intermediate steps.

## How these models get used, concretely

1. `Lesson.model_json_schema()` is passed as the `format` argument to
   `prompt_lab.client.chat(...)` — this is what constrains Ollama's decoding.
2. `Lesson.model_validate_json(raw_text)` is what actually checks a
   response: it either returns a populated `Lesson` or raises
   `pydantic.ValidationError`, which is exactly the signal the structured
   variant's retry logic (FR6) reacts to.

## Intermediate models (chain-only)

`Outline`, `DialogueDraft`, `QuizDraft`, and `SelfCheck` exist only for
`variants/chained.py`. Each chain step is schema-constrained the same way
`Lesson` is, so **parsing between chain steps never falls back to fragile
free-text scraping** — step 2's prompt can safely do
`", ".join(v.word for v in outline.vocab)` because `outline` is a real,
validated `Outline` object, not a string it has to re-parse.

| Model | Produced by (chain step) | Feeds into |
|---|---|---|
| `Outline` | Step 1 | Step 2's dialogue prompt, step 3's quiz prompt |
| `DialogueDraft` | Step 2 | The final `Lesson.dialogue` |
| `QuizDraft` | Step 3 | Step 4's self-check prompt, final `Lesson.quiz` |
| `SelfCheck` | Step 4 | Logged as `VariantResult.notes`, not part of `Lesson` |

## Related requirements

FR2 (define a `Lesson` Pydantic model and validate every structured
response against it) and the non-functional requirement that "Pydantic
models are the single source of truth for output shape."
