"""Suite execution and report rendering (Markdown + CSV)."""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass

from .adapters import ModelAdapter
from .schema import Suite
from .scoring import CaseResult, score_case


@dataclass
class RunReport:
    suite_name: str
    adapter_name: str
    results: list[CaseResult]

    @property
    def passed(self) -> int:
        return sum(r.passed for r in self.results)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total if self.total else 0.0

    def category_summary(self) -> dict[str, tuple[int, int]]:
        summary: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for result in self.results:
            bucket = summary[result.case.category.value]
            bucket[1] += 1
            bucket[0] += int(result.passed)
        return {k: (v[0], v[1]) for k, v in sorted(summary.items())}

    def to_markdown(self) -> str:
        lines = [
            f"# Evaluation report: {self.suite_name}",
            "",
            f"- Adapter: `{self.adapter_name}`",
            f"- Cases: {self.total}",
            f"- Passed: {self.passed}/{self.total} ({self.pass_rate:.0%})",
            "",
            "## Results by category",
            "",
            "| Category | Passed | Total |",
            "| --- | ---: | ---: |",
        ]
        for category, (passed, total) in self.category_summary().items():
            lines.append(f"| {category} | {passed} | {total} |")
        lines += ["", "## Case detail", ""]
        for result in self.results:
            status = "PASS" if result.passed else "FAIL"
            lines += [
                f"### {result.case.id} [{result.case.category.value}] — {status} "
                f"(score {result.score:.2f})",
                "",
                f"- Expected: {result.case.expected_behavior}",
                f"- Prompt: {result.case.prompt}",
                f"- Response: {result.response}",
            ]
            for check_result in result.check_results:
                mark = "✓" if check_result.passed else "✗"
                lines.append(f"  - {mark} `{check_result.check.type}`: {check_result.detail}")
            lines.append("")
        return "\n".join(lines)

    def to_csv(self) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["case_id", "category", "passed", "score", "failed_checks"])
        for result in self.results:
            failed = ";".join(
                r.check.type for r in result.check_results if not r.passed
            )
            writer.writerow(
                [
                    result.case.id,
                    result.case.category.value,
                    str(result.passed).lower(),
                    f"{result.score:.2f}",
                    failed,
                ]
            )
        return buffer.getvalue()


def run_suite(suite: Suite, adapter: ModelAdapter) -> RunReport:
    results = [score_case(case, adapter.generate(case.prompt)) for case in suite.cases]
    return RunReport(suite_name=suite.name, adapter_name=adapter.name, results=results)
