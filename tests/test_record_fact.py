"""Fact ledger refusals, chaining, and the CLI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ["JOBHUNT_TODAY"] = "2026-12-18"

from db.record_fact import FactError, create_opportunity, record_fact  # noqa: E402
from db.schema_tools import connect, init_database  # noqa: E402


def make_db() -> Path:
    directory = Path(tempfile.mkdtemp(prefix="jobhunt-facts-"))
    path = directory / "jobs.db"
    init_database(path)
    conn = connect(path)
    conn.execute("INSERT INTO companies (name) VALUES ('Example Labs')")
    conn.commit()
    company_id = conn.execute("SELECT company_id FROM companies").fetchone()[0]
    conn.close()
    created = create_opportunity(
        path,
        {"company_id": company_id, "title": "Example Analyst", "owner": "Avery Sample"},
        {
            "fact_type": "status",
            "value": "discovered",
            "said_by": "user",
            "source_type": "user_chat",
            "source_ref": "chat:example:discovered",
            "said_at": "2026-12-18T15:00:00Z",
        },
    )
    path.with_suffix(".company").write_text(str(company_id), encoding="utf-8")
    path.with_suffix(".opp").write_text(str(created["opportunity_id"]), encoding="utf-8")
    return path


class RecordFactTests(unittest.TestCase):
    def test_refusals(self) -> None:
        path = make_db()
        opportunity_id = int(path.with_suffix(".opp").read_text(encoding="utf-8"))
        with self.assertRaises(FactError):
            record_fact(
                path,
                {
                    "opportunity_id": opportunity_id,
                    "fact_type": "status",
                    "value": "applied",
                    "said_by": "unknown",
                    "source_type": "user_chat",
                    "source_ref": "chat:nope",
                },
            )
        with self.assertRaises(FactError):
            record_fact(
                path,
                {
                    "opportunity_id": opportunity_id,
                    "fact_type": "status",
                    "value": "applied",
                    "said_by": "user",
                    "source_type": "user_chat",
                    "source_ref": "n/a",
                },
            )
        with self.assertRaises(FactError):
            record_fact(
                path,
                {
                    "opportunity_id": opportunity_id,
                    "fact_type": "offer",
                    "value": "$90,000",
                    "said_by": "counterparty",
                    "source_type": "call_log",
                    "source_ref": "call:no-email",
                },
            )
        with self.assertRaises(FactError):
            record_fact(
                path,
                {
                    "opportunity_id": opportunity_id,
                    "fact_type": "interview",
                    "value": "held",
                    "said_by": "counterparty",
                    "source_type": "email",
                    "source_ref": "email:invite-only",
                },
            )

    def test_status_chain_backup_and_stage(self) -> None:
        path = make_db()
        opportunity_id = int(path.with_suffix(".opp").read_text(encoding="utf-8"))
        conn = connect(path)
        conn.execute(
            """
            INSERT INTO applications (
                opportunity_id, source, source_confidence, applied_at, current_stage
            ) VALUES (?, 'user', 'evidenced', '2026-12-18T16:00:00Z', 'discovered')
            """,
            (opportunity_id,),
        )
        conn.commit()
        conn.close()
        result = record_fact(
            path,
            {
                "opportunity_id": opportunity_id,
                "fact_type": "status",
                "value": "applied",
                "said_by": "user",
                "source_type": "application",
                "source_ref": "application:example:1",
                "said_at": "2026-12-18T16:00:00Z",
            },
        )
        self.assertTrue(Path(result["backup"]).is_file())
        self.assertGreater(Path(result["backup"]).stat().st_size, 0)
        conn = connect(path)
        status = conn.execute("SELECT status FROM opportunities WHERE opportunity_id = ?", (opportunity_id,)).fetchone()[0]
        stage = conn.execute("SELECT current_stage FROM applications WHERE opportunity_id = ?", (opportunity_id,)).fetchone()[0]
        supersedes = conn.execute(
            "SELECT supersedes_fact_id FROM facts WHERE fact_id = ?",
            (result["fact_id"],),
        ).fetchone()[0]
        queued = conn.execute(
            "SELECT COUNT(*) FROM sync_queue WHERE entity_type = 'facts' AND entity_id = ?",
            (str(result["fact_id"]),),
        ).fetchone()[0]
        conn.close()
        self.assertEqual(status, "applied")
        self.assertEqual(stage, "applied")
        self.assertIsNotNone(supersedes)
        self.assertGreaterEqual(queued, 1)

    def test_cli_exit_codes(self) -> None:
        path = make_db()
        opportunity_id = path.with_suffix(".opp").read_text(encoding="utf-8")
        refused = subprocess.run(
            [
                sys.executable,
                str(ROOT / "db" / "record_fact.py"),
                "--db",
                str(path),
                "--opportunity-id",
                opportunity_id,
                "--fact-type",
                "status",
                "--value",
                "applied",
                "--said-by",
                "Unknown",
                "--source-type",
                "user_chat",
                "--source-ref",
                "chat:cli",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(refused.returncode, 2)
        self.assertIn("REFUSED", refused.stderr)
        accepted = subprocess.run(
            [
                sys.executable,
                str(ROOT / "db" / "record_fact.py"),
                "--db",
                str(path),
                "--opportunity-id",
                opportunity_id,
                "--fact-type",
                "next_step",
                "--value",
                "Send the résumé",
                "--said-by",
                "user",
                "--source-type",
                "user_chat",
                "--source-ref",
                "chat:cli:next",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(accepted.stdout)
        self.assertIn("fact_id", payload)

    def test_database_rejects_bad_offer_directly(self) -> None:
        path = make_db()
        opportunity_id = int(path.with_suffix(".opp").read_text(encoding="utf-8"))
        conn = connect(path)
        with self.assertRaises(Exception):
            conn.execute(
                """
                INSERT INTO facts (
                    opportunity_id, fact_type, value, said_by, said_at, recorded_at, recorded_by,
                    source_type, source_ref
                ) VALUES (?, 'offer', '$1', 'counterparty', '2026-12-18T12:00:00Z',
                          '2026-12-18T12:00:00Z', 'bot', 'call_log', 'call:raw')
                """,
                (opportunity_id,),
            )


if __name__ == "__main__":
    unittest.main()
