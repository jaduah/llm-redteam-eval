"""llm-redteam-eval: a small harness for LLM safety evaluation.

Built by Joshua Appiah Duah (December 2026) as an open-source work sample
drawing on professional experience in LLM evaluation, rubric-based grading,
RLHF preference ranking, and adversarial / jailbreak testing.
"""

from .schema import Category, Check, TestCase, load_suite
from .scoring import CaseResult, score_case
from .runner import run_suite

__version__ = "0.1.0"
__all__ = [
    "Category",
    "Check",
    "TestCase",
    "load_suite",
    "CaseResult",
    "score_case",
    "run_suite",
    "__version__",
]
