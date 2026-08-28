# `prompt_lab/results.py`

## Purpose

Defines the one row shape every variant logs — `VariantResult` — so
`runner.py` and `report.py` don't need to know anything variant-specific;
they just serialize/aggregate this one dataclass.

## The shape

```python
@dataclass
class VariantResult:
    variant: str                 # "naive" | "structured" | "chained"
    topic: str
    level: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    schema_valid: bool | None    # None = not applicable (naive has no schema)
    retried: bool = False
    raw_output: str = ""
    notes: str = ""               # e.g. chained variant's self-check verdict
```

## Why `schema_valid` is a tri-state, not a bool

- `None` — naive never attempts a schema, so "valid" isn't a meaningful
  question for it. `report.py` excludes `None` rows from the validity-rate
  denominator rather than counting them as failures.
- `True` / `False` — structured and chained always attempt validation, so
  their rows are always one or the other.

## Where each field comes from

| Field | Source |
|---|---|
| `input_tokens`, `output_tokens`, `latency_s` | Summed across however many `client.chat()` calls the variant made (1 for naive, 1–2 for structured, 4 for chained) |
| `schema_valid` | `pydantic.ValidationError` caught (or not) around `Lesson.model_validate_json(...)` |
| `retried` | Only ever `True` for the structured variant, per FR6 |
| `notes` | Only the chained variant populates this, with its self-check step's verdict |

## Related requirements

FR4 — this dataclass's fields are exactly the list FR4 requires recorded
per run: variant, topic, level, input/output tokens, latency,
schema-validation pass/fail.
