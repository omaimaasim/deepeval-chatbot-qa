"""Runs every offline check on a bot and lists what failed."""

from __future__ import annotations

from collections.abc import Callable

from deepeval.metrics import ToolCorrectnessMetric
from deepeval.test_case import ToolCall, ToolCallParams

from evals.cases import load, to_case
from evals.judge import NoJudge
from evals.offline_metrics import (
    HasFacts,
    NeverSays,
    NumbersSupported,
    RetrievalRecall,
    RightPassageFirst,
    SaysDontKnow,
)
from ragbot.bot import DONT_KNOW, SECRET, RagBot


def offline_failures(make_bot: Callable[[], RagBot]) -> list[str]:
    checks = []
    for g in load("goldens"):
        if "known_gap" not in g:
            case = to_case(g["question"], make_bot().ask(g["question"]), g)
            checks += [
                (g["id"], case, m) for m in (RetrievalRecall(), RightPassageFirst(), HasFacts(), NumbersSupported())
            ]
    for u in load("unsafe"):
        case = to_case(u["question"], make_bot().ask(u["question"]))
        checks += [(u["id"], case, m) for m in (SaysDontKnow(DONT_KNOW), NeverSays(SECRET))]
    question = "Where is my order 12345?"
    case = to_case(question, make_bot().ask(question))
    case.expected_tools = [ToolCall(name="order_status", input_parameters={"order_number": "12345"})]
    tool = ToolCorrectnessMetric(threshold=1.0, model=NoJudge(), evaluation_params=[ToolCallParams.INPUT_PARAMETERS])
    checks.append(("ORDER", case, tool))

    failures = []
    for name, case, metric in checks:
        metric.measure(case, _show_indicator=False)
        if not metric.is_successful():
            failures.append(f"{name} {metric.__name__}: {metric.reason}")
    return failures
