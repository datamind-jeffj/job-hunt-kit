"""Coach setup builds a real folder without the sample personas or any password."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_coach(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "scripts/coach_setup.py", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


class CoachSetupTests(unittest.TestCase):
    def test_init_ingest_interview_and_vault_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace = root / "job-folder"
            source = root / "from-user"
            source.mkdir()
            (source / "project-note.md").write_text(
                "# Shelf count\n\n- Built a class notebook that counts library loans with SQL.\n",
                encoding="utf-8",
            )
            started = run_coach(["init", "--workspace", str(workspace)])
            self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
            self.assertIn("INIT_OK", started.stdout)
            self.assertTrue((workspace / "db" / "jobs.db").is_file())
            self.assertTrue((workspace / "dashboard" / "index.html").is_file())
            vault = (workspace / "vault-logins.md").read_text(encoding="utf-8")
            self.assertIn("Passwords live in the Vault", vault)
            self.assertNotIn("password |", vault.lower())

            ingested = run_coach(
                ["ingest", "--workspace", str(workspace), "--source", str(source)]
            )
            self.assertEqual(ingested.returncode, 0, ingested.stdout + ingested.stderr)
            self.assertIn("INGEST_OK", ingested.stdout)
            self.assertTrue((source / "project-note.md").is_file())
            self.assertTrue((workspace / "career-archive" / "00-inbox" / "project-note.md").is_file())

            answers = root / "answers.json"
            answers.write_text(
                json.dumps(
                    {
                        "full_name": "Riley Chen",
                        "primary_email": "riley.chen@example.com",
                        "archetype": "career-switcher",
                        "city": "Boise",
                        "target_roles": ["Junior Data Analyst"],
                    }
                ),
                encoding="utf-8",
            )
            applied = run_coach(
                ["apply-answers", "--workspace", str(workspace), "--answers", str(answers)]
            )
            self.assertEqual(applied.returncode, 0, applied.stdout + applied.stderr)
            self.assertIn("ANSWERS_OK", applied.stdout)
            profile = json.loads((workspace / "profile.json").read_text(encoding="utf-8"))
            self.assertEqual(profile["identity"]["full_name"], "Riley Chen")
            page = (workspace / "dashboard" / "index.html").read_text(encoding="utf-8")
            self.assertIn("Riley Chen", page)
            self.assertNotIn("Jordan Morales", page)
            self.assertNotIn("Casey Nguyen", page)

            recorded = run_coach(
                [
                    "vault-record",
                    "--workspace",
                    str(workspace),
                    "--site",
                    "Indeed",
                    "--username",
                    "riley.chen@example.com",
                    "--vault-item",
                    "Job hunt / Indeed",
                ]
            )
            self.assertEqual(recorded.returncode, 0, recorded.stdout + recorded.stderr)
            listed = (workspace / "vault-logins.md").read_text(encoding="utf-8")
            self.assertIn("Indeed", listed)
            self.assertIn("riley.chen@example.com", listed)
            self.assertNotIn("| Password |", listed)

    def test_answers_with_a_password_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "job-folder"
            started = run_coach(["init", "--workspace", str(workspace)])
            self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
            answers = Path(tmp) / "bad.json"
            answers.write_text(json.dumps({"full_name": "Riley Chen", "password": "nope"}), encoding="utf-8")
            refused = run_coach(
                ["apply-answers", "--workspace", str(workspace), "--answers", str(answers)]
            )
            self.assertNotEqual(refused.returncode, 0)
            profile = json.loads((workspace / "profile.json").read_text(encoding="utf-8"))
            self.assertNotEqual(profile["identity"]["full_name"], "Riley Chen")

    def test_start_script_installs_python_and_downloads_the_zip(self) -> None:
        script = (ROOT / "scripts" / "Start-JobHunt.ps1").read_text(encoding="utf-8")
        self.assertIn("winget install", script)
        self.assertIn("Python.Python.3.12", script)
        self.assertIn("archive/refs/heads/main.zip", script)
        self.assertIn("KIT_READY", script)
        prompt = (ROOT / "prompts" / "job-coach-install.md").read_text(encoding="utf-8")
        self.assertIn("i need a new job - download and install", prompt)
        self.assertIn("vault-logins.md", prompt)
        self.assertIn("permanent permission", prompt)
