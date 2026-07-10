"""KnowledgeOps Copilot launcher.

This file is intentionally kept at the project root because it gives PyInstaller
one stable entry point. It also adds the local `src` folder to Python's import
path so imports work the same way in development and in the packaged EXE.
"""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
SRC_PATH = PROJECT_ROOT / "src"

# Make src/ importable when running with `python main.py`.
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from knowledgeops_app.gui import KnowledgeOpsApp  # noqa: E402


def main() -> None:
    """Start the desktop GUI."""

    app = KnowledgeOpsApp()
    app.mainloop()


if __name__ == "__main__":
    main()
