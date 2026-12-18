"""The residential-IP helper exports saved HTML without applying to anything."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.local_board_export import export_cards, main  # noqa: E402


class LocalExportTests(unittest.TestCase):
    def test_saved_board_fixture(self) -> None:
        source = ROOT / "examples" / "demo-recent-grad" / "fixtures" / "pages" / "saved-board.html"
        html_text = source.read_text(encoding="utf-8")
        directory = Path(tempfile.mkdtemp(prefix="jobhunt-export-"))
        result = export_cards(html_text, directory, "saved-board")
        self.assertEqual(result["count"], 3)
        payload = json.loads(Path(result["json"]).read_text(encoding="utf-8"))
        self.assertEqual(payload["postings"][0]["title"], "Junior Data Analyst")
        csv_text = Path(result["csv"]).read_text(encoding="utf-8")
        self.assertIn("Northstar Analytics", csv_text)
        code = main(["--input", str(source), "--out-dir", str(directory), "--label", "cli"])
        self.assertEqual(code, 0)
        self.assertTrue((directory / "cli.json").is_file())


if __name__ == "__main__":
    unittest.main()
