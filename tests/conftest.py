import pytest

import evals  # noqa: F401  (first: turns DeepEval's usage statistics off)
from evals.judge import NO_KEY, claude_judge, judge_available
from ragbot.bot import ClaudeAnswer, RagBot, quote_answer


def pytest_collection_modifyitems(items):
    if not judge_available():
        for item in items:
            if "judged" in item.keywords:
                item.add_marker(pytest.mark.skip(reason=NO_KEY))


@pytest.fixture(params=["offline", pytest.param("claude", marks=pytest.mark.judged)])
def bot(request):
    """Every test runs on the offline bot, and on the real AI bot when a key is set."""
    return RagBot(quote_answer if request.param == "offline" else ClaudeAnswer())


@pytest.fixture
def ai_bot():
    return RagBot(ClaudeAnswer())


@pytest.fixture(scope="session")
def judge():
    return claude_judge()
