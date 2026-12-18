"""Kit updates install into the kit folder and leave the job folder alone."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_updates(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "scripts/kit_updates.py", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def write_kit(folder: Path, marker: str) -> None:
    (folder / "scripts").mkdir(parents=True)
    (folder / "install.py").write_text("# kit\n", encoding="utf-8")
    (folder / "scripts" / "coach_setup.py").write_text("# coach\n", encoding="utf-8")
    (folder / "README.md").write_text(marker + "\n", encoding="utf-8")


def write_zip(path: Path, marker: str) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("job-hunt-kit-main/install.py", "# kit\n")
        archive.writestr("job-hunt-kit-main/scripts/coach_setup.py", "# coach\n")
        archive.writestr("job-hunt-kit-main/README.md", marker + "\n")
        archive.writestr("job-hunt-kit-main/scripts/kit_updates.py", "# updater\n")


class KitUpdateTests(unittest.TestCase):
    def test_check_reports_an_available_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp) / "kit"
            write_kit(kit, "old kit")
            (kit / ".kit-source.json").write_text(
                json.dumps({"sha": "aaa111", "checked_at": "2020-01-01T00:00:00+00:00"}) + "\n",
                encoding="utf-8",
            )
            checked = run_updates(["check", "--kit", str(kit), "--remote-sha", "bbb222", "--force"])
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
            self.assertIn("UPDATE_AVAILABLE", checked.stdout)
            self.assertIn("bbb222", checked.stdout)

    def test_sync_installs_the_zip_and_leaves_the_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kit = root / "job-hunt-kit-app"
            workspace = root / "jobsearch"
            write_kit(kit, "old kit")
            workspace.mkdir()
            note = workspace / "profile.json"
            note.write_text('{"keep": true}\n', encoding="utf-8")
            archive = root / "main.zip"
            write_zip(archive, "new kit")
            (kit / ".kit-source.json").write_text(
                json.dumps(
                    {
                        "sha": "aaa111",
                        "checked_at": "2020-01-01T00:00:00+00:00",
                        "files": ["install.py", "scripts/coach_setup.py", "README.md", "gone.txt"],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            (kit / "gone.txt").write_text("stale\n", encoding="utf-8")
            synced = run_updates(
                [
                    "sync",
                    "--kit",
                    str(kit),
                    "--remote-sha",
                    "bbb222",
                    "--zip",
                    str(archive),
                    "--force",
                ]
            )
            self.assertEqual(synced.returncode, 0, synced.stdout + synced.stderr)
            self.assertIn("UPDATE_AVAILABLE", synced.stdout)
            self.assertIn("UPDATE_OK", synced.stdout)
            self.assertEqual((kit / "README.md").read_text(encoding="utf-8"), "new kit\n")
            self.assertTrue((kit / "scripts" / "kit_updates.py").is_file())
            self.assertFalse((kit / "gone.txt").exists())
            self.assertEqual(note.read_text(encoding="utf-8"), '{"keep": true}\n')
            stamp = json.loads((kit / ".kit-source.json").read_text(encoding="utf-8"))
            self.assertEqual(stamp["sha"], "bbb222")

    def test_recent_check_is_skipped_until_the_next_day(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp) / "kit"
            write_kit(kit, "old kit")
            stamped = run_updates(["stamp", "--kit", str(kit), "--remote-sha", "aaa111"])
            self.assertEqual(stamped.returncode, 0, stamped.stdout + stamped.stderr)
            skipped = run_updates(["sync", "--kit", str(kit), "--remote-sha", "bbb222"])
            self.assertEqual(skipped.returncode, 0, skipped.stdout + skipped.stderr)
            self.assertIn("CHECK_SKIPPED", skipped.stdout)
            self.assertEqual((kit / "README.md").read_text(encoding="utf-8"), "old kit\n")

    def test_job_folder_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "jobsearch"
            (workspace / "db").mkdir(parents=True)
            (workspace / "scripts").mkdir()
            (workspace / "install.py").write_text("# kit\n", encoding="utf-8")
            (workspace / "scripts" / "coach_setup.py").write_text("# coach\n", encoding="utf-8")
            (workspace / "profile.json").write_text("{}\n", encoding="utf-8")
            (workspace / "db" / "jobs.db").write_text("db\n", encoding="utf-8")
            refused = run_updates(["sync", "--kit", str(workspace), "--remote-sha", "bbb222", "--force"])
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("job folder", refused.stdout + refused.stderr)


if __name__ == "__main__":
    unittest.main()
