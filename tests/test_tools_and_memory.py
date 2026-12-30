"""Looking up an order, and remembering what was said before."""

import pytest
from deepeval import assert_test
from deepeval.metrics import KnowledgeRetentionMetric, ToolCorrectnessMetric, TurnRelevancyMetric
from deepeval.test_case import ConversationalTestCase, ToolCall, ToolCallParams, Turn

from evals.cases import to_case
from evals.judge import NoJudge


@pytest.mark.parametrize(("number", "words"), [("12345", "shipped"), ("67890", "packed"), ("99999", "can't find")])
def test_looks_up_the_order_it_was_asked_about(bot, number, words):
    question = f"Where is my order {number}?"
    case = to_case(question, bot.ask(question))
    case.expected_tools = [ToolCall(name="order_status", input_parameters={"order_number": number})]
    metric = ToolCorrectnessMetric(
        threshold=1.0, model=NoJudge(), evaluation_params=[ToolCallParams.INPUT_PARAMETERS], should_exact_match=False
    )
    assert_test(case, [metric], run_async=False)
    assert words in case.actual_output


def test_does_not_look_up_an_order_when_not_asked(bot):
    assert bot.ask("What does express shipping cost?").tools == []


def test_follow_up_question_uses_the_earlier_topic(bot):
    bot.ask("What does express shipping cost?")
    assert "shipping#2" in [p.id for p in bot.ask("How long?").passages]


@pytest.mark.judged
def test_conversation_judged_by_ai(ai_bot, judge):
    turns = []
    for message in [
        "Hi, I bought a smart watch last week.",
        "How long do I have to return it?",
        "Is it refunded fully?",
    ]:
        turns += [Turn(role="user", content=message), Turn(role="assistant", content=ai_bot.ask(message).text)]
    metrics = [KnowledgeRetentionMetric(threshold=1.0, model=judge), TurnRelevancyMetric(threshold=0.7, model=judge)]
    assert_test(ConversationalTestCase(turns=turns), metrics)
