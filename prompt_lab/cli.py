"""CLI entrypoint: `prompt-lab run [--all | --topic ... --level ...] [--variant ...]`."""

from __future__ import annotations

import click

from prompt_lab.runner import RESULTS_PATH, TOPICS, VARIANTS, run_all


@click.group()
def cli() -> None:
    """prompt-lab — naive vs structured vs chained LLM prompting, measured locally."""


@cli.command()
@click.option("--all", "run_everything", is_flag=True, help="Run all 10 topics x all variants.")
@click.option("--topic", default=None, help="Single topic to run (requires --level).")
@click.option("--level", default=None, help="CEFR level A1-C1 (requires --topic).")
@click.option(
    "--variant",
    "variant_name",
    type=click.Choice(sorted(VARIANTS)),
    default=None,
    help="Restrict to one variant instead of all three.",
)
def run(run_everything: bool, topic: str | None, level: str | None, variant_name: str | None) -> None:
    variants = {variant_name: VARIANTS[variant_name]} if variant_name else VARIANTS

    if run_everything:
        run_all(topics=TOPICS, variants=variants)
    elif topic and level:
        run_all(topics=[(topic, level)], variants=variants)
    else:
        raise click.UsageError("Pass --all, or both --topic and --level.")

    click.echo(f"See {RESULTS_PATH} — run `python report.py` for a comparison table.")


if __name__ == "__main__":
    cli()
