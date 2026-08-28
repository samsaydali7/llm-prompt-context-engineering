# `prompt_lab/variants/chained.py` — Variant 3

> Diagram: [flows.md — Variant 3](../../flows.md#variant-3--chained)

## Purpose

The same lesson, built through 4 sequential, schema-constrained calls
instead of one — each call narrower in scope than the naive/structured
prompt, each one's output feeding the next call's prompt.

## The 4 steps

1. **Outline** — pick exactly 5 vocab words (with translation + example
   each) and describe a dialogue scenario that would naturally use them.
   Constrained to the `Outline` schema.
2. **Dialogue** — given the outline's scenario and vocab list, write a
   short dialogue that uses each word at least once. Constrained to
   `DialogueDraft`.
3. **Quiz** — given *only* the vocab list (not the dialogue), write quiz
   questions, explicitly told to quiz on nothing else. Constrained to
   `QuizDraft`.
4. **Self-check** — given the vocab list and the quiz from step 3, ask the
   model whether the quiz actually stayed grounded in that vocabulary or
   drifted. Constrained to `SelfCheck`; its `notes` field is logged but
   doesn't block anything — this is a measurement, not a gate.

Finally, `Lesson(title=outline.title, vocab=outline.vocab,
dialogue=dialogue.dialogue, quiz=quiz.quiz)` is assembled from the three
already-validated pieces.

## Why every step is schema-constrained, not just the final assembly

If step 2 wrote free text, step 3's prompt would need to re-parse it to
know the vocab list — reintroducing exactly the fragile parsing problem
structured output exists to avoid. Constraining every intermediate step
means each step can be trusted as a typed object by the step after it.

## Sequential by necessity, not just by policy

Unlike naive/structured, this variant *cannot* parallelize its 4 calls even
in principle — step 2 needs step 1's outline, step 3 needs step 1's vocab,
step 4 needs step 3's quiz. It's a genuine pipeline. It still respects the
project-wide "one Ollama call in flight at a time" rule (see
[client.md](../client.md)), but here that rule and the task's own data
dependencies point the same way.

## Failure handling

Unlike the structured variant, there's no FR6-style retry here — if any
step fails to validate, `run_chained` short-circuits immediately via
`_failed_result(...)`, logging `schema_valid=False` and a `notes` string
saying which step broke. Partial-success tokens/latency up to that point
are still recorded.

## Related requirements

FR3 (at least 3 sequential calls, each call's prompt including the
previous call's output) — this variant actually makes 4. SPEC.md section
2.1 (Level 3 — Decomposed Chain) and section 2.3 (Why decomposition
helps) describe the reasoning this variant is built to demonstrate.
