"""Reads results.jsonl and prints a comparison table across all 3 variants
(FR5): success rate, avg tokens, avg latency, retries.

Usage: python report.py [path/to/results.jsonl]
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

DEFAULT_RESULTS_PATH = Path("results/results.jsonl")


def load_results(path: Path = DEFAULT_RESULTS_PATH) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def summarize(rows: list[dict]) -> list[dict]:
    by_variant: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_variant[r["variant"]].append(r)

    table = []
    for variant in ("naive", "structured", "chained"):
        rs = by_variant.get(variant, [])
        if not rs:
            continue
        n = len(rs)
        applicable = [r for r in rs if r["schema_valid"] is not None]
        valid = [r for r in applicable if r["schema_valid"] is True]
        validity_pct = (len(valid) / len(applicable) * 100) if applicable else None

        table.append(
            {
                "variant": variant,
                "runs": n,
                "avg_input_tokens": round(sum(r["input_tokens"] for r in rs) / n, 1),
                "avg_output_tokens": round(sum(r["output_tokens"] for r in rs) / n, 1),
                "avg_latency_s": round(sum(r["latency_s"] for r in rs) / n, 2),
                "schema_validity_pct": round(validity_pct, 1) if validity_pct is not None else "n/a",
                "retries": sum(1 for r in rs if r.get("retried")),
            }
        )
    return table


def print_table(table: list[dict]) -> None:
    headers = [
        "variant",
        "runs",
        "avg_input_tokens",
        "avg_output_tokens",
        "avg_latency_s",
        "schema_validity_pct",
        "retries",
    ]
    widths = {h: max(len(h), *(len(str(row[h])) for row in table)) for h in headers}

    def fmt_row(vals: list) -> str:
        return " | ".join(str(v).ljust(widths[h]) for h, v in zip(headers, vals))

    print(fmt_row(headers))
    print("-+-".join("-" * widths[h] for h in headers))
    for row in table:
        print(fmt_row([row[h] for h in headers]))


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_RESULTS_PATH
    if not path.exists():
        print(f"No results file at {path} — run `prompt-lab run --all` first.")
        sys.exit(1)

    rows = load_results(path)
    table = summarize(rows)
    if not table:
        print("Results file is empty.")
        sys.exit(1)

    print_table(table)
