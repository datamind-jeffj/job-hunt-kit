"""Each profile archetype scaffolds from JSON, and module code does not hardcode it."""

from __future__ import annotations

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
from db.schema_tools import connect  # noqa: E402
from install import available_archetypes, build_workspace, load_preset  # noqa: E402


def config(destination: Path, archetype: str, **extra) -> dict:
    payload = {
        "full_name": "Avery Sample",
        "primary_email": "avery.sample@example.com",
        "fallback_email": "avery.sample@example.org",
        "workspace_path": str(destination),
        "archetype": archetype,
        "target_roles": ["Example role"],
    }
    payload.update(extra)
    return payload


class ArchetypeTests(unittest.TestCase):
    def test_five_presets_and_a_rename(self) -> None:
        names = available_archetypes(ROOT)
        self.assertEqual(
            names,
            ["career-switcher", "custom", "executive", "individual-contributor", "recent-grad"],
        )
        signatures = {}
        with tempfile.TemporaryDirectory(prefix="jobhunt-archetype-") as temp:
            base = Path(temp)
            for archetype in names:
                destination = base / archetype
                build_workspace(config(destination, archetype), ROOT, interactive=False)
                profile = json.loads((destination / "profile.json").read_text(encoding="utf-8"))
                workspace = json.loads((destination / "workspace.json").read_text(encoding="utf-8"))
                self.assertNotIn("password", profile)
                self.assertIn("credentials_note", profile)
                self.assertEqual(profile["archetype"], archetype)
                for folder in workspace["archive_subfolders"]:
                    self.assertTrue((destination / "career-archive" / folder).is_dir())
                signatures[archetype] = {
                    "folders": tuple(workspace["archive_subfolders"]),
                    "questions": tuple(item["prompt"] for item in profile["questionnaire"]),
                    "calibration": profile["level_calibration"],
                    "resume": tuple(profile["resume_section_order"]),
                    "okrs": tuple(item["metric_key"] for item in profile["okr_targets"]),
                }
            self.assertIn("15-leadership-outcomes", signatures["executive"]["folders"])
            self.assertIn("65-board-and-press", signatures["executive"]["folders"])
            self.assertIn("45-transferable-and-freelance", signatures["career-switcher"]["folders"])
            self.assertIn("55-technical-samples", signatures["individual-contributor"]["folders"])
            self.assertNotIn("15-leadership-outcomes", signatures["custom"]["folders"])
            self.assertNotEqual(signatures["recent-grad"]["resume"], signatures["executive"]["resume"])
            self.assertNotEqual(signatures["recent-grad"]["okrs"], signatures["custom"]["okrs"])
            self.assertNotEqual(signatures["recent-grad"]["questions"], signatures["career-switcher"]["questions"])
            self.assertTrue(load_preset("recent-grad", ROOT)["search_wizard_default"])
            self.assertTrue(load_preset("career-switcher", ROOT)["search_wizard_default"])
            self.assertFalse(load_preset("executive", ROOT)["search_wizard_default"])
            self.assertFalse(load_preset("custom", ROOT)["search_wizard_default"])
            self.assertIsNone(signatures["executive"]["calibration"]["experience_ceiling_years"])
            self.assertEqual(signatures["recent-grad"]["calibration"]["experience_ceiling_years"], 2)

            renamed = base / "renamed"
            build_workspace(config(renamed, "recent-grad"), ROOT, interactive=False)
            document = json.loads((renamed / "workspace.json").read_text(encoding="utf-8"))
            old_name, new_name = "30-projects-and-papers", "31-capstones-and-labs"
            (renamed / "career-archive" / old_name).rename(renamed / "career-archive" / new_name)
            document["archive_subfolders"] = [
                new_name if name == old_name else name for name in document["archive_subfolders"]
            ]
            document["archive_folder_types"][new_name] = document["archive_folder_types"].pop(old_name)
            (renamed / "workspace.json").write_text(json.dumps(document), encoding="utf-8")
            note = renamed / "career-archive" / new_name / "lab-note.md"
            note.write_text("# Lab\n\n- A class lab that uses SQL.\n", encoding="utf-8")
            private = renamed / "career-archive" / "90-private" / "secret.txt"
            private.write_text("do not index\n", encoding="utf-8")
            index_archive(renamed / "career-archive", renamed / "db" / "jobs.db", renamed)
            conn = connect(renamed / "db" / "jobs.db")
            paths = [row[0] for row in conn.execute("SELECT archive_path FROM evidence")]
            conn.close()
            self.assertTrue(any(path.startswith("31-capstones-and-labs/") for path in paths))
            self.assertFalse(any("90-private" in path for path in paths))

            combined = base / "combined"
            build_workspace(
                config(combined, "executive", combine_archetypes=["career-switcher"]),
                ROOT,
                interactive=False,
            )
            folders = json.loads((combined / "workspace.json").read_text(encoding="utf-8"))["archive_subfolders"]
            self.assertIn("15-leadership-outcomes", folders)
            self.assertIn("45-transferable-and-freelance", folders)

    def test_module_code_has_no_hardcoded_seniority_branches(self) -> None:
        patterns = ("if archetype ==", "elif archetype ==", "experience_ceiling_years =", "weekly_target =")
        offenders = []
        for path in ROOT.rglob("*.py"):
            if any(part in path.parts for part in ("tests", "examples", ".git")):
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                for pattern in patterns:
                    if pattern in stripped:
                        offenders.append(f"{path.relative_to(ROOT)}:{number}: {stripped}")
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
