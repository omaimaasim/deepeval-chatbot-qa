"""Langfuse: records what the bot did for each question, so you can open one conversation and see every step.

Off unless all three LANGFUSE_ settings are filled in: nobody's conversations should leave this machine by accident.
"""

from __future__ import annotations

import os
import re
from typing import Any

from dotenv import load_dotenv
from langfuse import Langfuse
from opentelemetry.sdk.trace import TracerProvider

from ragbot.bot import RagBot, Reply, Turn
from ragbot.retriever import Passage

load_dotenv()
SETTINGS = ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_BASE_URL")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_CARD = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")


def missing_settings() -> list[str]:
    return [name for name in SETTINGS if not os.getenv(name)]


def hide_private(*, data: Any, **_: Any) -> Any:
    """Emails and card numbers are removed before anything is sent."""
    if isinstance(data, str):
        return _CARD.sub("[card number]", _EMAIL.sub("[email]", data))
    if isinstance(data, dict):
        return {k: hide_private(data=v) for k, v in data.items()}
    if isinstance(data, (list, tuple)):
        return [hide_private(data=v) for v in data]
    return data


def connect() -> Langfuse:
    if missing := missing_settings():
        raise RuntimeError(f"Langfuse is off. Fill in {', '.join(missing)} in .env (see .env.example)")
    # its own provider: otherwise Langfuse also sends what other libraries record, such as the judge's prompts
    return Langfuse(mask=hide_private, tracer_provider=TracerProvider())


class _Search:
    def __init__(self, inner: Any, client: Langfuse) -> None:
        self.inner, self.client = inner, client

    def search(self, question: str) -> list[Passage]:
        with self.client.start_as_current_observation(
            name="search documents", as_type="retriever", input=question
        ) as o:
            found = self.inner.search(question)
            o.update(output=[{"id": p.id, "text": p.text} for p in found])
            return found


class _Write:
    def __init__(self, inner: Any, client: Langfuse) -> None:
        self.inner, self.client = inner, client

    def __call__(self, question: str, passages: list[Passage], history: list[Turn]) -> str:
        model = getattr(self.inner, "model", None)  # the offline bot has no AI model
        with self.client.start_as_current_observation(
            name="write answer", as_type="generation" if model else "span", input=question
        ) as o:
            answer = self.inner(question, passages, history)
            o.update(output=answer, **({"model": model, "usage_details": self.inner.usage} if model else {}))
            return answer


def watch(bot: RagBot, client: Langfuse) -> RagBot:
    bot.retriever = _Search(bot.retriever, client)  # type: ignore[assignment]
    bot.writer = _Write(bot.writer, client)
    return bot


def ask(bot: RagBot, client: Langfuse, question: str, name: str = "chat") -> tuple[Reply, Any]:
    """Asks a watched bot. Returns the reply and the recorded step, so scores can be added to it."""
    with client.start_as_current_observation(name=name, as_type="agent", input=question) as step:
        reply = bot.ask(question)
        for tool, args, result in reply.tools:
            with client.start_as_current_observation(name=tool, as_type="tool", input=args) as o:
                o.update(output=result)
        step.update(output=reply.text)
    return reply, step
