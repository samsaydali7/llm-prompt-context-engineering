"""Pydantic models — the single source of truth for lesson output shape (FR2).

These are used two ways:
- Variant 2 (structured) and variant 3 (chained) pass `<Model>.model_json_schema()`
  to Ollama's `format` parameter so the model is mechanically constrained to
  emit matching JSON, then validate the response against the model.
- Variant 1 (naive) never touches these — that absence is the point.
"""

from __future__ import annotations

from pydantic import BaseModel


class VocabItem(BaseModel):
    word: str
    translation: str
    example: str


class Line(BaseModel):
    speaker: str
    text: str


class QuizItem(BaseModel):
    question: str
    options: list[str]
    answer: str


class Lesson(BaseModel):
    title: str
    vocab: list[VocabItem]
    dialogue: list[Line]
    quiz: list[QuizItem]


# --- Intermediate shapes used only by the chained variant (variant 3) ---
# Each chain step is itself schema-constrained, so parsing between steps
# never falls back to fragile free-text scraping.


class Outline(BaseModel):
    title: str
    vocab: list[VocabItem]
    dialogue_scenario: str


class DialogueDraft(BaseModel):
    dialogue: list[Line]


class QuizDraft(BaseModel):
    quiz: list[QuizItem]


class SelfCheck(BaseModel):
    drift_detected: bool
    notes: str
