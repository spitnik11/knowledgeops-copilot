"""Logging helpers for user questions and source-backed results."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from .config import output_dir
from .search_engine import AnswerBundle


def log_query(query: str, bundle: AnswerBundle) -> Path:
    """Append one query event to output/query_log.csv."""

    log_path = output_dir() / "query_log.csv"
    file_exists = log_path.exists()

    top_source = bundle.results[0].file_name if bundle.results else ""
    top_confidence = bundle.results[0].confidence if bundle.results else ""

    with log_path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "timestamp",
                "query",
                "is_confident",
                "top_source",
                "top_confidence",
                "source_count",
            ],
        )
        if not file_exists:
            writer.writeheader()

        writer.writerow(
            {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "query": query,
                "is_confident": bundle.is_confident,
                "top_source": top_source,
                "top_confidence": top_confidence,
                "source_count": len(bundle.results),
            }
        )

    return log_path
