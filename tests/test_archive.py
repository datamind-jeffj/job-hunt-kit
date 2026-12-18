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
from db.schema_tools import connect, ensure_resume_evidence_type, init_database  # noqa: E402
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

    def test_old_database_accepts_resume_evidence(self) -> None:
        root = Path(tempfile.mkdtemp(prefix="jobhunt-resume-type-"))
        db_path = root / "jobs.db"
        conn = connect(db_path)
        conn.executescript(
            """
            CREATE TABLE evidence (
                evidence_id INTEGER PRIMARY KEY,
                archive_path TEXT NOT NULL,
                file_sha256 TEXT NOT NULL,
                evidence_type TEXT NOT NULL CHECK (evidence_type IN (
                    'job_history', 'education', 'project', 'paper', 'recommendation',
                    'certification', 'portfolio', 'award', 'other'
                )),
                title TEXT,
                item_date TEXT,
                claim_text TEXT,
                verification TEXT NOT NULL,
                indexed_at TEXT NOT NULL
            );
            CREATE TABLE archive_expectations (
                expectation_id INTEGER PRIMARY KEY,
                archetype TEXT NOT NULL,
                evidence_type TEXT NOT NULL CHECK (evidence_type IN (
                    'job_history', 'education', 'project', 'paper', 'recommendation',
                    'certification', 'portfolio', 'award', 'other'
                )),
                notes TEXT,
                UNIQUE (archetype, evidence_type)
            );
            CREATE TABLE claim_evidence (
                claim_id INTEGER PRIMARY KEY,
                evidence_id INTEGER,
                used_in TEXT NOT NULL,
                context_ref TEXT NOT NULL
            );
            INSERT INTO evidence (
                archive_path, file_sha256, evidence_type, title, item_date,
                claim_text, verification, indexed_at
            ) VALUES (
                '00-inbox/note.md', 'abc', 'other', 'note', NULL,
                'A note.', 'verified_by_document', '2026-12-18T12:00:00Z'
            );
            """
        )
        conn.commit()
        ensure_resume_evidence_type(conn)
        conn.execute(
            """
            INSERT INTO evidence (
                archive_path, file_sha256, evidence_type, title, item_date,
                claim_text, verification, indexed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "05-resumes/Camryn Delgado resume.docx",
                "def",
                "resume",
                "Camryn Delgado resume",
                None,
                "Document mentions Canva.",
                "verified_by_document",
                "2026-12-18T12:00:00Z",
            ),
        )
        conn.commit()
        kept = conn.execute("SELECT evidence_type FROM evidence WHERE archive_path = '00-inbox/note.md'").fetchone()[0]
        added = conn.execute(
            "SELECT evidence_type FROM evidence WHERE archive_path LIKE '05-resumes/%'"
        ).fetchone()[0]
        conn.close()
        self.assertEqual(kept, "other")
        self.assertEqual(added, "resume")


if __name__ == "__main__":
    unittest.main()
