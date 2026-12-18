"""Indexer skips private files, extracts docx text, and does not rewrite originals."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ["JOBHUNT_TODAY"] = "2026-12-18"

from archive.archive_indexer import index_archive  # noqa: E402
from db.schema_tools import connect, init_database  # noqa: E402
from jobhunt_lib.docx_text import write_docx  # noqa: E402


class ArchiveTests(unittest.TestCase):
    def test_private_skip_docx_incremental_and_originals(self) -> None:
        root = Path(tempfile.mkdtemp(prefix="jobhunt-archive-"))
        archive = root / "career-archive"
        paper = archive / "30-projects-and-papers"
        private = archive / "90-private"
        paper.mkdir(parents=True)
        private.mkdir()
        original = paper / "undergrad-research-abstract.md"
        original.write_text(
            "# Transit methods\n\n- The abstract uses SQL and pandas on a synthetic ridership table.\n",
            encoding="utf-8",
        )
        secret = private / "do-not-index.txt"
        secret.write_text("private note\n", encoding="utf-8")
        write_docx(paper / "notes.docx", ["Internship notes that mention SQL and Python."])
        (paper / "scan.pdf").write_bytes(b"not a real pdf")
        before = {
            path.relative_to(archive).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in archive.rglob("*")
            if path.is_file()
        }
        workspace = {
            "private_folders": ["90-private"],
            "archive_folder_types": {"30-projects-and-papers": "project"},
        }
        (root / "workspace.json").write_text(json.dumps(workspace), encoding="utf-8")
        db_path = root / "jobs.db"
        init_database(db_path)
        first = index_archive(archive, db_path, root)
        second = index_archive(archive, db_path, root)
        after = {
            path.relative_to(archive).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in archive.rglob("*")
            if path.is_file() and path.name != "archive-index.json"
        }
        self.assertEqual(before, after)
        paths = [document["path"] for document in first["documents"]]
        self.assertTrue(any(path.endswith("undergrad-research-abstract.md") for path in paths))
        self.assertFalse(any("90-private" in path for path in paths))
        self.assertTrue(any(document["extract_mode"] == "docx" for document in first["documents"]))
        self.assertTrue(any(document["type"] == "paper" for document in first["documents"]))
        self.assertTrue(any(document["extract_mode"] == "metadata" for document in first["documents"]))
        conn = connect(db_path)
        count_one = conn.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
        private_rows = conn.execute(
            "SELECT COUNT(*) FROM evidence WHERE archive_path LIKE '%90-private%'"
        ).fetchone()[0]
        unverified = conn.execute(
            "SELECT COUNT(*) FROM v_evidence_gaps WHERE gap_type = 'unverified_evidence'"
        ).fetchone()[0]
        conn.close()
        claim_count = sum(len(document["claims"]) for document in second["documents"])
        self.assertEqual(count_one, claim_count)
        self.assertEqual(private_rows, 0)
        self.assertGreaterEqual(unverified, 1)
        indexed = json.loads((archive / "archive-index.json").read_text(encoding="utf-8"))
        self.assertNotIn("90-private", json.dumps(indexed["documents"]))


if __name__ == "__main__":
    unittest.main()
