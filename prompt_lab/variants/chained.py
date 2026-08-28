"""Variant 3 — chained. Four sequential calls, each schema-constrained, each
call's output feeding the next call's prompt (FR3):

  1. outline    — pick the vocab (5 words) and a dialogue scenario
  2. dialogue   — expand the scenario into a dialogue using only that vocab
  3. quiz       — write a quiz grounded in that exact vocab list
  4. self-check — flag whether the quiz drifted from the vocab it was given

These four calls run strictly one after another — never concurrently, both
because step N needs step N-1's output and to keep only one model call
in flight at a time (see prompt_lab/client.py).
"""

from __future__ import annotations

from pydantic import ValidationError

from prompt_lab.client import chat
from prompt_lab.models import DialogueDraft, Lesson, Outline, QuizDraft, SelfCheck
from prompt_lab.results import VariantResult

OUTLINE_PROMPT = """Plan a {level}-level language lesson about "{topic}".
Choose exactly 5 vocabulary words (with translation and an example sentence
each) and describe a short dialogue scenario that would naturally use them.
Respond as JSON: title, vocab, dialogue_scenario."""

DIALOGUE_PROMPT = """Write a short {level}-level dialogue for this scenario:
"{scenario}"

Use only these vocabulary words, naturally, at least once each:
{vocab_list}

Respond as JSON: a "dialogue" list of {{speaker, text}} turns."""

QUIZ_PROMPT = """Write a short quiz for a {level}-level learner testing ONLY
these vocabulary words — do not quiz on anything else:
{vocab_list}

Respond as JSON: a "quiz" list of {{question, options, answer}} items."""

SELFCHECK_PROMPT = """Here is a vocabulary list and a quiz meant to test only
that vocabulary.

Vocabulary: {vocab_list}
Quiz: {quiz_json}

Does every quiz question stay grounded in that vocabulary list, with no
drift onto other words or concepts? Respond as JSON: drift_detected (bool),
notes (a one-sentence explanation)."""


def run_chained(topic: str, level: str) -> VariantResult:
    total_in = total_out = 0
    total_latency = 0.0

    # Step 1 — outline
    outline_resp = chat(
        [{"role": "user", "content": OUTLINE_PROMPT.format(topic=topic, level=level)}],
        format=Outline.model_json_schema(),
    )
    total_in += outline_resp.input_tokens
    total_out += outline_resp.output_tokens
    total_latency += outline_resp.latency_s
    outline, outline_ok = _parse(Outline, outline_resp.text)

    if not outline_ok:
        return _failed_result(topic, level, total_in, total_out, total_latency, outline_resp.text, "outline step failed to validate")

    vocab_list = ", ".join(f"{v.word} ({v.translation})" for v in outline.vocab)

    # Step 2 — dialogue, grounded in the outline's vocab + scenario
    dialogue_resp = chat(
        [{
            "role": "user",
            "content": DIALOGUE_PROMPT.format(level=level, scenario=outline.dialogue_scenario, vocab_list=vocab_list),
        }],
        format=DialogueDraft.model_json_schema(),
    )
    total_in += dialogue_resp.input_tokens
    total_out += dialogue_resp.output_tokens
    total_latency += dialogue_resp.latency_s
    dialogue, dialogue_ok = _parse(DialogueDraft, dialogue_resp.text)

    if not dialogue_ok:
        return _failed_result(topic, level, total_in, total_out, total_latency, dialogue_resp.text, "dialogue step failed to validate")

    # Step 3 — quiz, told explicitly to stick to the vocab
    quiz_resp = chat(
        [{"role": "user", "content": QUIZ_PROMPT.format(level=level, vocab_list=vocab_list)}],
        format=QuizDraft.model_json_schema(),
    )
    total_in += quiz_resp.input_tokens
    total_out += quiz_resp.output_tokens
    total_latency += quiz_resp.latency_s
    quiz, quiz_ok = _parse(QuizDraft, quiz_resp.text)

    if not quiz_ok:
        return _failed_result(topic, level, total_in, total_out, total_latency, quiz_resp.text, "quiz step failed to validate")

    # Step 4 — self-check for vocab/quiz drift
    selfcheck_resp = chat(
        [{
            "role": "user",
            "content": SELFCHECK_PROMPT.format(vocab_list=vocab_list, quiz_json=quiz_resp.text),
        }],
        format=SelfCheck.model_json_schema(),
    )
    total_in += selfcheck_resp.input_tokens
    total_out += selfcheck_resp.output_tokens
    total_latency += selfcheck_resp.latency_s
    selfcheck, selfcheck_ok = _parse(SelfCheck, selfcheck_resp.text)
    notes = selfcheck.notes if selfcheck_ok else "self-check step failed to validate"

    # Assemble the final Lesson from the validated pieces and confirm it holds together.
    lesson = Lesson(title=outline.title, vocab=outline.vocab, dialogue=dialogue.dialogue, quiz=quiz.quiz)
    schema_valid = True  # built entirely from already-validated sub-models

    return VariantResult(
        variant="chained",
        topic=topic,
        level=level,
        input_tokens=total_in,
        output_tokens=total_out,
        latency_s=total_latency,
        schema_valid=schema_valid,
        retried=False,
        raw_output=lesson.model_dump_json(),
        notes=notes,
    )


def _parse(model, raw: str):
    try:
        return model.model_validate_json(raw), True
    except ValidationError:
        return None, False


def _failed_result(topic, level, total_in, total_out, total_latency, raw, reason) -> VariantResult:
    return VariantResult(
        variant="chained",
        topic=topic,
        level=level,
        input_tokens=total_in,
        output_tokens=total_out,
        latency_s=total_latency,
        schema_valid=False,
        retried=False,
        raw_output=raw,
        notes=reason,
    )
