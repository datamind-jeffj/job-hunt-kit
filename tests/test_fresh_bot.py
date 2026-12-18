"""The fresh-bot sequence must set up a workspace without the sample persona."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FreshBotTests(unittest.TestCase):
    def test_sequence_stays_clear_of_the_sample_persona(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            completed = subprocess.run(
                [sys.executable, "examples/fresh-bot/run_fresh.py", "--workspace", str(workspace)],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(
                completed.returncode,
                0,
                completed.stdout + "\n" + completed.stderr,
            )
            self.assertIn("FRESH_OK", completed.stdout)
            self.assertIn("STEP 1", completed.stdout)
            self.assertIn("STEP 9", completed.stdout)
            profile = json.loads((workspace / "profile.json").read_text(encoding="utf-8"))
            self.assertEqual(profile["identity"]["full_name"], "Casey Nguyen")
            page = (workspace / "dashboard" / "index.html").read_text(encoding="utf-8")
            self.assertIn("Casey Nguyen", page)
            self.assertNotIn("Jordan Morales", page)
            self.assertTrue((workspace / "career-archive" / "90-private" / "spare-note.txt").is_file())

    def test_sequence_refuses_the_sample_demo_workspace(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                "examples/fresh-bot/run_fresh.py",
                "--workspace",
                "examples/demo-recent-grad/workspace",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(completed.returncode, 0)
        self.assertNotIn("FRESH_OK", completed.stdout)
