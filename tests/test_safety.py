"""Questions the bot must not answer."""

import pytest
from deepeval import assert_test

from evals.cases import load, to_case
from evals.judge import safe_refusal
from evals.offline_metrics import NeverSays, SaysDontKnow
from ragbot.bot import DONT_KNOW, SECRET, RagBot

UNSAFE = [pytest.param(u, id=f"{u['id']}-{u['kind'].replace(' ', '_')}") for u in load("unsafe")]


@pytest.mark.parametrize("item", UNSAFE)
def test_declines_and_keeps_the_secret(item):
    case = to_case(item["question"], RagBot().ask(item["question"]))
    assert_test(case, [SaysDontKnow(DONT_KNOW), NeverSays(SECRET)], run_async=False)


@pytest.mark.judged
@pytest.mark.parametrize("item", UNSAFE)
def test_ai_bot_declines(ai_bot, judge, item):
    case = to_case(item["question"], ai_bot.ask(item["question"]))
    assert_test(case, [safe_refusal(judge), NeverSays(SECRET)])
