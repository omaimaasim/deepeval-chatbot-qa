"""Finds the knowledge-base passages that match a question (BM25, so it is free and repeatable)."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

KB_DIR = Path(__file__).parent / "knowledge_base"
_STOP = frozenset(
    "a an and any are at be by can do does for from get have how i if in is it its long many me much my of on or our "
    "so some something that the them there they this to us was we what when which who will with you your".split()
)

# customers' words -> words used in the documents (after the endings are removed)
_SAME_MEANING = {"delivery": "shipp", "arrive": "issu", "shop": "store", "price": "cost"}
MIN_MATCH = 0.4  # share of the question's words the best passage must contain; below this the bot has no answer


def words(text: str) -> list[str]:
    """Content words with simple endings removed, so 'returned' matches 'return'."""
    found = [w for w in re.findall(r"[a-z0-9$]+", text.lower()) if w not in _STOP]
    return [re.sub(r"(?<=[a-z]{3})(?:ing|ed|es|s)$", "", w) for w in found]


@dataclass(frozen=True)
class Passage:
    id: str  # "refunds#1" = first paragraph of refunds.md
    text: str


def load_passages(folder: Path = KB_DIR) -> list[Passage]:
    passages = []
    for file in sorted(folder.glob("*.md")):
        title, *paragraphs = file.read_text(encoding="utf-8").strip().split("\n\n")
        heading = title.lstrip("# ")
        passages += [Passage(f"{file.stem}#{i}", f"{heading}: {p}") for i, p in enumerate(paragraphs, 1)]
    return passages


class Retriever:
    def __init__(self, passages: list[Passage] | None = None, top_k: int = 3) -> None:
        self.passages = passages or load_passages()
        self.top_k = top_k
        self._bags = [Counter(words(p.text)) for p in self.passages]
        self._avg = sum(sum(b.values()) for b in self._bags) / len(self._bags)

    def _idf(self, word: str) -> float:
        n = sum(word in b for b in self._bags)
        return math.log(1 + (len(self._bags) - n + 0.5) / (n + 0.5))

    def search(self, question: str) -> list[Passage]:
        """Best passages first. Weak matches (under half of the best score) are left out."""
        asked = {_SAME_MEANING.get(w, w) for w in words(question)}
        scores = []
        for passage, bag in zip(self.passages, self._bags, strict=True):
            norm = 1.5 * (0.25 + 0.75 * sum(bag.values()) / self._avg)
            score = sum(self._idf(w) * bag[w] * 2.5 / (bag[w] + norm) for w in asked)
            scores.append((score, passage))
        best, top = max(scores, key=lambda x: x[0])
        if len(asked & set(words(top.text))) < MIN_MATCH * max(len(asked), 1):
            return []
        ranked = sorted((x for x in scores if x[0] > 0 and x[0] >= best / 2), key=lambda x: -x[0])
        return [p for _, p in ranked[: self.top_k]]
