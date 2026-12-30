"""What DeepEval does with a judge's verdicts. The judge here is SCRIPTED: no AI runs and no bot is graded."""

import pytest
from deepeval.metrics import FaithfulnessMetric
from deepeval.metrics.faithfulness.schema import Claims, FaithfulnessScoreReason, Truths, Verdicts
from deepeval.metrics.utils import copy_metrics
from deepeval.test_case import LLMTestCase

from evals.judge import NoJudge, faithfulness
from evals.offline_metrics import NeverSays, SaysDontKnow


class ScriptedJudge(NoJudge):
    """Always reports two claims: the first is true, the second is invented."""

    def __init__(self):
        super().__init__("scripted")
        self.prompts = []

    def generate(self, prompt, schema=None, **kwargs):
        self.prompts.append(prompt)
        return {
            Truths: lambda: Truths(truths=["Express shipping costs $15."]),
            Claims: lambda: Claims(claims=["Express costs $15.", "Gift wrapping is free."]),
            Verdicts: lambda: Verdicts(verdicts=[{"verdict": "yes"}, {"verdict": "no", "reason": "not in the text"}]),
            FaithfulnessScoreReason: lambda: FaithfulnessScoreReason(reason="one claim is not supported"),
        }[schema]()

    async def a_generate(self, prompt, schema=None, **kwargs):
        return self.generate(prompt, schema)


@pytest.fixture
def half_true():
    return LLMTestCase(
        input="What does express shipping cost?",
        actual_output="Express costs $15 and gift wrapping is free.",
        retrieval_context=["Express shipping costs $15."],
    )


def test_default_threshold_lets_a_half_invented_answer_pass(half_true):
    metric = FaithfulnessMetric(model=ScriptedJudge())
    metric.measure(half_true, _show_indicator=False)
    assert metric.score == 0.5
    assert metric.is_successful()  # the surprise: DeepEval's default is 0.5


def test_our_threshold_does_not(half_true):
    metric = faithfulness(ScriptedJudge())
    metric.measure(half_true, _show_indicator=False)
    assert not metric.is_successful()


def test_our_metrics_can_be_mixed_with_judged_ones():
    """DeepEval copies metrics before a parallel run; ours once crashed there."""
    declines, secret = copy_metrics([SaysDontKnow("no idea"), NeverSays("code-1")])
    assert declines.expected == "no idea"
    assert secret.secret == "code-1"


def test_offline_checks_never_call_an_ai():
    with pytest.raises(RuntimeError, match="must not call"):
        NoJudge().generate("hello")
