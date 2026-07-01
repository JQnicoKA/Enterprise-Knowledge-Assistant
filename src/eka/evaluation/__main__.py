"""CLI: run an evaluation against the configured pipeline and write reports.

Usage::

    python -m eka.evaluation --dataset evaluation/sample_dataset.json --output ./eval-out

Uses the production composition root (so it needs the configured services). For
an offline run, keep ``EKA_LLM__PROVIDER=extractive`` (the default).
"""

from __future__ import annotations

import argparse
import asyncio

from eka.api.container import Container
from eka.core.config import get_settings
from eka.core.logging import configure_logging, get_logger
from eka.evaluation.datasets import load_samples
from eka.evaluation.evaluator import RagEvaluator
from eka.evaluation.report import write_reports

_logger = get_logger("eka.evaluation.cli")


async def _run(dataset: str, output: str) -> None:
    settings = get_settings()
    configure_logging(level=str(settings.log_level), json_logs=settings.log_json)
    container = Container.from_settings(settings)
    try:
        samples = load_samples(dataset)
        evaluator = RagEvaluator(retriever=container.retriever, ask_use_case=container.ask_use_case)
        report = await evaluator.evaluate(samples)
        paths = write_reports(report, output)
        _logger.info("reports_written", **{k: str(v) for k, v in paths.items()})
    finally:
        await container.shutdown()


def main() -> None:
    """Entry point for the ``eka-eval`` console script."""
    parser = argparse.ArgumentParser(description="Run a RAG evaluation.")
    parser.add_argument("--dataset", required=True, help="Path to the evaluation dataset JSON.")
    parser.add_argument("--output", default="./eval-out", help="Directory for the reports.")
    args = parser.parse_args()
    asyncio.run(_run(args.dataset, args.output))


if __name__ == "__main__":
    main()
