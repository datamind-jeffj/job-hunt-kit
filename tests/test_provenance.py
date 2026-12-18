"""Provenance audit: recent unsourced status fails, an old one does not."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ["JOBHUNT_TODAY"] = "2026-12-18"

from db.provenance_check import audit, main as provenance_main  # noqa: E402
from db.record_fact import create_opportunity  # noqa: E402
from db.schema_tools import connect, init_database  # noqa: E402


def seed(said_at: str) -> tuple[Path, int]:
    directory = Path(tempfile.mkdtemp(prefix="jobhunt-audit-"))
    path = directory / "jobs.db"
    init_database(path)
    conn = connect(path)
    conn.execute("INSERT INTO companies (name) VALUES ('Example Labs')")
    conn.commit()
    company_id = conn.execute("SELECT company_id FROM companies").fetchone()[0]
    conn.close()
    created = create_opportunity(
        path,
        {"company_id": company_id, "title": "Example Analyst"},
        {
            "fact_type": "status",
            "value": "discovered",
            "said_by": "user",
            "source_type": "user_chat",
            "source_ref": "chat:audit:discovered",
            "said_at": said_at,
        },
    )
    return path, created["opportunity_id"]


class ProvenanceTests(unittest.TestCase):
    def test_clean_database_exits_zero(self) -> None:
        path, _opportunity_id = seed("2026-12-18T15:00:00Z")
        result = audit(path)
        self.assertEqual(result["recent"], [])
        self.assertEqual(provenance_main(["--db", str(path)]), 0)

    def test_raw_status_update_is_recent_when_the_fact_is_recent(self) -> None:
        path, opportunity_id = seed("2026-12-18T15:00:00Z")
        conn = connect(path)
        conn.execute(
            "UPDATE opportunities SET status = 'screen' WHERE opportunity_id = ?",
            (opportunity_id,),
        )
        conn.commit()
        conn.close()
        result = audit(path)
        self.assertTrue(result["recent"])
        self.assertEqual(result["recent"][0]["issue"], "current_status_not_backed")
        self.assertEqual(provenance_main(["--db", str(path)]), 1)

    def test_old_unsourced_status_does_not_fail_the_window(self) -> None:
        path, opportunity_id = seed("2026-01-02T15:00:00Z")
        conn = connect(path)
        conn.execute(
            """
            UPDATE opportunities
            SET status = 'screen', status_updated_at = '2026-01-02T15:00:00Z'
            WHERE opportunity_id = ?
            """,
            (opportunity_id,),
        )
        conn.commit()
        conn.close()
        result = audit(path)
        self.assertTrue(result["rows"])
        self.assertEqual(result["recent"], [])
        self.assertEqual(provenance_main(["--db", str(path)]), 0)


if __name__ == "__main__":
    unittest.main()
