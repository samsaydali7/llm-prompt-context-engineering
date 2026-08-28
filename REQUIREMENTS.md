# prompt-lab — REQUIREMENTS

## 1. Learning Objectives

By finishing this project you should be able to:
- Explain, with your own measured numbers, why structured output reduces downstream parsing failures.
- Explain why decomposing a task into a chain changes output reliability and cost.
- Design a JSON Schema / Pydantic model to constrain an LLM response.
- Read and reason about token usage and latency reported by an LLM API.

## 2. Functional Requirements

| ID | Requirement |
|----|-------------|
| FR1 | The tool accepts a topic and a CEFR level (A1–C1) as input and generates a language lesson via each of the 3 variants. |
| FR2 | Variant 2 (structured) must define a `Lesson` Pydantic model (`title`, `vocab: list[VocabItem]`, `dialogue: list[Line]`, `quiz: list[QuizItem]`) and validate every response against it. |
| FR3 | Variant 3 (chained) must make at least 3 sequential LLM calls where each call's prompt includes the previous call's output. |
| FR4 | Every run records: variant name, topic, level, input tokens, output tokens, wall-clock latency, and schema-validation pass/fail, to a `results.jsonl` file. |
| FR5 | A `report.py` script reads `results.jsonl` and prints/exports a comparison table across all 3 variants (aggregated across ≥10 topic/level combinations). |
| FR6 | Structured-output failures must trigger exactly one retry with the validation error appended to the prompt, and the outcome of the retry must also be logged. |

## 3. Non-Functional Requirements

- Runs fully from the CLI with no persistent server or database.
- A full run (10 topics × 3 variants) completes in under 5 minutes on a normal internet connection.
- All API keys read from environment variables / `.env`, never hardcoded.
- Code is type-hinted; Pydantic models are the single source of truth for output shape.

## 4. Out of Scope

- Automated LLM-judge quality grading — scoring here is manual by design; building an automated judge is its own separate exercise.
- A UI — CLI output and a markdown report are sufficient.
- Multi-language support beyond whatever languages you personally want lesson topics in.
- Production error handling beyond the single retry in FR6.

## 5. Acceptance Criteria / Definition of Done

- [ ] Running `prompt-lab run --all` produces `results.jsonl` with ≥30 rows (10 topics × 3 variants).
- [ ] `report.py` output clearly shows: naive has the lowest schema-validity (trivially — it has none), structured has near-100% validity after retry, chained has the highest token cost but most consistent quiz-vocab alignment.
- [ ] README in this folder documents one concrete example: the same topic run through all 3 variants, with actual outputs pasted in, and a short written takeaway.
- [ ] You can explain out loud, without notes, what a JSON Schema constrains and why decomposition trades cost for reliability.

## 6. Suggested Milestones

1. Naive variant + CLI skeleton + logging (~1–2 hrs)
2. Structured variant + Pydantic schema + retry logic (~2 hrs)
3. Chained variant (4 sequential calls) (~2–3 hrs)
4. Report script + README writeup with real example (~1 hr)

