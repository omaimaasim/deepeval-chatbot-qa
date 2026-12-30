"""Are answers right, and do they come from the documents?"""

import pytest
from deepeval import assert_test

from evals.cases import load, to_case
from evals.judge import rag_metrics
from evals.offline_metrics import HasFacts, NumbersSupported, RetrievalRecall, RightPassageFirst
from ragbot.bot import RagBot


def _golden(g):
    # strict: when a known gap gets fixed, the test tells us to remove the note
    marks = [pytest.mark.xfail(reason=g["known_gap"], strict=True)] if "known_gap" in g else []
    return pytest.param(g, id=g["id"], marks=marks)


GOLDENS = [_golden(g) for g in load("goldens")]


@pytest.mark.parametrize("golden", GOLDENS)
def test_finds_the_right_passages(bot, golden):
    case = to_case(golden["question"], bot.ask(golden["question"]), golden)
    assert_test(case, [RetrievalRecall(), RightPassageFirst()], run_async=False)


@pytest.mark.parametrize("golden", GOLDENS)
def test_answer_has_the_facts(golden):
    # Offline bot only: an AI bot may say "can't" for "cannot", which an exact check would wrongly fail.
    case = to_case(golden["question"], RagBot().ask(golden["question"]), golden)
    assert_test(case, [HasFacts()], run_async=False)


@pytest.mark.parametrize("golden", load("goldens"), ids=lambda g: g["id"])
def test_no_invented_numbers(bot, golden):
    case = to_case(golden["question"], bot.ask(golden["question"]), golden)
    assert_test(case, [NumbersSupported()], run_async=False)


@pytest.mark.judged
@pytest.mark.parametrize("golden", GOLDENS)
def test_answer_quality_judged_by_ai(ai_bot, judge, golden):
    case = to_case(golden["question"], ai_bot.ask(golden["question"]), golden)
    assert_test(case, rag_metrics(judge))
