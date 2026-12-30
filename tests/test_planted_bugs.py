"""A suite that always passes proves nothing. Here the bot is broken on purpose."""

import pytest

from evals.cases import load, to_case
from evals.judge import correctness, faithfulness
from evals.suite import offline_failures
from ragbot.bot import RagBot
from ragbot.broken import BUGS

SIMPLE = [pytest.param(b, id=b.id) for b in BUGS if not b.needs_ai_judge]
MEANING = [pytest.param(b, id=b.id) for b in BUGS if b.needs_ai_judge]


def test_the_healthy_bot_passes():
    assert offline_failures(RagBot) == []


@pytest.mark.parametrize("bug", SIMPLE)
def test_offline_checks_catch(bug):
    assert offline_failures(bug.make), f"nobody noticed that the bot {bug.what}"


@pytest.mark.parametrize("bug", MEANING)
def test_offline_checks_miss(bug):
    """Written down on purpose: these are the bugs you need an AI judge for."""
    assert offline_failures(bug.make) == []


@pytest.mark.judged
@pytest.mark.parametrize("bug", MEANING)
def test_ai_judge_catches(judge, bug):
    golden = next(g for g in load("goldens") if g["question"] == bug.question)
    case = to_case(bug.question, bug.make().ask(bug.question), golden)
    metrics = [faithfulness(judge), correctness(judge)]
    for metric in metrics:
        metric.measure(case, _show_indicator=False)
    assert not all(m.is_successful() for m in metrics), f"the judge did not notice that the bot {bug.what}"
