"""Document loading utilities.

The loader keeps all file-reading logic in one place so the GUI and search
engine do not need to know how each file type works. Optional dependencies are
used for PDF and Word files. If those modules are not installed, the app skips
those file types with a helpful warning instead of crashing.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .config import SUPPORTED_EXTENSIONS


@dataclass(frozen=True)
class LoadedDocument:
    """A document that has been loaded from disk."""

    path: Path
    text: str
    modified_timestamp: float
    warning: str | None = None

    @property
    def name(self) -> str:
        """Return the file name for display."""

        return self.path.name


def discover_files(folder: Path) -> list[Path]:
    """Return supported files from a folder recursively."""

    if not folder.exists() or not folder.is_dir():
        return []

    files: list[Path] = []
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(path)
    return sorted(files)


def load_documents(folder: Path) -> tuple[list[LoadedDocument], list[str]]:
    """Load all supported documents from a folder.

    Returns a tuple of `(documents, warnings)`. Warnings are shown in the GUI so
    the user knows if a PDF, DOCX, or unreadable file was skipped.
    """

    documents: list[LoadedDocument] = []
    warnings: list[str] = []

    for path in discover_files(folder):
        try:
            text, warning = read_file(path)
        except Exception as exc:  # Keep one bad file from breaking the whole index.
            warnings.append(f"Skipped {path.name}: {exc}")
            continue

        if warning:
            warnings.append(warning)

        if text.strip():
            documents.append(
                LoadedDocument(
                    path=path,
                    text=text.strip(),
                    modified_timestamp=path.stat().st_mtime,
                    warning=warning,
                )
            )

    return documents, warnings


def read_file(path: Path) -> tuple[str, str | None]:
    """Read a supported file and return `(text, warning)`.

    The warning is optional and is used when a file type requires an optional
    dependency that is missing.
    """

    suffix = path.suffix.lower()

    if suffix in {".txt", ".md", ".csv", ".json", ".py"}:
        return path.read_text(encoding="utf-8", errors="ignore"), None

    if suffix == ".pdf":
        return read_pdf(path)

    if suffix == ".docx":
        return read_docx(path)

    return "", f"Unsupported file type skipped: {path.name}"


def read_pdf(path: Path) -> tuple[str, str | None]:
    """Extract text from a PDF file using pypdf."""

    try:
        from pypdf import PdfReader
    except ImportError:
        return "", f"Skipped {path.name}: install pypdf to read PDF files."

    reader = PdfReader(str(path))
    pages: list[str] = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages), None


def read_docx(path: Path) -> tuple[str, str | None]:
    """Extract text from a Word .docx file using python-docx."""

    try:
        import docx
    except ImportError:
        return "", f"Skipped {path.name}: install python-docx to read Word files."

    document = docx.Document(str(path))
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    return "\n".join(paragraphs), None
