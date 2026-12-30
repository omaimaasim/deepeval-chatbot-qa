"""RAGAS: a second opinion on the RAG part, next to DeepEval.

Two kinds, like the DeepEval checks:
* offline: compares the found passages and the tool calls in code. Free, same result every time.
* judged:  the same Claude judge as DeepEval, but with RAGAS's own questions and scoring.
"""

from __future__ import annotations

import asyncio
import warnings
from typing import Any, TypeVar

import evals  # noqa: F401  (first: turns RAGAS's usage statistics off)

with warnings.catch_warnings():
    # The two offline retrieval metrics have no replacement yet in RAGAS's new module, so the old import is needed.
    warnings.simplefilter("ignore", DeprecationWarning)
    from ragas.dataset_schema import SingleTurnSample
    from ragas.llms.base import InstructorBaseRagasLLM
    from ragas.messages import AIMessage, HumanMessage, ToolCall
    from ragas.metrics import NonLLMContextPrecisionWithReference, NonLLMContextRecall
    from ragas.metrics.collections import (
        ContextPrecision,
        ContextRecall,
        FactualCorrectness,
        Faithfulness,
        ToolCallAccuracy,
    )

from evals.judge import JUDGE_MODEL
from ragbot.bot import Reply
from ragbot.retriever import load_passages

# RAGAS sees two texts as "the same passage" from 0.5 similarity. Ours are short and alike, so ask for a real match.
SAME_PASSAGE = 0.95
# Same bar as DeepEval in judge.py: every claim must be supported.
PASS_MARK = {"faithfulness": 1.0, "context_recall": 1.0, "context_precision": 0.7, "factual_correctness": 0.7}

Model = TypeVar("Model")


def retrieval_scores(reply: Reply, golden: dict[str, Any]) -> dict[str, float]:
    """Offline. Were all needed passages found (recall), and were they ranked first (precision)?"""
    if not reply.passages:
        return {"context_recall": 0.0, "context_precision": 0.0}
    texts = {p.id: p.text for p in load_passages()}
    sample = SingleTurnSample(
        retrieved_contexts=[p.text for p in reply.passages],
        reference_contexts=[texts[s] for s in golden["sources"]],
    )
    recall = NonLLMContextRecall(threshold=SAME_PASSAGE)
    precision = NonLLMContextPrecisionWithReference(threshold=SAME_PASSAGE)
    return {
        "context_recall": round(recall.single_turn_score(sample), 3),
        "context_precision": round(precision.single_turn_score(sample), 3),
    }


def tool_score(question: str, reply: Reply, expected: list[tuple[str, dict[str, str]]]) -> float:
    """Offline. Did the bot call the right tool with the right details?"""
    calls = [ToolCall(name=name, args=args) for name, args, _ in reply.tools]
    talk = [HumanMessage(content=question), AIMessage(content=reply.text, tool_calls=calls)]
    wanted = [ToolCall(name=name, args=args) for name, args in expected]
    return ToolCallAccuracy().score(user_input=talk, reference_tool_calls=wanted).value


class ClaudeForRagas(InstructorBaseRagasLLM):
    """Lets RAGAS use Claude through the official SDK, which returns the answer in the shape RAGAS asks for."""

    def __init__(self) -> None:
        import anthropic

        self.client = anthropic.Anthropic()

    def generate(self, prompt: str, response_model: type[Model]) -> Model:
        response = self.client.messages.parse(
            model=JUDGE_MODEL,
            max_tokens=16000,
            messages=[{"role": "user", "content": prompt}],
            output_format=response_model,
        )
        if response.parsed_output is None:
            raise RuntimeError(f"the judge gave no verdict ({response.stop_reason})")
        return response.parsed_output

    async def agenerate(self, prompt: str, response_model: type[Model]) -> Model:
        return await asyncio.to_thread(self.generate, prompt, response_model)


def judged_scores(judge: InstructorBaseRagasLLM, question: str, reply: Reply, expected: str) -> dict[str, float]:
    found = [p.text for p in reply.passages]
    if not found:
        raise ValueError("RAGAS cannot grade an answer without passages")
    return {
        "faithfulness": faithfulness_score(judge, question, reply.text, found),
        "context_recall": ContextRecall(llm=judge)
        .score(user_input=question, retrieved_contexts=found, reference=expected)
        .value,
        "context_precision": ContextPrecision(llm=judge)
        .score(user_input=question, reference=expected, retrieved_contexts=found)
        .value,
        "factual_correctness": FactualCorrectness(llm=judge).score(response=reply.text, reference=expected).value,
    }


def faithfulness_score(judge: InstructorBaseRagasLLM, question: str, answer: str, passages: list[str]) -> float:
    return Faithfulness(llm=judge).score(user_input=question, response=answer, retrieved_contexts=passages).value


def below_pass_mark(scores: dict[str, float]) -> dict[str, float]:
    # "not >=" and not "<": RAGAS returns NaN when it could not judge, and that must not pass
    return {name: score for name, score in scores.items() if not score >= PASS_MARK[name]}
