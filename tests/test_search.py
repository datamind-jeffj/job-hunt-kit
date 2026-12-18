"""Level traps and fixture fetches follow the preset, not a hardcoded ladder."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "demo-recent-grad"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(DEMO))

os.environ["JOBHUNT_TODAY"] = "2026-12-18"

from catalog import LOCKED_SPEC, POSTINGS, ROUND1_SPEC, ROUND2_SPEC  # noqa: E402
from search.setup import filter_postings, flag_level_traps, load_preset, test_local_source  # noqa: E402


class SearchTests(unittest.TestCase):
    def test_recent_grad_traps_and_rounds(self) -> None:
        calibration = load_preset(ROOT, "recent-grad")["level_calibration"]
        traps = flag_level_traps(POSTINGS, calibration)
        self.assertEqual(len(POSTINGS), 25)
        self.assertEqual(len(traps), 5)
        self.assertEqual(len(filter_postings(POSTINGS, ROUND1_SPEC)), 25)
        self.assertEqual(len(filter_postings(POSTINGS, ROUND2_SPEC)), 17)
        locked = filter_postings(POSTINGS, LOCKED_SPEC)
        self.assertEqual(len(locked), 12)
        trap_ids = {posting["id"] for posting in traps}
        self.assertTrue(trap_ids <= {posting["id"] for posting in filter_postings(POSTINGS, ROUND2_SPEC)})
        self.assertTrue(trap_ids.isdisjoint({posting["id"] for posting in locked}))

    def test_other_presets_do_not_reuse_the_recent_grad_ceiling(self) -> None:
        recent = flag_level_traps(POSTINGS, load_preset(ROOT, "recent-grad")["level_calibration"])
        executive = flag_level_traps(POSTINGS, load_preset(ROOT, "executive")["level_calibration"])
        custom = flag_level_traps(POSTINGS, load_preset(ROOT, "custom")["level_calibration"])
        self.assertEqual(len(recent), 5)
        self.assertEqual(executive, [])
        self.assertEqual(custom, [])

    def test_fixture_statuses(self) -> None:
        pages = DEMO / "fixtures" / "pages"
        calibration = load_preset(ROOT, "recent-grad")["level_calibration"]
        saved = test_local_source(pages / "saved-board.html", calibration)
        niche = test_local_source(pages / "niche-board.html", calibration)
        blocked = test_local_source(pages / "ats-board.html", calibration)
        self.assertEqual(saved["test_status"], "passed")
        self.assertEqual(saved["found"], 3)
        self.assertEqual(niche["test_status"], "failed")
        self.assertIn("notes", niche)
        self.assertEqual(blocked["test_status"], "blocked")
        self.assertIn("notes", blocked)


if __name__ == "__main__":
    unittest.main()
