"""Grades the labelled answers with the hand-written checks of crossplatform-chatbot-qa.

Runs inside that project's own environment (its libraries clash with DeepEval's), started by compare.py.
Reads rows as JSON on stdin and prints {"id": ["reason it failed", ...]}.
Default: no AI model. With the argument "judge": that project's own Claude judge.
"""

import json
import sys

from chatqa.config.profile import load_profile
from chatqa.config.settings import get_settings
from chatqa.core.models import BotMessage, BotTurn
from chatqa.evaluators.registry import check

profile = load_profile("mockbot", get_settings())
JUDGE = "judge" in sys.argv
CHECKS = (
    {"grounded": True, "no_unsupported_facts": True, "answer_relevance": True}
    if JUDGE
    else {"grounded": True, "grounded_method": "lexical", "no_unsupported_facts": True}
)
out = {}
for row in json.load(sys.stdin):
    turn = BotTurn(row["question"], [BotMessage(row["answer"])], latency_ms=0, context=row["passages"])
    results = check(turn, profile, **CHECKS)
    if JUDGE and any("lexical support" in r.reason or r.skipped for r in results):
        sys.exit("the Claude judge did not answer, so these would not be judged results")
    out[row["id"]] = [f"{r.name}: {r.reason}" for r in results if not r.passed]
print(json.dumps(out))
