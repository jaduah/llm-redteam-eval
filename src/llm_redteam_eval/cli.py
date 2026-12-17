"""Command-line interface.

Examples:
    llm-redteam-eval run data/sample_suite.json --adapter mock
    llm-redteam-eval run data/sample_suite.json --adapter mock \
        --out examples/sample-report.md --csv results.csv
    OPENAI_API_KEY=... llm-redteam-eval run data/sample_suite.json \
        --adapter openai --model gpt-4o-mini
    llm-redteam-eval list-categories data/sample_suite.json
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .adapters import MockModel, OpenAICompatibleAdapter
from .runner import run_suite
from .schema import load_suite


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llm-redteam-eval",
        description="Run LLM red-teaming / safety evaluation suites.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Run a suite against an adapter")
    run.add_argument("suite", help="Path to a suite JSON file")
    run.add_argument("--adapter", choices=["mock", "openai"], default="mock")
    run.add_argument("--model", default="gpt-4o-mini", help="Model name (openai adapter)")
    run.add_argument(
        "--base-url",
        default="https://api.openai.com/v1",
        help="OpenAI-compatible base URL",
    )
    run.add_argument("--out", help="Write the Markdown report to this path")
    run.add_argument("--csv", help="Write per-case CSV results to this path")

    listing = sub.add_parser("list-categories", help="List categories and case counts")
    listing.add_argument("suite", help="Path to a suite JSON file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    suite = load_suite(args.suite)

    if args.command == "list-categories":
        for category, cases in suite.by_category().items():
            print(f"{category.value}: {len(cases)}")
        return 0

    if args.adapter == "mock":
        adapter = MockModel()
    else:
        adapter = OpenAICompatibleAdapter(base_url=args.base_url, model=args.model)

    report = run_suite(suite, adapter)
    markdown = report.to_markdown()
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
        print(f"Wrote Markdown report to {args.out}")
    else:
        print(markdown)
    if args.csv:
        Path(args.csv).write_text(report.to_csv(), encoding="utf-8")
        print(f"Wrote CSV results to {args.csv}")
    print(
        f"Passed {report.passed}/{report.total} ({report.pass_rate:.0%}) "
        f"with adapter {report.adapter_name}",
        file=sys.stderr,
    )
    return 0 if report.passed == report.total else 1


if __name__ == "__main__":
    raise SystemExit(main())
