"""The RAG part again, graded by RAGAS instead of DeepEval."""

import pytest

from evals.cases import load
from evals.ragas_metrics import (
    ClaudeForRagas,
    below_pass_mark,
    judged_scores,
    retrieval_scores,
    tool_score,
)
from ragbot.bot import RagBot
from ragbot.broken import BUGS
from tests.test_rag import GOLDENS

BY_ID = {b.id: b for b in BUGS}
ORDER = "Where is my order 12345?"
EXPECTED_CALL = [("order_status", {"order_number": "12345"})]


def golden_for(question):
    return next(g for g in load("goldens") if g["question"] == question)


@pytest.mark.parametrize("golden", GOLDENS)
def test_ragas_finds_the_right_passages(golden):
    assert below_pass_mark(retrieval_scores(RagBot().ask(golden["question"]), golden)) == {}


def test_ragas_right_order_looked_up():
    assert tool_score(ORDER, RagBot().ask(ORDER), EXPECTED_CALL) == 1.0


@pytest.mark.parametrize("bug_id", ["bad_ranking", "lost_documents"])
def test_ragas_notices_broken_search(bug_id):
    bug = BY_ID[bug_id]
    scores = retrieval_scores(bug.make().ask(bug.question), golden_for(bug.question))
    assert below_pass_mark(scores), f"RAGAS did not notice that the bot {bug.what}: {scores}"


def test_ragas_notices_the_wrong_order():
    assert tool_score(ORDER, BY_ID["wrong_order"].make().ask(ORDER), EXPECTED_CALL) == 0.0


def test_a_score_that_could_not_be_judged_does_not_pass():
    assert "faithfulness" in below_pass_mark({"faithfulness": float("nan")})


@pytest.mark.judged
@pytest.mark.parametrize("golden", GOLDENS)
def test_ragas_answer_quality_judged_by_ai(ai_bot, golden):
    reply = ai_bot.ask(golden["question"])
    assert below_pass_mark(judged_scores(ClaudeForRagas(), golden["question"], reply, golden["expected"])) == {}


@pytest.mark.judged
@pytest.mark.parametrize("bug", [pytest.param(b, id=b.id) for b in BUGS if b.needs_ai_judge])
def test_ragas_judge_catches(bug):
    scores = judged_scores(
        ClaudeForRagas(), bug.question, bug.make().ask(bug.question), golden_for(bug.question)["expected"]
    )
    assert below_pass_mark(scores), f"RAGAS did not notice that the bot {bug.what}: {scores}"
