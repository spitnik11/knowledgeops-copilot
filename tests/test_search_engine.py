"""Basic tests for the local search engine."""

from __future__ import annotations

import time
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from knowledgeops_app.document_loader import LoadedDocument
from knowledgeops_app.search_engine import SearchEngine, tokenize


class SearchEngineTests(unittest.TestCase):
    def test_tokenize_removes_common_stopwords(self) -> None:
        tokens = tokenize("What is the password reset process?")
        self.assertIn("password", tokens)
        self.assertIn("reset", tokens)
        self.assertNotIn("the", tokens)

    def test_password_query_finds_password_document(self) -> None:
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "password-reset-sop.txt"
            path.write_text("Password reset requires identity verification and ticket logging.")
            documents = [LoadedDocument(path=path, text=path.read_text(), modified_timestamp=time.time())]

            engine = SearchEngine(documents)
            results = engine.search("What is the password reset process?")

            self.assertGreaterEqual(len(results), 1)
            self.assertEqual(results[0].file_name, "password-reset-sop.txt")
            self.assertGreater(results[0].confidence, 0)


if __name__ == "__main__":
    unittest.main()
