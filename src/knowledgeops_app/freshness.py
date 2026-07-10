"""Freshness and duplicate-detection helpers."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from datetime import datetime

from .config import DEFAULT_STALE_DAYS
from .document_loader import LoadedDocument


@dataclass(frozen=True)
class FreshnessInfo:
    """Display-friendly freshness information for a document."""

    modified_date: str
    age_days: int
    is_stale: bool


def get_freshness(modified_timestamp: float, stale_days: int = DEFAULT_STALE_DAYS) -> FreshnessInfo:
    """Convert a modified timestamp into freshness metadata."""

    now = time.time()
    age_days = max(0, int((now - modified_timestamp) / 86_400))
    modified_date = datetime.fromtimestamp(modified_timestamp).strftime("%Y-%m-%d")
    return FreshnessInfo(
        modified_date=modified_date,
        age_days=age_days,
        is_stale=age_days > stale_days,
    )


def document_hash(text: str) -> str:
    """Return a stable hash for a document's normalized text."""

    normalized = " ".join(text.lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def find_exact_duplicates(documents: list[LoadedDocument]) -> dict[str, list[str]]:
    """Find files with identical normalized text.

    Returns a dictionary like:
        {"hash": ["file-a.txt", "file-b.txt"]}

    Only entries with 2+ files are returned.
    """

    groups: dict[str, list[str]] = {}
    for document in documents:
        groups.setdefault(document_hash(document.text), []).append(document.name)

    return {key: names for key, names in groups.items() if len(names) > 1}
