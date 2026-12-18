"""Offline reminder and a two-sided sync that matches."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ["JOBHUNT_TODAY"] = "2026-12-18"

from db.record_fact import create_opportunity, record_fact  # noqa: E402
from db.schema_tools import connect, init_database  # noqa: E402
from db.sync import REMINDER, acknowledge, apply_batch, cmd_offline, cmd_status, enqueue_all, prepare_batch  # noqa: E402


class SyncTests(unittest.TestCase):
    def test_round_trip_matches_and_ack_clears_the_queue(self) -> None:
        directory = Path(tempfile.mkdtemp(prefix="jobhunt-sync-"))
        bot = directory / "bot.db"
        laptop = directory / "laptop.db"
        batch = directory / "batch.sql"
        init_database(bot)
        init_database(laptop)
        conn = connect(bot)
        conn.execute("INSERT INTO companies (name, is_local, careers_url, target_tier) VALUES ('Example Labs', 1, 'https://careers.example/example-labs', 'A')")
        conn.commit()
        company_id = conn.execute("SELECT company_id FROM companies").fetchone()[0]
        conn.close()
        created = create_opportunity(
            bot,
            {"company_id": company_id, "title": "Example Analyst", "url": "https://jobs.example/example-analyst"},
            {
                "fact_type": "status",
                "value": "discovered",
                "said_by": "user",
                "source_type": "user_chat",
                "source_ref": "chat:sync:discovered",
                "said_at": "2026-12-18T15:00:00Z",
            },
        )
        record_fact(
            bot,
            {
                "opportunity_id": created["opportunity_id"],
                "fact_type": "status",
                "value": "applied",
                "said_by": "user",
                "source_type": "application",
                "source_ref": "application:sync:1",
                "said_at": "2026-12-18T16:00:00Z",
            },
        )
        queued = enqueue_all(bot)
        self.assertGreater(queued, 0)
        banner = cmd_offline(bot)
        self.assertIn("OFFLINE REMINDER", banner)
        self.assertIn(REMINDER.split("{count}")[0], banner)
        self.assertIn("unsynced updates queued", banner)
        prepare_batch(bot, batch)
        self.assertGreater(batch.stat().st_size, 0)
        first = apply_batch(bot, laptop, batch)
        self.assertIn("MATCH", first)
        self.assertNotIn("MISMATCH", first)
        second = apply_batch(bot, laptop, batch)
        self.assertIn("MATCH", second)
        acked = acknowledge(bot, laptop)
        self.assertIn("MATCH", acked)
        self.assertEqual(cmd_status(bot), "PENDING 0")


if __name__ == "__main__":
    unittest.main()
