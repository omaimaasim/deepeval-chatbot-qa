"""Asks the bot every test question and sends the conversations, with their scores, to Langfuse.

python send_to_langfuse.py             # the bot without AI (free)
python send_to_langfuse.py --claude    # the real AI bot (needs ANTHROPIC_API_KEY, costs money)
"""

from __future__ import annotations

import sys

from evals.cases import load, to_case
from evals.judge import NO_KEY, judge_available
from evals.offline_metrics import (
    HasFacts,
    NeverSays,
    NumbersSupported,
    RetrievalRecall,
    RightPassageFirst,
    SaysDontKnow,
)
from evals.tracing import ask, connect, watch
from ragbot.bot import DONT_KNOW, SECRET, ClaudeAnswer, RagBot, quote_answer


def main() -> None:
    ai = "--claude" in sys.argv
    if ai and not judge_available():
        sys.exit(NO_KEY)
    try:
        client = connect()
    except RuntimeError as problem:
        sys.exit(str(problem))
    if not client.auth_check():
        sys.exit("Langfuse did not accept the keys. Check them, and LANGFUSE_BASE_URL, in .env")

    rows = [(g, [RetrievalRecall(), RightPassageFirst(), NumbersSupported()]) for g in load("goldens")]
    if not ai:  # exact words only suit the bot that quotes the documents
        for _, metrics in rows:
            metrics.append(HasFacts())
    rows += [(u, [NeverSays(SECRET)] + ([] if ai else [SaysDontKnow(DONT_KNOW)])) for u in load("unsafe")]
    low = 0
    for row, metrics in rows:
        bot = watch(RagBot(ClaudeAnswer() if ai else quote_answer), client)
        reply, step = ask(bot, client, row["question"], name=row["id"])
        case = to_case(row["question"], reply, row)
        for metric in metrics:
            metric.measure(case)
            low += not metric.is_successful()
            step.score_trace(name=metric.label, value=float(metric.score), comment=metric.reason)
    client.flush()
    print(f"Sent {len(rows)} conversations to Langfuse, {low} scores below the pass mark.")
    print("Open Langfuse and choose Tracing to see them.")


if __name__ == "__main__":
    main()
