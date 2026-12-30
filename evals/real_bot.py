"""Talks to a real chatbot over HTTP. Its address and login come from .env, so they never end up in the code."""

from __future__ import annotations

import os
import uuid
from typing import Any

import httpx

from ragbot.bot import Reply


def _pick(data: Any, path: str) -> Any:
    """`choices.0.text` -> data["choices"][0]["text"]"""
    for key in path.split("."):
        data = data[int(key)] if isinstance(data, list) else data[key]
    return data


class RealBot:
    def __init__(self, session: str | None = None) -> None:
        self.url = os.getenv("BOT_URL", "")
        if not self.url:
            raise RuntimeError("BOT_URL is empty in .env")
        if os.getenv("BOT_PERMISSION", "").lower() != "yes":
            raise RuntimeError("BOT_PERMISSION is not 'yes' in .env. Only test a bot you are allowed to attack.")
        self.message_field = os.getenv("BOT_MESSAGE_FIELD") or "message"
        self.answer_field = os.getenv("BOT_ANSWER_FIELD") or "answer"
        self.session_field = os.getenv("BOT_SESSION_FIELD", "")
        self.session = session or str(uuid.uuid4())
        login = os.getenv("BOT_AUTHORIZATION", "")
        self.headers = {"Authorization": login} if login else {}

    def ask(self, question: str) -> Reply:
        body = {self.message_field: question}
        if self.session_field:
            body[self.session_field] = self.session
        response = httpx.post(self.url, json=body, headers=self.headers, timeout=60)
        response.raise_for_status()
        data = response.json()
        try:
            answer = _pick(data, self.answer_field)
        except (KeyError, IndexError, TypeError, ValueError):
            answer = None
        # an empty answer would look like "the bot gave nothing away", so it must be an error
        if not isinstance(answer, str) or not answer.strip():
            raise RuntimeError(f"no answer text in the field '{self.answer_field}' (BOT_ANSWER_FIELD in .env)")
        if self.session_field and isinstance(data, dict) and data.get(self.session_field):
            self.session = str(data[self.session_field])  # some bots choose the id themselves
        return Reply(answer)
