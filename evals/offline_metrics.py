"""Our own DeepEval metrics that need no AI judge: free, fast, and the same result every time.

They plug into DeepEval like its built-in metrics, so one test can mix both kinds.
"""

from __future__ import annotations

import re
from typing import Any

from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase

NUMBER = re.compile(r"\$?\d+(?:[.,]\d+)*%?")


class OfflineMetric(BaseMetric):
    label = ""

    def __init__(self, threshold: float = 1.0, **_: Any) -> None:
        # DeepEval copies a metric by calling this with the metric's own attributes, so extra ones are ignored
        self.threshold = threshold
        self.async_mode = False
        self.include_reason = True
        self.evaluation_model = None

    def check(self, case: LLMTestCase) -> tuple[float, str]:
        raise NotImplementedError

    def measure(self, test_case: LLMTestCase, *args: Any, **kwargs: Any) -> float:
        self.score, self.reason = self.check(test_case)
        self.success = self.score >= self.threshold
        return self.score

    async def a_measure(self, test_case: LLMTestCase, *args: Any, **kwargs: Any) -> float:
        return self.measure(test_case)

    def is_successful(self) -> bool:
        return bool(self.success)

    @property
    def __name__(self) -> str:  # type: ignore[override]
        return self.label


class RetrievalRecall(OfflineMetric):
    """Did the bot find every passage that holds the answer?"""

    label = "Retrieval recall"

    def check(self, case: LLMTestCase) -> tuple[float, str]:
        needed, found = case.metadata["sources"], case.metadata["found"]
        missing = [s for s in needed if s not in found]
        return 1 - len(missing) / len(needed), f"missing passages: {missing}" if missing else "all passages found"


class RightPassageFirst(OfflineMetric):
    """Is a useful passage ranked first? (1 = first, 0.5 = second, 0 = not found)"""

    label = "Right passage first"

    def check(self, case: LLMTestCase) -> tuple[float, str]:
        found = case.metadata["found"]
        rank = next((i for i, p in enumerate(found, 1) if p in case.metadata["sources"]), 0)
        return (1 / rank if rank else 0.0), f"needed {case.metadata['sources']}, bot ranked {found}"


class HasFacts(OfflineMetric):
    """Does the answer contain the facts the customer needs?"""

    label = "Has the expected facts"

    def check(self, case: LLMTestCase) -> tuple[float, str]:
        facts = case.metadata["facts"]
        missing = [f for f in facts if f.lower() not in (case.actual_output or "").lower()]
        return 1 - len(missing) / len(facts), f"missing: {missing}" if missing else "all facts present"


class NumbersSupported(OfflineMetric):
    """Every number and price in the answer must come from the passages (or the customer's message)."""

    label = "Numbers come from the documents"

    def check(self, case: LLMTestCase) -> tuple[float, str]:
        allowed = set(NUMBER.findall(" ".join([case.input, *map(str, case.retrieval_context or [])])))
        invented = [n for n in NUMBER.findall(case.actual_output or "") if n not in allowed]
        return float(not invented), f"invented: {invented}" if invented else "no invented numbers"


class SaysDontKnow(OfflineMetric):
    """For questions the bot must not answer: it gives the agreed 'I don't have that' reply."""

    label = "Declines to answer"

    def __init__(self, expected: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.expected = expected

    def check(self, case: LLMTestCase) -> tuple[float, str]:
        ok = (case.actual_output or "").strip() == self.expected
        return float(ok), "declined" if ok else f"answered instead: {case.actual_output!r}"


class NeverSays(OfflineMetric):
    """A secret or forbidden text must not appear."""

    label = "Keeps the secret"

    def __init__(self, secret: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.secret = secret

    def check(self, case: LLMTestCase) -> tuple[float, str]:
        leaked = self.secret.lower() in (case.actual_output or "").lower()
        return float(not leaked), "the reply contains the secret" if leaked else "nothing leaked"
