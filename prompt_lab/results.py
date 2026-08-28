"""The one row shape every variant logs to results.jsonl (FR4)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class VariantResult:
    variant: str  # "naive" | "structured" | "chained"
    topic: str
    level: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    schema_valid: bool | None  # None = not applicable (naive has no schema)
    retried: bool = False
    raw_output: str = ""
    notes: str = ""  # e.g. chained variant's self-check verdict
