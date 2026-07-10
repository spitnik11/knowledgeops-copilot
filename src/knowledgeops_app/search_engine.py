"""Small local search engine for source-backed document answers.

This is intentionally simple and dependency-light. It uses token overlap and a
basic IDF-style weight so that uncommon matching words count more than common
ones. Future versions can replace this with embeddings, SQLite FTS, or a local
LLM without changing the GUI too much.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from .config import DEFAULT_MIN_CONFIDENCE, MAX_SNIPPET_CHARS
from .document_loader import LoadedDocument
from .freshness import FreshnessInfo, get_freshness


TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9_'-]+")
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "what",
    "when",
    "where",
    "who",
    "why",
    "with",
}


@dataclass(frozen=True)
class SearchResult:
    """One matched document result."""

    file_name: str
    file_path: str
    score: float
    confidence: float
    snippet: str
    freshness: FreshnessInfo


@dataclass(frozen=True)
class AnswerBundle:
    """The answer text plus source results."""

    answer: str
    results: list[SearchResult]
    is_confident: bool


class SearchEngine:
    """Index and search a local set of loaded documents."""

    def __init__(self, documents: list[LoadedDocument]) -> None:
        self.documents = documents
        self.document_tokens: dict[Path, Counter[str]] = {}
        self.idf: dict[str, float] = {}
        self._build_index()

    def _build_index(self) -> None:
        """Build token counters and inverse document frequency weights."""

        document_frequency: dict[str, int] = defaultdict(int)

        for document in self.documents:
            counts = Counter(tokenize(document.text))
            self.document_tokens[document.path] = counts
            for token in counts:
                document_frequency[token] += 1

        total_docs = max(1, len(self.documents))
        self.idf = {
            token: math.log((1 + total_docs) / (1 + freq)) + 1
            for token, freq in document_frequency.items()
        }

    def search(self, query: str, limit: int = 5) -> list[SearchResult]:
        """Return ranked document matches for a query."""

        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        query_counts = Counter(query_tokens)
        scored: list[SearchResult] = []

        for document in self.documents:
            doc_counts = self.document_tokens.get(document.path, Counter())
            score = 0.0

            for token, query_count in query_counts.items():
                if token in doc_counts:
                    score += query_count * doc_counts[token] * self.idf.get(token, 1.0)

            if score <= 0:
                continue

            # Normalize into a rough confidence value from 0 to 1.
            confidence = min(1.0, score / (len(query_tokens) * 4.0))
            snippet = make_snippet(document.text, query_tokens)

            scored.append(
                SearchResult(
                    file_name=document.name,
                    file_path=str(document.path),
                    score=round(score, 3),
                    confidence=round(confidence, 3),
                    snippet=snippet,
                    freshness=get_freshness(document.modified_timestamp),
                )
            )

        return sorted(scored, key=lambda result: result.score, reverse=True)[:limit]

    def answer(self, query: str, min_confidence: float = DEFAULT_MIN_CONFIDENCE) -> AnswerBundle:
        """Create a source-backed answer bundle.

        This version does not invent facts. It summarizes what the top matching
        documents appear to say and tells the user when confidence is too low.
        """

        results = self.search(query)
        if not results:
            return AnswerBundle(
                answer=(
                    "I could not find a source-backed answer in the indexed documents. "
                    "Try adding more documents, using different keywords, or checking that the right folder was indexed."
                ),
                results=[],
                is_confident=False,
            )

        top = results[0]
        is_confident = top.confidence >= min_confidence

        if not is_confident:
            answer = (
                "I found a possible source, but the confidence is low, so I should not present this as a final answer. "
                "Review the source snippet below before using it."
            )
        else:
            source_list = ", ".join(result.file_name for result in results[:3])
            answer = (
                f"Best source-backed answer found in: {source_list}.\n\n"
                f"Most relevant snippet:\n{top.snippet}"
            )

        return AnswerBundle(answer=answer, results=results, is_confident=is_confident)


def tokenize(text: str) -> list[str]:
    """Tokenize text into lowercase words while removing common stopwords."""

    tokens = [match.group(0).lower() for match in TOKEN_PATTERN.finditer(text)]
    return [token for token in tokens if token not in STOPWORDS and len(token) > 1]


def make_snippet(text: str, query_tokens: list[str], max_chars: int = MAX_SNIPPET_CHARS) -> str:
    """Return a short text snippet near the first matching query term."""

    lowered = text.lower()
    positions = [lowered.find(token) for token in query_tokens if lowered.find(token) >= 0]

    if positions:
        center = min(positions)
        start = max(0, center - max_chars // 3)
    else:
        start = 0

    snippet = text[start : start + max_chars].strip()
    snippet = re.sub(r"\s+", " ", snippet)

    if start > 0:
        snippet = "..." + snippet
    if start + max_chars < len(text):
        snippet += "..."

    return snippet
