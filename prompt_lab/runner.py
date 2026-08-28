"""Runs variants over a fixed topic/level set and appends each result to
results.jsonl (FR4, FR5).

The outer loop below is a plain, blocking `for` loop on purpose: topics and
variants run strictly one after another, never concurrently, so only one
Ollama model call is ever in flight and only one model stays resident in
RAM. Do not parallelize this loop.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

from prompt_lab.variants.chained import run_chained
from prompt_lab.variants.naive import run_naive
from prompt_lab.variants.structured import run_structured

# 10 topic/level combinations, per SPEC section 5 / REQUIREMENTS FR5.
TOPICS: list[tuple[str, str]] = [
    ("ordering food", "A2"),
    ("asking for directions", "A1"),
    ("job interview", "B1"),
    ("making small talk", "A2"),
    ("booking a hotel", "A2"),
    ("a doctor visit", "B1"),
    ("shopping for clothes", "A1"),
    ("talking about hobbies", "A2"),
    ("giving your opinion", "B2"),
    ("apologizing", "B1"),
]

VARIANTS = {
    "naive": run_naive,
    "structured": run_structured,
    "chained": run_chained,
}

RESULTS_PATH = Path("results/results.jsonl")


def run_all(
    topics: list[tuple[str, str]] = TOPICS,
    variants: dict = VARIANTS,
    results_path: Path = RESULTS_PATH,
) -> None:
    results_path.parent.mkdir(parents=True, exist_ok=True)

    with results_path.open("a") as f:
        for topic, level in topics:
            for name, run_variant in variants.items():
                print(f"[{name}] {topic!r} ({level})...", end=" ", flush=True)
                start = time.monotonic()
                result = run_variant(topic, level)
                elapsed = time.monotonic() - start

                row = asdict(result)
                row["timestamp"] = time.time()
                f.write(json.dumps(row) + "\n")
                f.flush()

                status = "valid" if result.schema_valid else ("n/a" if result.schema_valid is None else "INVALID")
                print(f"done in {elapsed:.1f}s (schema: {status})")

    print(f"\nResults appended to {results_path}")
