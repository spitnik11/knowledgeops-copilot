"""Shared configuration helpers for KnowledgeOps Copilot."""

from __future__ import annotations

import sys
from pathlib import Path


SUPPORTED_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".py", ".pdf", ".docx"}
DEFAULT_STALE_DAYS = 365
DEFAULT_MIN_CONFIDENCE = 0.12
MAX_SNIPPET_CHARS = 700


def runtime_root() -> Path:
    """Return the folder where runtime output should be written.

    In normal Python mode, this is the project root. In PyInstaller EXE mode,
    this is the folder containing the EXE. This prevents log files from being
    written to PyInstaller's temporary extraction directory.
    """

    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    # config.py lives in src/knowledgeops_app, so parents[2] is project root.
    return Path(__file__).resolve().parents[2]


def output_dir() -> Path:
    """Return and create the output directory."""

    folder = runtime_root() / "output"
    folder.mkdir(parents=True, exist_ok=True)
    return folder
