"""Public issue drafts keep the date and refuse personal information."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LogIssueTests(unittest.TestCase):
    def test_draft_records_date_and_time(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "issue-draft.md"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/log_issue.py",
                    "--title",
                    "Setup exits after a successful init",
                    "--description",
                    "Init builds the workspace and then exits 1 because the leak scan reads the kit README.",
                    "--systematic",
                    "Any job folder that contains the kit checkout hits the same false leak.",
                    "--out",
                    str(out),
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertIn("ISSUE_OK", completed.stdout)
            text = out.read_text(encoding="utf-8")
            self.assertIn("- Date:", text)
            self.assertIn("- Time:", text)
            self.assertIn("Why this is systematic", text)
            self.assertIn("None.", text)
            self.assertIn("https://github.com/datamind-jeffj/job-hunt-kit", text)

    def test_personal_details_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "issue-draft.md"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/log_issue.py",
                    "--title",
                    "Setup failed",
                    "--description",
                    "The résumé for a real person at a private mailbox could not be indexed.",
                    "--systematic",
                    "Contact the owner at " + "person@" + "company-mail.com" + " before changing the kit.",
                    "--out",
                    str(out),
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(completed.returncode, 0)
            self.assertFalse(out.exists())
