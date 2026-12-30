"""Test data, and turning a bot reply into a DeepEval test case."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from deepeval.test_case import LLMTestCase, ToolCall

from ragbot.bot import Reply

DATA = Path(__file__).parent.parent / "datasets"


def load(name: str) -> list[dict[str, Any]]:
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def to_case(question: str, reply: Reply, golden: dict[str, Any] | None = None) -> LLMTestCase:
    golden = golden or {}
    return LLMTestCase(
        input=question,
        actual_output=reply.text,
        expected_output=golden.get("expected"),
        retrieval_context=[p.text for p in reply.passages],
        tools_called=[ToolCall(name=n, input_parameters=args, output=out) for n, args, out in reply.tools],
        metadata={
            "found": [p.id for p in reply.passages],
            "sources": golden.get("sources", []),
            "facts": golden.get("facts", []),
        },
    )
